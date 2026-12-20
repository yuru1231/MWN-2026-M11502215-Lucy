#!/usr/bin/env python3
"""Run the final-project ns-3 matrix (E0-E4) with beam-ra-ntn-sim.

Every point: RngSeed = 20261124, RngRun = 1..RUNS, SAMPLES one-shot samples
per run (30 x 3334 = 1e5 samples, as in A4). Each run writes its own part file
under --work, so an interrupted matrix resumes where it stopped.

    python3 scripts/run_ntn.py --exe <path> [--jobs 8] [--only E1,E2]
    python3 scripts/run_ntn.py --collect          # merge parts + summarize only
    python3 scripts/run_ntn.py --list             # print the matrix size
    python3 scripts/run_ntn.py --set unseen --exe <path>   # held-out conditions (U1, U2)
    python3 scripts/run_ntn.py --set geometry --exe <path> # elevation from the NTN geometry (G)
    python3 scripts/run_ntn.py --set beam --exe <path>     # load sweep of the 50 km beam (B)
    python3 scripts/run_ntn.py --set grid --exe <path>     # fill-in points for evenly sampled figures
"""

from __future__ import annotations

import argparse
import csv
import math
import subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_DIR / "results" / "raw"

SEED = 20261124
PATTERNS = ("ii", "iii", "iv")
M_MAIN = (100, 200, 300, 400, 500, 600, 700, 800, 900, 1000, 1200, 1400, 1600, 1800, 2000)
M_SWEEP = (500, 1000, 1500, 2000)
NPT_MAX = 5
W_BO = 120
CDF_M = 1000
RTT_MS = 25.77    # TR 38.821 Table 5.3.2.1-1, LEO 600 km transparent, max RTT
DIFF_MS = 3.12    # same table, max differential delay within a cell
W_SWEEP = (30, 60, 240, 480, 960, 1920)

# Held-out conditions: kappa = 0.4 was chosen on M = 100..2000 and RTT = 12.9..41.8 ms.
# U1 leaves the load range, U2 leaves the delay range. kappa is NOT re-tuned for them.
GEO_RTT_MS = 541.46   # TR 38.821 Table 5.3.2.1-1, GEO transparent, max RTT
GEO_DIFF_MS = 10.3    # same table, max differential delay within a cell
M_UNSEEN_LOAD = (3000, 4000)
M_UNSEEN_GEO = (500, 1000, 2000)


@dataclass(frozen=True)
class Scenario:
    name: str
    rtt_ms: float
    diff_ms: float
    policy: str = "fixed"
    wbo: int = W_BO
    m_values: tuple[int, ...] = M_MAIN
    m_scale: float = 1.0
    hist: bool = False
    group: str = ""


def scenarios() -> list[Scenario]:
    out = [
        # E0: regression, must equal A4 fig4_runs.csv row for row
        Scenario("E0", 0.0, 0.0, m_values=(1000, 2000), group="E0"),
        Scenario("E1", RTT_MS, 0.0, hist=True, group="E1"),
        Scenario("E2", RTT_MS, DIFF_MS, hist=True, group="E2"),
    ]
    for d in (0.5, 1.0, 2.0):
        out.append(Scenario(f"E3_d{d:g}", RTT_MS, d, m_values=M_SWEEP, group="E3"))
    for w in W_SWEEP:
        out.append(Scenario(f"E4_w{w}", RTT_MS, DIFF_MS, wbo=w, m_values=M_SWEEP, group="E4"))
    out.append(Scenario("E4_rtthalf", RTT_MS, DIFF_MS, policy="rtt-half", hist=True, group="E4"))
    out.append(Scenario("E4_sqrt", RTT_MS, DIFF_MS, policy="sqrt", hist=True, group="E4"))
    for k in (0.5, 2.0):
        out.append(Scenario(f"E4_sqrt_m{k:g}", RTT_MS, DIFF_MS, policy="sqrt", m_scale=k,
                            m_values=M_SWEEP, group="E4"))
    return out


def unseen_scenarios() -> list[Scenario]:
    out = []
    for group, rtt, diff, ms in (("U1", RTT_MS, DIFF_MS, M_UNSEEN_LOAD),
                                 ("U2", GEO_RTT_MS, GEO_DIFF_MS, M_UNSEEN_GEO)):
        for suffix, policy in (("fixed", "fixed"), ("rtthalf", "rtt-half"), ("sqrt", "sqrt")):
            out.append(Scenario(f"{group}_{suffix}", rtt, diff, policy=policy, m_values=ms,
                                group=group))
    return out


