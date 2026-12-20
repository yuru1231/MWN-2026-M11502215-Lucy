#!/usr/bin/env python3
"""Held-out test of the backoff rule W = 0.4 sqrt(M RTT/Delta) (kappa not re-tuned).

    python scripts/unseen_conditions.py --predict   # analysis only, BEFORE the ns-3 runs
    python scripts/unseen_conditions.py             # ns-3 vs prediction -> results/unseen.md

The prediction file is never overwritten, so it stays the one written before the runs.
"""

from __future__ import annotations

import csv
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

FP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FP / "scripts"))
from ntn_analysis import PATTERNS, analyse_ntn, effective_wbo  # noqa: E402
from run_ntn import NPT_MAX, W_BO, unseen_scenarios  # noqa: E402

RAW = FP / "results" / "raw" / "unseen"
PRED = RAW / "prediction.csv"
OUT = FP / "results" / "unseen.md"
POLICIES = ("fixed", "rtthalf", "sqrt")


def predict() -> None:
    if PRED.exists():
        raise SystemExit(f"{PRED} exists; the prediction is not overwritten")
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    rows, best = [], {}
    for sc in unseen_scenarios():
        for pat in ("ii", "iii", "iv"):
            for m in sc.m_values:
                w = effective_wbo(sc.policy, W_BO, sc.rtt_ms, m)
                a = analyse_ntn(PATTERNS[pat], m, NPT_MAX, w, sc.rtt_ms, sc.diff_ms)
                key = (sc.group, pat, m)
                if key not in best:  # coarse sweep: how far is the rule from the best window?
                    best[key] = min(
                        (analyse_ntn(PATTERNS[pat], m, NPT_MAX, int(x), sc.rtt_ms,
                                     sc.diff_ms)["dc_ms"], int(x))
                        for x in np.unique(np.round(np.geomspace(120, 12000, 13))))
                rows.append({"written": now, "scenario": sc.name, "pattern": pat, "ue_count": m,
                             "wbo_eff": w, "ps": f"{a['ps']:.6f}", "dc_ms": f"{a['dc_ms']:.4f}",
                             "tx_per_ue": f"{a['tx_per_ue']:.4f}",
                             "best_w": best[key][1], "best_dc_ms": f"{best[key][0]:.4f}"})
                print(rows[-1], flush=True)
    RAW.mkdir(parents=True, exist_ok=True)
    with PRED.open("w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)


def read(path: Path) -> dict:
    with path.open(newline="", encoding="utf-8") as fh:
        return {(r["scenario"], r["pattern"], int(r["ue_count"])): r for r in csv.DictReader(fh)}


def report() -> None:
    sim, pred = read(RAW / "ntn_summary.csv"), read(PRED)
    written = next(iter(pred.values()))["written"]
    lines = ["# Held-out conditions (kappa = 0.4, not re-tuned)", "",
             "- Design range of kappa: M = 100-2000, RTT_c = 12.9-41.8 ms.",
             "- U1: LEO-600 (25.77 ms / 3.12 ms) with M = 3000, 4000. "
             "U2: GEO (541.46 ms / 10.3 ms) with M = 500, 1000, 2000.",
             f"- Predictions: extended analysis, written {written}, before the ns-3 runs.",
             "- ns-3: mean over 30 runs x 3,334 samples; D_c counts successful UEs only, so compare "
             "it together with P_S.", "",
             "| Case | Pattern | M | Policy | W_BO | P_S | tx / UE | D_c ns-3 (ms, 95% CI) | "
             "D_c predicted | vs fixed |", "|---|---|---:|---|---:|---:|---:|---:|---:|---:|"]
    for sc in unseen_scenarios():
        if sc.policy != "fixed":
            continue
        for pat in ("ii", "iii", "iv"):
            for m in sc.m_values:
                base = float(sim[(sc.name, pat, m)]["dc_ms_mean"])
                for pol in POLICIES:
                    k = (f"{sc.group}_{pol}", pat, m)
                    r, p = sim[k], pred[k]
                    dc = float(r["dc_ms_mean"])
                    lines.append(
                        f"| {sc.group} | ({pat}) | {m} | {pol} | {r['wbo_eff']} | "
                        f"{float(r['ps_mean']):.4f} | {float(r['tx_per_ue_mean']):.3f} | "
                        f"{dc:.2f} ± {float(r['dc_ms_ci95']):.2f} | {float(p['dc_ms']):.2f} | "
                        f"{'–' if pol == 'fixed' else f'{(dc / base - 1) * 100:+.1f}%'} |")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    predict() if "--predict" in sys.argv else report()
