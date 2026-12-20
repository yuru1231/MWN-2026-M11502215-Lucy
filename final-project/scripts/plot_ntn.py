#!/usr/bin/env python3
"""Figures and tables of the final project (NTN delay + delay-aware backoff).

Figures        = ns-3 output only: every simulated point and every run is drawn, nothing is
                 resampled or smoothed. Lines join the 30-run means. No analysis curves.
Tables         = ns-3 next to the extended analysis (ntn_analysis.analyse_ntn)
Baseline       = A4 data (A4-baseline/results/baseline/raw/fig4_summary.csv) and A4 analysis

    python scripts/plot_ntn.py                 # results/raw -> results/figures + results/tables.md
    python scripts/plot_ntn.py --raw <dir> --placeholder "<text>"   # test data, stamped on every figure
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

FP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FP / "scripts"))
from ntn_analysis import (DELTA_MS, LEO600_DIFF_MS, LEO600_RTT_MS, PATTERNS,  # noqa: E402
                          analyse_ntn, effective_wbo)
from run_ntn import CDF_M, NPT_MAX, W_BO, W_SWEEP  # noqa: E402

A4_RUNS = FP.parent / "A4-baseline" / "results" / "baseline" / "raw" / "fig4_runs.csv"
A4_HIST = FP.parent / "A4-baseline" / "results" / "baseline" / "raw" / "fig4_hist_M1000.csv"
A4_SUMMARY = FP.parent / "A4-baseline" / "results" / "baseline" / "raw" / "fig4_summary.csv"
FIG = FP / "results" / "figures"
PATS = ("ii", "iii", "iv")
INK = "#1f1f1c"
MUTED = "#6b6b66"
GRID = "#e2e2dc"
# Validated categorical slots 1-4 (dataviz reference palette, light mode); baseline = ink.
SC = {
    "base": dict(color=INK, marker="D", ls="-", label="Baseline (terrestrial, A4)"),
    "E1": dict(color="#257de0", marker="o", ls="-", label="E1: common RTT 25.77 ms"),
    "E2": dict(color="#f47230", marker="^", ls="-", label="E2: RTT + D_diff 3.12 ms (W_BO=120)"),
    "E4_sqrt": dict(color="#00b894", marker="s", ls="-", label="Policy: W = 0.4·√(M·RTT/Δ)"),
    "E4_rtthalf": dict(color="#f2a600", marker="v", ls="--", label="Policy: W = RTT/(2Δ)"),
}
PLACEHOLDER = ""
NOTE = ""  # footnote when the NTN ns-3 data are not there yet


def style_ax(ax):
    ax.grid(True, color=GRID, linewidth=0.6, zorder=0)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def stamp(fig):
    if NOTE:
        fig.text(0.995, 0.005, NOTE, ha="right", va="bottom", fontsize=8.5, color=MUTED)
    if PLACEHOLDER:
        fig.text(0.5, 0.5, PLACEHOLDER, ha="center", va="center", fontsize=22, color="#d03030",
                 alpha=0.35, rotation=20, zorder=100)


def save(fig, name):
    stamp(fig)
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / name, dpi=160, facecolor="white")
    plt.close(fig)
    print("wrote", FIG / name)


def read(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


@lru_cache(maxsize=None)
def anal(pattern: str, m: int, wbo: int, rtt: float, diff: float) -> dict:
    return analyse_ntn(PATTERNS[pattern], m, NPT_MAX, wbo, rtt, diff)


SC_PARAMS = {  # scenario -> (rtt, diff, policy, fixed wbo)
    "base": (0.0, 0.0, "fixed", W_BO),
    "E1": (LEO600_RTT_MS, 0.0, "fixed", W_BO),
    "E2": (LEO600_RTT_MS, LEO600_DIFF_MS, "fixed", W_BO),
    "E4_sqrt": (LEO600_RTT_MS, LEO600_DIFF_MS, "sqrt", W_BO),
    "E4_rtthalf": (LEO600_RTT_MS, LEO600_DIFF_MS, "rtt-half", W_BO),
}


def anal_sc(sc: str, pattern: str, m: int) -> dict:
    rtt, diff, pol, w = SC_PARAMS[sc]
    return anal(pattern, m, effective_wbo(pol, w, rtt, m), rtt, diff)


def load(raw: Path):
    global NOTE
    summ = {}
    if (raw / "ntn_summary.csv").exists():
        for r in read(raw / "ntn_summary.csv"):
            summ[(r["scenario"], r["pattern"], int(r["ue_count"]))] = r
    else:
        NOTE = ("NTN scenarios: analysis only (ns-3 matrix pending). "
                "Baseline markers: A4 ns-3 runs.")
        print("note:", NOTE)
    grid = raw / "grid" / "ntn_summary.csv"   # fill-in points (run_ntn.py --set grid)
    if grid.exists():
        for r in read(grid):
            summ[(r["scenario"], r["pattern"], int(r["ue_count"]))] = r
    for r in read(A4_SUMMARY):  # baseline: A4 runs, D_c = D_a
        r = dict(r, scenario="base", dc_ms_mean=r["da_ms_mean"], dc_ms_ci95=r["da_ms_ci95"])
        summ[("base", r["pattern"], int(r["ue_count"]))] = r
    for (s, p, m), r in list(summ.items()):  # E0 (NTN code, rtt=0) adds tx/UE to the baseline
        if s == "E0" and ("base", p, m) in summ and "tx_per_ue_mean" in r:
            summ[("base", p, m)]["tx_per_ue_mean"] = r["tx_per_ue_mean"]
    hist = defaultdict(lambda: defaultdict(float))  # (scenario, pattern, kind) -> index -> count
    hp = raw / "ntn_hist_M1000.csv"
    if hp.exists():
        for r in read(hp):
            hist[(r["scenario"], r["pattern"], r["kind"])][int(r["index"])] += float(r["count"])
    for r in read(A4_HIST):   # baseline: no feedback delay, so completion slot = success slot
        if r["kind"] == "slot":
            for kind in ("slot", "completion"):
                hist[("base", r["pattern"], kind)][int(r["index"])] += float(r["count"])
    return summ, hist


def load_runs(*files: Path) -> dict:
    """(scenario, pattern, M) -> one row per ns-3 run."""
    runs = defaultdict(list)
    for f in files:
        if f.exists():
            for r in read(f):
                runs[(r["scenario"], r["pattern"], int(r["ue_count"]))].append(r)
    for r in read(A4_RUNS):   # baseline: no feedback delay, so D_c = D_a
        runs[("base", r["pattern"], int(r["ue_count"]))].append(dict(r, dc_ms=r["da_ms"]))
    return runs


def draw_runs(ax, xs, rows, key, st):
    """All runs as points; the line joins the mean of the runs at each simulated x."""
    ys = [[float(r[key]) for r in rs] for rs in rows]
    ax.plot(xs, [sum(y) / len(y) for y in ys], color=st["color"], ls=st["ls"], lw=1.8, zorder=2)
    ax.plot([x for x, y in zip(xs, ys) for _ in y], [v for y in ys for v in y], ls="none",
            marker=st["marker"], ms=5, mew=1.0, mec=st["color"], mfc="white", zorder=3)


def legend(fig, keys, ncol=3):
    h = [Line2D([], [], color=SC[k]["color"], ls=SC[k]["ls"], lw=2, marker=SC[k]["marker"],
                mfc="white", mec=SC[k]["color"], ms=7, mew=1.5, label=SC[k]["label"]) for k in keys]
    fig.legend(handles=h, loc="upper center", ncol=ncol, frameon=False, fontsize=9.5,
               handlelength=2.6, columnspacing=1.4)


def plot_vs_m(runs, key, keys, fname, ylabel, ylim):
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.0), sharey=True)
    for ax, pat in zip(axes, PATS):
        for k in keys:
            ms = sorted(m for (s, p, m) in runs if s == k and p == pat and m <= 2000)
            draw_runs(ax, ms, [runs[(k, pat, m)] for m in ms], key, SC[k])
        style_ax(ax)
        ax.set(title=f"pattern ({pat})", xlabel="M (number of UEs)", xlim=(0, 2050), ylim=ylim)
    axes[0].set_ylabel(ylabel)
    legend(fig, keys)
    fig.tight_layout(rect=(0, 0, 1, 0.86))
    save(fig, fname)


def run_cdfs(raw: Path, keys, m=CDF_M) -> dict:
    """(scenario, pattern) -> array [run, slot]: the CDF of D_c in each ns-3 run on its own."""
    counts = defaultdict(lambda: defaultdict(dict))
    for r in read(raw / f"ntn_hist_M{m}.csv"):
        if r["kind"] == "completion" and r["scenario"] in keys:
            counts[(r["scenario"], r["pattern"])][int(r["run"])][int(r["index"])] = int(r["count"])
    for r in read(A4_HIST):   # baseline: no feedback delay, so completion slot = success slot
        if r["kind"] == "slot" and int(r["ue_count"]) == m:
            counts[("base", r["pattern"])][int(r["run"])][int(r["index"])] = int(r["count"])
    last = max(max(h) for runs in counts.values() for h in runs.values())
    out = {}
    for key, runs in counts.items():
        c = np.zeros((len(runs), last + 1))
        for i, h in enumerate(runs.values()):
            c[i, list(h)] = list(h.values())
        out[key] = np.cumsum(c, axis=1) / c.sum(axis=1, keepdims=True)
    return out


def plot_dc_cdf(raw, fname):
    """Mean of the 30 per-run CDFs, at every slot (0.0208 ms)."""
    keys = ("base", "E1", "E2", "E4_sqrt")
    cdfs = run_cdfs(raw, keys)
    fig, axes = plt.subplots(3, 1, figsize=(13, 13), sharex=True)
    for ax, pat in zip(axes, PATS):
        for k in keys:
            y = cdfs[(k, pat)].mean(axis=0)
            t = np.arange(len(y)) * DELTA_MS
            ax.step(t, y, where="post", color=SC[k]["color"], lw=1.8, label=SC[k]["label"])
        style_ax(ax)
        ax.set(title=f"pattern ({pat}), M = {CDF_M} UEs per burst", xlim=(0, t[-1]), ylim=(0, 1.03),
               ylabel="CDF of D_c (mean of 30 runs)")
    axes[-1].set_xlabel("completion delay D_c (ms)")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=2, frameon=False, fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    save(fig, fname)


def plot_diff_sweep(runs, fname, m=2000):
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), sharey=True)
    for ax, pat in zip(axes, PATS):
        pts = sorted((float(rs[0]["diff_ms"]), s) for (s, p, mm), rs in runs.items()
                     if p == pat and mm == m and (s in ("E1", "E2") or s.startswith("E3_")))
        draw_runs(ax, [d for d, _ in pts], [runs[(s, pat, m)] for _, s in pts], "ps", SC["E2"])
        base = [float(r["ps"]) for r in runs[("base", pat, m)]]
        ax.axhline(sum(base) / len(base), color=INK, lw=1.2, ls="--", zorder=1)
        style_ax(ax)
        ax.set(title=f"pattern ({pat}), M = {m}, RTT_c = 25.77 ms, W_BO = 120",
               xlabel="max differential delay D_diff (ms)", ylim=(0, 1.03))
    axes[0].set_ylabel("$P_S$")
    h = [Line2D([], [], color=SC["E2"]["color"], lw=2, marker="^", mfc="white", ms=7, label="ns-3, NTN delay"),
         Line2D([], [], color=INK, lw=1.2, ls="--", label="ns-3, terrestrial baseline (A4)")]
    fig.legend(handles=h, loc="upper center", ncol=2, frameon=False, fontsize=9.5)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    save(fig, fname)


def plot_wbo_sweep(runs, fname, m=2000):
    w_sim = sorted([(w, f"E4_w{w}") for w in W_SWEEP] + [(W_BO, "E2")])
    fig, axes = plt.subplots(2, 3, figsize=(15, 8.2), sharex=True, sharey="row")
    for col, pat in enumerate(PATS):
        for row, (key, lab) in enumerate((("ps", "$P_S$"), ("dc_ms", "mean completion delay D_c (ms)"))):
            ax = axes[row, col]
            draw_runs(ax, [w for w, _ in w_sim], [runs[(s, pat, m)] for _, s in w_sim], key, SC["E2"])
            for pk in ("E4_sqrt", "E4_rtthalf"):
                rs = runs[(pk, pat, m)]
                ax.plot([int(r["wbo_eff"]) for r in rs], [float(r[key]) for r in rs], ls="none",
                        marker=SC[pk]["marker"], ms=9, color=SC[pk]["color"], zorder=4)
            style_ax(ax)
            ax.set_xscale("log")
            ax.set_xticks([w for w, _ in w_sim], [str(w) for w, _ in w_sim])
            ax.minorticks_off()
            ax.set_ylim(0, 1.03 if row == 0 else 110)
            if row == 0:
                ax.set_title(f"pattern ({pat}), M = {m}")
            else:
                ax.set_xlabel("backoff window W_BO (slots, log scale)")
            if col == 0:
                ax.set_ylabel(lab)
    h = [Line2D([], [], color=SC["E2"]["color"], lw=2, marker="^", mfc="white", ms=7, label="fixed W_BO"),
         Line2D([], [], color=SC["E4_sqrt"]["color"], ls="none", marker="s", ms=9, label=SC["E4_sqrt"]["label"]),
         Line2D([], [], color=SC["E4_rtthalf"]["color"], ls="none", marker="v", ms=9,
                label=SC["E4_rtthalf"]["label"])]
    fig.legend(handles=h, loc="upper center", ncol=3, frameon=False, fontsize=9.5)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    save(fig, fname)


def plot_waves(hist, samples, fname, pat="iii", m=1000):
    """Successful preambles in every slot, ns-3, mean per burst. Slots without success are 0."""
    fig, axes = plt.subplots(2, 1, figsize=(13, 7.2), sharex=True)
    last = max(max(hist[(k, pat, "slot")]) for k in ("base", "E1")) + 48   # 1 ms after the last success
    for ax, k in zip(axes, ("base", "E1")):
        h = hist[(k, pat, "slot")]
        x = np.arange(1, last + 1)
        ax.plot(x * DELTA_MS, [h.get(int(i), 0.0) / samples for i in x], color=SC[k]["color"], lw=1.2)
        style_ax(ax)
        ax.set(title=f"{SC[k]['label']} — pattern ({pat}), M = {m}", xlim=(0, last * DELTA_MS), ylim=(0, None),
               ylabel="successful UEs per slot")
    axes[1].set_xlabel("time since the paging burst (ms)")
    fig.tight_layout()
    save(fig, fname)


def fmt(r, key, d=4):
    if r is None:
        return "–"
    return f"{float(r[key + '_mean']):.{d}f} ± {float(r[key + '_ci95']):.{d}f}"


def tables(summ, out: Path):
    lines = []
    if PLACEHOLDER:
        lines += [f"> **{PLACEHOLDER}**", ""]
    lines += ["## Table 1. Main comparison (ns-3 mean ± 95% CI over 30 runs; analysis in brackets)", ""]
    lines += ["| Pattern | M | Scenario | W_BO | P_S | collision prob. | tx / UE | D_c (ms) |",
              "| --- | ---: | --- | ---: | --- | --- | --- | --- |"]
    for pat in PATS:
        for m in (1000, 2000):
            for sc in ("base", "E1", "E2", "E4_rtthalf", "E4_sqrt"):
                r = summ.get((sc, pat, m))
                a = anal_sc(sc, pat, m)
                w = r.get("wbo_eff", W_BO) if r else effective_wbo(SC_PARAMS[sc][2], W_BO, SC_PARAMS[sc][0], m)
                coll = (f"{float(r['collision_prob_mean']):.4f}" if r and "collision_prob_mean" in r
                        else (f"{float(r['collision_mean']):.4f}" if r else "–"))
                txu = f"{float(r['tx_per_ue_mean']):.3f}" if r and "tx_per_ue_mean" in r else "–"
                lines.append(f"| ({pat}) | {m} | {sc} | {w} | {fmt(r, 'ps')} [{a['ps']:.4f}] | "
                             f"{coll} [{a['collision']:.4f}] | {txu} [{a['tx_per_ue']:.3f}] | "
                             f"{fmt(r, 'dc_ms', 2)} [{a['dc_ms']:.2f}] |")
    lines += ["", "## Table 2. Policy robustness to a wrong load estimate (sqrt policy, M_est = s·M)", "",
              "| Pattern | M | s | W_BO | P_S | D_c (ms) |", "| --- | ---: | ---: | ---: | --- | --- |"]
    for pat in PATS:
        for m in (1000, 2000):
            for sc, s in (("E4_sqrt_m0.5", 0.5), ("E4_sqrt", 1.0), ("E4_sqrt_m2", 2.0)):
                r = summ.get((sc, pat, m))
                w = effective_wbo("sqrt", W_BO, LEO600_RTT_MS, m, m_scale=s)
                lines.append(f"| ({pat}) | {m} | {s:g} | {w} | {fmt(r, 'ps')} | {fmt(r, 'dc_ms', 2)} |")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", out)


def main() -> None:
    global PLACEHOLDER, FIG
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw", default=str(FP / "results" / "raw"))
    ap.add_argument("--out", default=str(FIG))
    ap.add_argument("--placeholder", default="", help="stamp this text on every figure")
    a = ap.parse_args()
    PLACEHOLDER, FIG = a.placeholder, Path(a.out)
    summ, hist = load(Path(a.raw))
    plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10.5})
    runs = load_runs(Path(a.raw) / "ntn_runs.csv", Path(a.raw) / "grid" / "ntn_runs.csv")
    plot_vs_m(runs, "ps", ("base", "E1", "E2", "E4_sqrt"), "fig1_ps_vs_m.png", "$P_S$", (0, 1.03))
    plot_vs_m(runs, "dc_ms", ("base", "E1", "E2", "E4_rtthalf", "E4_sqrt"), "fig2_dc_vs_m.png",
              "mean completion delay D_c (ms)", (0, 110))
    plot_dc_cdf(Path(a.raw), "fig3_dc_cdf_M1000.png")
    plot_diff_sweep(runs, "fig4_diff_sweep_M2000.png")
    plot_wbo_sweep(runs, "fig5_wbo_sweep_M2000.png")
    samples = sum(int(r["samples"]) for r in runs[("E1", "iii", 1000)])
    plot_waves(hist, samples, "fig6_retry_waves.png")
    tables(summ, FIG.parent / "tables.md")


if __name__ == "__main__":
    main()
