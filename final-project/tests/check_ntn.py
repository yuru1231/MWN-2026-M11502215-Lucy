#!/usr/bin/env python3
"""Checks the final-project ns-3 matrix.

1. Conservation: successes + failures = UEs in every run.
2. Completeness: every (scenario, pattern, M) point of run_ntn.scenarios() is present.
3. E0 regression: with RTT = D_diff = 0 the NTN simulator reproduces the A4
   runs (A4-baseline/results/baseline/raw/fig4_runs.csv) count for count.
4. Delay sanity: D_c - D_a lies in [RTT_c, RTT_c + D_diff] (+ one slot of rounding).
5. Simulation vs extended analysis (ntn_analysis.analyse_ntn): |dP_S| and
   relative dD_c. Points beyond the tolerance are listed as WARN, not FAIL,
   because the analysis is an approximation (Poisson collisions and
   per-retry independent delay).
"""

from __future__ import annotations

import csv
import sys
from functools import lru_cache
from pathlib import Path

FP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FP / "scripts"))
from ntn_analysis import DELTA_MS, PATTERNS, analyse_ntn  # noqa: E402
from run_ntn import NPT_MAX, PATTERNS as RUN_PATTERNS, SETS  # noqa: E402

RAW = FP / "results" / "raw"
A4_RUNS = FP.parent / "A4-baseline" / "results" / "baseline" / "raw" / "fig4_runs.csv"
PS_TOL = 0.005   # absolute
DC_TOL = 0.02    # relative
COUNTS = ("ues", "successes", "failures", "transmissions", "collided_transmissions")


@lru_cache(maxsize=None)
def analysis(pattern: str, m: int, wbo: int, rtt: float, diff: float) -> dict:
    return analyse_ntn(PATTERNS[pattern], m, NPT_MAX, wbo, rtt, diff)


def read(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main() -> int:
    global RAW
    if len(sys.argv) > 1:  # optional: another raw directory
        RAW = Path(sys.argv[1])
    failures = 0
    runs = read(RAW / "ntn_runs.csv")
    summary = read(RAW / "ntn_summary.csv")

    for r in runs:
        if int(r["successes"]) + int(r["failures"]) != int(r["ues"]):
            print("FAIL conservation", r["scenario"], r["pattern"], r["ue_count"], r["run"])
            failures += 1

    have = {(s["scenario"], s["pattern"], int(s["ue_count"])): s for s in summary}
    missing = 0
    # results/raw/<set> holds only that set's matrix (no E0)
    for sc in SETS.get(RAW.name, SETS["main"])():
        for p in RUN_PATTERNS:
            for m in sc.m_values:
                if (sc.name, p, m) not in have:
                    missing += 1
    print(f"completeness: {len(have)} points present, {missing} missing")
    failures += missing > 0

    e0 = [r for r in runs if r["scenario"] == "E0"]
    if e0 and A4_RUNS.exists():
        a4 = {(r["pattern"], r["ue_count"], r["run"]): r for r in read(A4_RUNS)}
        bad = compared = 0
        for r in e0:
            ref = a4.get((r["pattern"], r["ue_count"], r["run"]))
            if ref is None or r["samples"] != ref["samples"]:
                continue
            compared += 1
            if any(r[k] != ref[k] for k in COUNTS):
                bad += 1
        print(f"E0 regression vs A4: {compared} of {len(e0)} runs comparable, {bad} differ")
        failures += bad > 0 or compared == 0

    worst_ps, worst_dc, warns, bad_delay = 0.0, 0.0, 0, 0
    for s in summary:
        rtt, diff = float(s["rtt_ms"]), float(s["diff_ms"])
        da, dc = float(s["da_ms_mean"]), float(s["dc_ms_mean"])
        lo = rtt - 1e-9
        hi = rtt + diff + DELTA_MS + 1e-9
        if not lo <= dc - da <= hi:
            print(f"FAIL delay {s['scenario']} ({s['pattern']}) M={s['ue_count']}: Dc-Da={dc - da:.3f}")
            bad_delay += 1
        a = analysis(s["pattern"], int(s["ue_count"]), int(s["wbo_eff"]), rtt, diff)
        dps = abs(float(s["ps_mean"]) - a["ps"])
        ddc = abs(dc - a["dc_ms"]) / a["dc_ms"]
        worst_ps, worst_dc = max(worst_ps, dps), max(worst_dc, ddc)
        if dps > PS_TOL or ddc > DC_TOL:
            warns += 1
            print(f"WARN {s['scenario']:13s} ({s['pattern']}) M={s['ue_count']:>4}: "
                  f"Ps sim {float(s['ps_mean']):.4f} anal {a['ps']:.4f} | "
                  f"Dc sim {dc:.2f} anal {a['dc_ms']:.2f} ms")
    failures += bad_delay
    print(f"{len(runs)} runs, {len(summary)} points; sim vs analysis: max |dPs| = {worst_ps:.4f}, "
          f"max rel dDc = {worst_dc:.2%}, {warns} points beyond tolerance")
    print("PASS" if failures == 0 else f"{failures} FAILURES")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