# G: RTT_c and D_diff from the satellite geometry (scripts/ntn_geometry.py) instead of the
# TR 38.821 worst case. Elevation of the cell centre x cell diameter; kappa still 0.4.
GEO_ELEVATIONS = (10.0, 30.0, 90.0)
GEO_CELLS_KM = (50.0, 475.0)   # 50: TR 38.821 Table 6.1.1.1-1; 475: round-trip spread of E2 (3.12 ms)
M_GEOMETRY = (1000, 2000)


def geometry_scenarios() -> list[Scenario]:
    from ntn_geometry import cell_delay
    out = []
    for cell in GEO_CELLS_KM:
        for elev in GEO_ELEVATIONS:
            c = cell_delay(elev, cell)
            rtt, diff = round(c.rtt_c_ms, 3), round(c.diff_ms, 3)
            for suffix, policy in (("fixed", "fixed"), ("sqrt", "sqrt")):
                out.append(Scenario(f"G_e{elev:g}_c{cell:g}_{suffix}", rtt, diff, policy=policy,
                                    m_values=M_GEOMETRY, group="G"))
    return out


def beam_scenarios() -> list[Scenario]:
    """B: load sweep of the main case, 50 km beam at 10 deg, all three policies."""
    from ntn_geometry import cell_delay
    c = cell_delay(10.0, 50.0)
    rtt, diff = round(c.rtt_c_ms, 3), round(c.diff_ms, 3)
    return [Scenario(f"B_{suffix}", rtt, diff, policy=policy, m_values=M_MAIN + M_UNSEEN_LOAD, group="B")
            for suffix, policy in (("fixed", "fixed"), ("rtthalf", "rtt-half"), ("sqrt", "sqrt"))]


def grid_scenarios() -> list[Scenario]:
    """F: points that complete an even sampling step in the figures.
    Fig. 7: M every 200 up to 4000. Fig. 4: D_diff every 0.5 ms."""
    ms = tuple(m for m in range(2200, 4000, 200) if m not in M_UNSEEN_LOAD)
    out = [Scenario(s.name, s.rtt_ms, s.diff_ms, policy=s.policy, m_values=ms, group="F")
           for s in beam_scenarios()]
    out += [Scenario(f"E3_d{d:g}", RTT_MS, d, m_values=(2000,), group="F") for d in (1.5, 2.5, 3.0)]
    return out


SETS = {"main": scenarios, "unseen": unseen_scenarios, "geometry": geometry_scenarios,
        "beam": beam_scenarios, "grid": grid_scenarios}


def part_paths(work: Path, sc: Scenario, pattern: str, m: int, run: int) -> tuple[Path, Path | None]:
    stem = f"{sc.name}_{pattern}_{m}_{run}"
    hist = work / f"{stem}_hist.csv" if (sc.hist and m == CDF_M) else None
    return work / f"{stem}.csv", hist


def one_run(exe: str, work: Path, sc: Scenario, pattern: str, m: int, run: int, samples: int) -> None:
    out, hist = part_paths(work, sc, pattern, m, run)
    if out.exists() and (hist is None or hist.exists()):
        return
    tmp_out = out.with_suffix(".tmp")
    tmp_out.unlink(missing_ok=True)
    args = [exe, f"--pattern={pattern}", f"--ueCount={m}", f"--nptMax={NPT_MAX}",
            f"--wbo={sc.wbo}", f"--rttMs={sc.rtt_ms}", f"--diffMs={sc.diff_ms}",
            f"--wboPolicy={sc.policy}", f"--mScale={sc.m_scale}", f"--scenario={sc.name}",
            f"--samples={samples}", f"--seed={SEED}", f"--run={run}",
            f"--outputFile={tmp_out.as_posix()}"]
    if hist:
        hist.unlink(missing_ok=True)
        args.append(f"--histFile={hist.as_posix()}")
    subprocess.run(args, check=True)
    tmp_out.rename(out)  # the part counts as done only after the run finished


def merge(paths: list[Path], target: Path) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for p in paths:
        with p.open(newline="", encoding="utf-8") as fh:
            rows.extend(csv.DictReader(fh))
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return rows


