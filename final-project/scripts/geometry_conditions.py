#!/usr/bin/env python3
"""Elevation experiment (set G): RTT_c and D_diff from scripts/ntn_geometry.py.

    python scripts/geometry_conditions.py --predict   # analysis only, BEFORE the ns-3 runs
    python scripts/geometry_conditions.py             # ns-3 vs prediction -> results/geometry.md
    python scripts/geometry_conditions.py --max-cell  # analysis only: TR 38.821 maximum 1,000 km cell

The prediction file is never overwritten, so it stays the one written before the runs.
"""

from __future__ import annotations

import csv
import sys
from datetime import datetime
from pathlib import Path

FP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FP / "scripts"))
from ntn_analysis import PATTERNS, analyse_ntn, effective_wbo  # noqa: E402
from ntn_geometry import C_KM_PER_MS, RE_KM, central_angle, range_at_angle_km, slant_range_km  # noqa: E402
from run_ntn import NPT_MAX, W_BO, geometry_scenarios  # noqa: E402

RAW = FP / "results" / "raw" / "geometry"
PRED = RAW / "prediction.csv"
OUT = FP / "results" / "geometry.md"


def predict() -> None:
    if PRED.exists():
        raise SystemExit(f"{PRED} exists; the prediction is not overwritten")
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    rows = []
    for sc in geometry_scenarios():
        for pat in ("ii", "iii", "iv"):
            for m in sc.m_values:
                w = effective_wbo(sc.policy, W_BO, sc.rtt_ms, m)
                a = analyse_ntn(PATTERNS[pat], m, NPT_MAX, w, sc.rtt_ms, sc.diff_ms)
                rows.append({"written": now, "scenario": sc.name, "pattern": pat, "ue_count": m,
                             "rtt_ms": sc.rtt_ms, "diff_ms": sc.diff_ms, "wbo_eff": w,
                             "ps": f"{a['ps']:.6f}", "dc_ms": f"{a['dc_ms']:.4f}",
                             "tx_per_ue": f"{a['tx_per_ue']:.4f}"})
    RAW.mkdir(parents=True, exist_ok=True)
    with PRED.open("w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    print(f"wrote {PRED} ({len(rows)} points)")


def read(path: Path) -> dict:
    with path.open(newline="", encoding="utf-8") as fh:
        return {(r["scenario"], r["pattern"], int(r["ue_count"])): r for r in csv.DictReader(fh)}


def table(src: dict, title: str, ci: bool) -> list[str]:
    lines = [f"## {title}", "",
             "| Cell | Elevation | RTT_c (ms) | D_diff (ms) | Pattern | M | W_BO sqrt | "
             "P_S fixed → sqrt | D_c fixed (ms) | D_c sqrt (ms) | Change |",
             "|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|"]
    for sc in geometry_scenarios():
        if sc.policy != "fixed":
            continue
        base = sc.name[: -len("fixed")]
        for pat in ("ii", "iii", "iv"):
            for m in sc.m_values:
                f, s = src[(sc.name, pat, m)], src[(base + "sqrt", pat, m)]
                df, ds = float(f[_k(f, "dc_ms")]), float(s[_k(s, "dc_ms")])
                pm = lambda r: f" ± {float(r['dc_ms_ci95']):.2f}" if ci else ""  # noqa: E731
                cell, elev = base.split("_")[2][1:], base.split("_")[1][1:]
                lines.append(f"| {cell} km | {elev}° | {sc.rtt_ms:.2f} | {sc.diff_ms:.3f} | ({pat}) | {m} | "
                             f"{s['wbo_eff']} | {float(f[_k(f, 'ps')]):.3f} → {float(s[_k(s, 'ps')]):.3f} | "
                             f"{df:.1f}{pm(f)} | {ds:.1f}{pm(s)} | {(ds / df - 1) * 100:+.1f}% |")
    return lines + [""]


def _k(r: dict, key: str) -> str:
    return key + "_mean" if key + "_mean" in r else key


def report() -> None:
    pred = read(PRED)
    lines = ["# Elevation experiment (set G, kappa = 0.4)", "",
             "- RTT_c and D_diff from scripts/ntn_geometry.py: LEO 600 km, transparent, gateway at the "
             "same elevation as the cell centre, Earth-fixed disc cell.",
             "- 50 km: LEO-600 S-band beam (TR 38.821 Table 6.1.1.1-1). 475 km: cell whose round-trip spread at 10° equals the 3.12 ms used in E2 (not a 3GPP value).",
             f"- Predictions: extended analysis, written {next(iter(pred.values()))['written']}.", ""]
    sim_path = RAW / "ntn_summary.csv"
    if sim_path.exists():
        lines += table(read(sim_path), "ns-3 (30 runs x 3,334 samples, 95% CI)", True)
    lines += table(pred, "Prediction (analysis, written before the runs)", False)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def max_cell() -> None:
    """1,000 km cell with its far edge at 10 deg (TR 38.821 maximum footprint). No ns-3 runs."""
    far = slant_range_km(10.0)
    near = range_at_angle_km(central_angle(10.0) - 1000.0 / RE_KM)
    diff = 2.0 * (far - near) / C_KM_PER_MS
    rtt = 4.0 * far / C_KM_PER_MS - diff     # the farthest UE has the maximum RTT, 25.77 ms
    print(f"one-way differential {diff / 2:.3f} ms (TR 38.821: 3.12); RTT_c {rtt:.2f}, D_diff {diff:.2f} ms")
    for pat in ("ii", "iii", "iv"):
        for m in (1000, 2000):
            w = effective_wbo("sqrt", W_BO, rtt, m)
            f, s = (analyse_ntn(PATTERNS[pat], m, NPT_MAX, x, rtt, diff) for x in (W_BO, w))
            print(f"({pat}) M={m} W={w} P_S {f['ps']:.3f} -> {s['ps']:.3f}  D_c {f['dc_ms']:.1f} -> "
                  f"{s['dc_ms']:.1f} ms ({(s['dc_ms'] / f['dc_ms'] - 1) * 100:+.1f}%)")


if __name__ == "__main__":
    if "--max-cell" in sys.argv:
        max_cell()
    else:
        predict() if "--predict" in sys.argv else report()
