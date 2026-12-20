#!/usr/bin/env python3
"""Load sweep of the main case (set B): 50 km LEO-600 beam at 10 deg, M = 100..4000.

    python scripts/beam_load.py --predict   # analysis only, BEFORE the ns-3 runs
    python scripts/beam_load.py             # -> results/beam.md + results/figures/fig7_beam_load.png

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
from run_ntn import NPT_MAX, W_BO, beam_scenarios  # noqa: E402

RAW = FP / "results" / "raw" / "beam"
GRID = FP / "results" / "raw" / "grid"
PRED = RAW / "prediction.csv"
OUT = FP / "results" / "beam.md"
PATS = ("ii", "iii", "iv")
KEYS = ("ps", "dc_ms", "tx_per_ue")


def predict() -> None:
    if PRED.exists():
        raise SystemExit(f"{PRED} exists; the prediction is not overwritten")
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    rows = []
    for sc in beam_scenarios():
        for pat in PATS:
            for m in sc.m_values:
                w = effective_wbo(sc.policy, W_BO, sc.rtt_ms, m)
                a = analyse_ntn(PATTERNS[pat], m, NPT_MAX, w, sc.rtt_ms, sc.diff_ms)
                rows.append({"written": now, "scenario": sc.name, "pattern": pat, "ue_count": m,
                             "rtt_ms": sc.rtt_ms, "diff_ms": sc.diff_ms, "wbo_eff": w,
                             **{k: f"{a[k]:.6f}" for k in KEYS}})
    RAW.mkdir(parents=True, exist_ok=True)
    with PRED.open("w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    print(f"wrote {PRED} ({len(rows)} points)")


def read(path: Path) -> dict:
    with path.open(newline="", encoding="utf-8") as fh:
        return {(r["scenario"], r["pattern"], int(r["ue_count"])): r for r in csv.DictReader(fh)}


def val(r: dict, key: str) -> float:
    return float(r[key + "_mean"] if key + "_mean" in r else r[key])


def table(src: dict, title: str) -> list[str]:
    ci = "dc_ms_ci95" in next(iter(src.values()))
    pm = lambda r: f" ± {float(r['dc_ms_ci95']):.2f}" if ci else ""  # noqa: E731
    out = [f"## {title}", "",
           "| Pattern | M | D_c fixed (ms) | D_c RTT/2 (ms) | D_c sqrt (ms) | RTT/2 vs fixed | sqrt vs fixed "
           "| P_S fixed / RTT/2 / sqrt | tx per UE fixed / RTT/2 / sqrt |",
           "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for pat in PATS:
        for m in sorted({m for s, p, m in src if s == "B_fixed" and p == pat}):
            f, h, s = (src[(f"B_{x}", pat, m)] for x in ("fixed", "rtthalf", "sqrt"))
            d = [val(x, "dc_ms") for x in (f, h, s)]
            out.append(f"| ({pat}) | {m} | {d[0]:.1f}{pm(f)} | {d[1]:.1f}{pm(h)} | {d[2]:.1f}{pm(s)} | "
                       f"{(d[1] / d[0] - 1) * 100:+.1f}% | {(d[2] / d[0] - 1) * 100:+.1f}% | "
                       + " / ".join(f"{val(x, 'ps'):.3f}" for x in (f, h, s)) + " | "
                       + " / ".join(f"{val(x, 'tx_per_ue'):.2f}" for x in (f, h, s)) + " |")
    return out + [""]


def plot() -> None:
    """ns-3 only: all runs at all simulated M; the line joins the 30-run means."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from plot_ntn import FIG, draw_runs, load_runs, style_ax
    styles = (("B_fixed", "#1f1f1c", "D", "-", "fixed W_BO = 120"),
              ("B_rtthalf", "#f2a600", "v", "--", "W_BO = RTT/(2Δ)"),
              ("B_sqrt", "#00b894", "s", "-", "W_BO = 0.4·√(M·RTT/Δ)"))
    runs = load_runs(RAW / "ntn_runs.csv", GRID / "ntn_runs.csv")
    fig, axes = plt.subplots(2, 3, figsize=(15, 8), sharex=True, sharey="row")
    for col, pat in enumerate(PATS):
        for row, (key, ylabel) in enumerate((("dc_ms", "mean completion delay D_c (ms)"),
                                             ("ps", "success probability P_S"))):
            ax = axes[row][col]
            for name, color, mk, ls, _ in styles:
                ms = sorted(m for (s, p, m) in runs if s == name and p == pat)
                draw_runs(ax, ms, [runs[(name, pat, m)] for m in ms], key, dict(color=color, marker=mk, ls=ls))
            style_ax(ax)
            ax.set_ylim(0, 110 if row == 0 else 1.03)
            if row == 0:
                ax.set_title(f"pattern ({pat})")
            else:
                ax.set_xlabel("M (number of UEs)")
            if col == 0:
                ax.set_ylabel(ylabel)
    h = [plt.Line2D([], [], color=c, marker=mk, ls=ls, mfc="white", ms=7, label=lab) for _, c, mk, ls, lab in styles]
    fig.legend(handles=h, loc="upper center", ncol=3, frameon=False, fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    path = FIG / "fig7_beam_load.png"
    fig.savefig(path, dpi=160, facecolor="white")
    print("wrote", path)


def report() -> None:
    pred = read(PRED)
    sim = read(RAW / "ntn_summary.csv") if (RAW / "ntn_summary.csv").exists() else None
    sc = beam_scenarios()[0]
    lines = ["# Load sweep of the 50 km LEO-600 beam at 10° (set B, kappa = 0.4)", "",
             f"- RTT_c = {sc.rtt_ms} ms, D_diff = {sc.diff_ms} ms round trip (scripts/ntn_geometry.py).",
             f"- Predictions: extended analysis, written {next(iter(pred.values()))['written']}."]
    if sim:
        dps = max(abs(val(sim[k], "ps") - val(pred[k], "ps")) for k in pred)
        ddc = max(abs(val(sim[k], "dc_ms") / val(pred[k], "dc_ms") - 1) for k in pred)
        lines.append(f"- ns-3 vs prediction, {len(pred)} points: max |ΔP_S| = {dps:.4f}, "
                     f"max relative ΔD_c = {ddc * 100:.2f}%.")
        geo = read(FP / "results" / "raw" / "geometry" / "ntn_summary.csv")
        cols = ("ps_mean", "dc_ms_mean", "tx_per_ue_mean")
        pairs = [(geo[(f"G_e10_c50_{x}", p, m)], sim[(f"B_{x}", p, m)])
                 for x in ("fixed", "sqrt") for p in PATS for m in (1000, 2000)]
        same = sum(all(a[c] == b[c] for c in cols) for a, b in pairs)
        lines.append(f"- Same seeds as set G at M = 1000, 2000: {same} of {len(pairs)} points are identical.")
        fill = read(GRID / "ntn_summary.csv") if (GRID / "ntn_summary.csv").exists() else {}
        fill = {k: r for k, r in fill.items() if k[0].startswith("B_")}
        if fill:
            lines.append(f"- Fill-in runs at M = 2200-3800 (--set grid): {len(fill)} points, run after the sweep; "
                         "no prediction was saved for them.")
        sim.update(fill)
        ch = [val(sim[("B_sqrt", p, m)], "dc_ms") / val(r, "dc_ms") - 1
              for (s, p, m), r in sim.items() if s == "B_fixed"]
        lines.append(f"- sqrt vs fixed: lower D_c at {sum(c < 0 for c in ch)} of {len(ch)} points; "
                     f"changes from {min(ch) * 100:+.1f}% to {max(ch) * 100:+.1f}%.")
        lines += ["", *table(sim, "ns-3 (30 runs x 3,334 samples, 95% CI)")]
    else:
        lines += ["- **ns-3 runs pending: every number below is a prediction.**", ""]
    lines += table(pred, "Prediction (analysis, written before the runs)")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    if sim:
        plot()


if __name__ == "__main__":
    predict() if "--predict" in sys.argv else report()