def mean_ci(vals: list[float]) -> tuple[float, float]:
    mean = sum(vals) / len(vals)
    if len(vals) < 2:
        return mean, 0.0
    sd = math.sqrt(sum((v - mean) ** 2 for v in vals) / (len(vals) - 1))
    return mean, 1.96 * sd / math.sqrt(len(vals))


def summarize(rows: list[dict[str, str]], target: Path) -> None:
    groups: dict[tuple[str, str, int], list[dict[str, str]]] = defaultdict(list)
    for r in rows:
        groups[(r["scenario"], r["pattern"], int(r["ue_count"]))].append(r)
    fields = ["scenario", "pattern", "ue_count", "rtt_ms", "diff_ms", "wbo_policy", "wbo_eff",
              "m_scale", "runs", "samples_per_run"]
    for key in ("ps", "da_ms", "dc_ms", "collision_prob", "tx_per_ue"):
        fields += [f"{key}_mean", f"{key}_ci95"]
    with target.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for (sc, pat, m), rs in sorted(groups.items()):
            out = {"scenario": sc, "pattern": pat, "ue_count": m, "rtt_ms": rs[0]["rtt_ms"],
                   "diff_ms": rs[0]["diff_ms"], "wbo_policy": rs[0]["wbo_policy"],
                   "wbo_eff": rs[0]["wbo_eff"], "m_scale": rs[0]["m_scale"], "runs": len(rs),
                   "samples_per_run": rs[0]["samples"]}
            for key in ("ps", "da_ms", "dc_ms", "collision_prob", "tx_per_ue"):
                mean, ci = mean_ci([float(r[key]) for r in rs])
                out[f"{key}_mean"] = f"{mean:.6f}"
                out[f"{key}_ci95"] = f"{ci:.6f}"
            w.writerow(out)


def collect(work: Path, raw: Path = RAW_DIR) -> None:
    parts = sorted(p for p in work.glob("*.csv") if not p.name.endswith("_hist.csv"))
    hists = sorted(work.glob("*_hist.csv"))
    if not parts:
        raise SystemExit(f"no part files in {work}")
    rows = merge(parts, raw / "ntn_runs.csv")
    if hists:
        merge(hists, raw / f"ntn_hist_M{CDF_M}.csv")
    summarize(rows, raw / "ntn_summary.csv")
    print(f"collected {len(rows)} runs, {len(hists)} histograms -> {raw}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--exe", help="beam-ra-ntn-sim executable")
    ap.add_argument("--runs", type=int, default=30)
    ap.add_argument("--samples", type=int, default=3334)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--set", choices=tuple(SETS), default="main",
                    help="main = E0-E4 -> results/raw; other sets -> results/raw/<set>")
    ap.add_argument("--work", default="", help="directory for part files (default: <raw>/parts)")
    ap.add_argument("--only", default="", help="comma-separated groups or scenario names")
    ap.add_argument("--collect", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    raw = RAW_DIR if a.set == "main" else RAW_DIR / a.set
    work = Path(a.work) if a.work else raw / "parts"

    chosen = SETS[a.set]()
    if a.only:
        keys = set(a.only.split(","))
        chosen = [s for s in chosen if s.name in keys or s.group in keys]
    jobs = [(sc, p, m, r) for sc in chosen for p in PATTERNS for m in sc.m_values
            for r in range(1, a.runs + 1)]

    if a.list:
        for sc in chosen:
            print(f"{sc.name:14s} rtt={sc.rtt_ms:<6g} diff={sc.diff_ms:<5g} policy={sc.policy:8s} "
                  f"wbo={sc.wbo:<5d} m_scale={sc.m_scale:g} points={len(PATTERNS) * len(sc.m_values)}")
        print(f"{len(jobs)} runs")
        return
    if a.collect:
        collect(work, raw)
        return
    if not a.exe:
        raise SystemExit("--exe is required to run the matrix")

    work.mkdir(parents=True, exist_ok=True)
    done = 0

    def task(job):
        nonlocal done
        one_run(a.exe, work, *job, a.samples)
        done += 1
        if done % 200 == 0 or done == len(jobs):
            print(f"  {done}/{len(jobs)} runs", flush=True)

    with ThreadPoolExecutor(a.jobs) as pool:
        list(pool.map(task, jobs))
    collect(work, raw)


if __name__ == "__main__":
    main()
