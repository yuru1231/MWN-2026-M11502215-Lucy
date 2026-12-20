"""Drawings for the slides -> results/figures/slides/*.png

Report figures 1, 2, 4, 5 and 7 go on the slides unchanged (plot_ntn.py, beam_load.py).

    python final-project/scripts/plot_slides.py

This script makes two explanatory drawings (topology, worked example) and slide-size versions of
three result figures: Fig. 7 pattern (iii), Fig. 3, and the A4 reproduction. The result figures
show ns-3 output only (all runs, no analysis curves); the A4 figure adds the published points.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse, FancyBboxPatch, Rectangle
from matplotlib.lines import Line2D

FP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FP / "scripts"))
from plot_ntn import SC, draw_runs, load_runs, run_cdfs  # noqa: E402

OUT = FP / "results" / "figures" / "slides"
INK, MUTED, GRID = "#14213D", "#55607A", "#DDE2EA"
BASE, MINE = "#6B7280", "#1F5FAD"
RTT, DIFF, DELTA = 25.609, 0.328, 0.125 / 6
plt.rcParams.update({"font.family": "Arial", "font.size": 18, "text.color": INK, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": "#9AA3B5",
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": GRID, "axes.axisbelow": True, "mathtext.fontset": "custom",
                     "mathtext.rm": "Arial", "mathtext.it": "Arial:italic"})


def new(w, h, *a, **k):
    return plt.subplots(*a, figsize=(w / 72, h / 72), **k)


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, dpi=220, facecolor="white")
    plt.close(fig)
    print("wrote", OUT / name)


def topology():
    fig, ax = new(378, 290)
    ax.set(xlim=(0, 378), ylim=(0, 290))
    ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    # satellite
    ax.add_patch(Rectangle((172, 238), 24, 24, color=INK))
    for x in (136, 202):
        ax.add_patch(Rectangle((x, 243), 30, 14, color=MINE))
    ax.text(184, 276, "LEO satellite, 600 km", ha="center", va="center", fontsize=18)
    # beam
    ax.fill([184, 22, 178], [236, 58, 58], color="#DCE7F5", lw=0)
    ax.add_patch(Ellipse((100, 58), 156, 40, color="#BFD3EC"))
    rng = np.random.default_rng(1)
    for _ in range(26):
        r, t = np.sqrt(rng.random()) * 0.82, rng.random() * 2 * np.pi
        ax.plot(100 + 78 * r * np.cos(t), 58 + 20 * r * np.sin(t), "o", ms=5, color=MINE)
    ax.text(100, 14, "M UEs, all start at once", ha="center", va="center", fontsize=18)
    # gateway
    ax.add_patch(FancyBboxPatch((282, 44), 66, 34, boxstyle="round,pad=2,rounding_size=4", color=INK))
    ax.text(315, 61, "gNB", ha="center", va="center", fontsize=18, color="white", fontweight="bold")
    kw = dict(arrowstyle="<|-|>", lw=2.2, color=INK, mutation_scale=16)
    ax.annotate("", (176, 234), (112, 84), arrowprops=kw)
    ax.annotate("", (196, 234), (308, 86), arrowprops=kw)
    ax.text(268, 176, "RTT\n25.6 ms", ha="left", va="center", fontsize=20, fontweight="bold", color=INK)
    save(fig, "s3_topology.png")


def worked():
    """One collided UE: waits one RTT, then a random backoff. Bars to scale."""
    fig, ax = new(498, 190)
    ax.set(xlim=(-8.6, 43), ylim=(-0.72, 2.25))
    ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    for y, name, w, c, tc in ((1.2, "Baseline", 120, BASE, "2.5 ms"), (0.0, "Mine", 627, MINE, "13.1 ms")):
        ax.text(-8.4, y + 0.28, name, fontsize=18, fontweight="bold", va="center")
        ax.add_patch(Rectangle((0, y), RTT, 0.56, color="#E5EBF5"))
        ax.text(RTT / 2, y + 0.28, "wait one RTT, 25.6 ms", ha="center", va="center", fontsize=18)
        ax.add_patch(Rectangle((RTT + 0.15, y), w * DELTA, 0.56, color=c))
        ax.text(RTT + 0.6 + w * DELTA if w < 200 else RTT + 0.15 + w * DELTA / 2, y + 0.28, tc,
                ha="left" if w < 200 else "center", va="center", fontsize=18, fontweight="bold",
                color=INK if w < 200 else "white")
        ax.plot([0, 0], [y - 0.1, y + 0.66], color="#B42318", lw=3)
    ax.text(0, 2.06, "collision", fontsize=18, color=INK, va="center", ha="center")
    ax.text(RTT + 0.15, 2.06, r"random retry in W$_{\mathrm{BO}}$", fontsize=18, va="center", ha="left")
    ax.text(17.2, -0.46, r"W$_{\mathrm{BO}}$ = 0.4·√(2000 · 1230) = 627 slots", fontsize=20, va="center", ha="center")
    save(fig, "s5_worked_example.png")


def fig7_iii():
    """Pattern (iii) of report Fig. 7: the same runs, two large panels and one legend."""
    styles = (("B_fixed", "#1f1f1c", "D", "-", r"fixed W$_{\mathrm{BO}}$ = 120"),
              ("B_rtthalf", "#f2a600", "v", "--", r"W$_{\mathrm{BO}}$ = RTT/(2Δ)"),
              ("B_sqrt", "#00b894", "s", "-", r"W$_{\mathrm{BO}}$ = 0.4·√(M·RTT/Δ)"))
    raw = FP / "results" / "raw"
    runs = load_runs(raw / "beam" / "ntn_runs.csv", raw / "grid" / "ntn_runs.csv")
    for key, ylabel, top, name in (("dc_ms", r"mean completion delay D$_c$ (ms)", 110, "fig7_iii_dc.png"),
                                   ("ps", r"success probability P$_S$", 1.03, "fig7_iii_ps.png")):
        fig, ax = plt.subplots(figsize=(8.36, 6.0))
        for s, color, mk, ls, _ in styles:
            ms = sorted(m for (n, p, m) in runs if n == s and p == "iii")
            draw_runs(ax, ms, [runs[(s, "iii", m)] for m in ms], key, dict(color=color, marker=mk, ls=ls))
        ax.set(xlabel="M (number of UEs)", ylabel=ylabel, xlim=(0, 4100), ylim=(0, top))
        fig.tight_layout()
        save(fig, name)
    fig = plt.figure(figsize=(12, 0.7))
    fig.legend(handles=[Line2D([], [], color=c, marker=mk, ls=ls, lw=2.2, ms=9, mfc="white", label=lab)
                        for _, c, mk, ls, lab in styles], loc="center", ncol=3, frameon=False, fontsize=18)
    save(fig, "fig7_legend.png")


def fig3_wide():
    """Report Fig. 3 (mean of the 30 per-run CDFs) with the patterns side by side."""
    keys = ("base", "E1", "E2", "E4_sqrt")
    cdfs = run_cdfs(FP / "results" / "raw", keys)
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), sharey=True)
    for ax, pat in zip(axes, ("ii", "iii", "iv")):
        for k in keys:
            y = cdfs[(k, pat)].mean(axis=0)
            x = np.arange(len(y)) * DELTA
            ax.step(x, y, where="post", color=SC[k]["color"], lw=2, label=SC[k]["label"])
        ax.set(xlim=(0, x[-1]), ylim=(0, 1.03))
        ax.set_title(f"pattern ({pat}), M = 1000", fontsize=14)
        ax.set_xlabel(r"completion delay D$_c$ (ms)", fontsize=14)
        ax.tick_params(labelsize=12)
    axes[0].set_ylabel(r"CDF of D$_c$ (mean of 30 runs)", fontsize=14)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=4, frameon=False, fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, 0.91))
    save(fig, "fig3_wide.png")


def a4_ns3():
    """A4 reproduction of Lin & Cheng Fig. 4(a), (b): all ns-3 runs and the published points."""
    a4 = FP.parent / "A4-baseline" / "results" / "baseline"
    runs = load_runs()          # the A4 runs only
    with (a4 / "paper_fig4_readings.csv").open(newline="", encoding="utf-8") as fh:
        paper = list(csv.DictReader(fh))
    styles = {"ii": dict(color="#2a78d6", marker="o", ls="-"), "iii": dict(color="#1baf7a", marker="^", ls="--"),
              "iv": dict(color="#eb6834", marker="s", ls=":")}

    def draw(ax, panel, key):
        for pat, st in styles.items():
            ms = sorted(m for (_, p, m) in runs if p == pat)
            draw_runs(ax, ms, [runs[("base", pat, m)] for m in ms], key, st)
        pts = [(float(r["x"]), float(r["y"])) for r in paper if r["panel"] == panel]
        ax.plot(*zip(*pts), ls="none", marker="x", ms=9, mew=2.4, color="#1f1f1c", zorder=5)

    fig, axes = plt.subplots(1, 2, figsize=(16, 6.4))
    for ax, panel, key, title, ylabel, top, rect, xlim, ylim in (
            (axes[0], "a", "ps", "(a) Access success probability", r"P$_S$", 1.03,
             [0.08, 0.12, 0.50, 0.50], (800, 2010), (0.25, 1.03)),
            (axes[1], "b", "dc_ms", "(b) Average access delay", r"D$_a$ (ms)", 5.6,
             [0.08, 0.42, 0.50, 0.50], (1000, 2010), (2.2, 5.45))):
        draw(ax, panel, key)
        ax.set(xscale="log", ylim=(0, top), xlabel="M (number of UEs)", ylabel=ylabel, title=title)
        ins = ax.inset_axes(rect)
        draw(ins, panel, key)
        ins.set(xlim=xlim, ylim=ylim)
        ins.tick_params(labelsize=12)
        ins.set_title(f"zoom, linear M {xlim[0]}–2000", fontsize=12, color=MUTED, pad=3)
        for s in ins.spines.values():
            s.set_visible(True)
        ax.indicate_inset_zoom(ins, edgecolor="#9AA3B5", alpha=0.8)
    h = [Line2D([], [], lw=2.2, ms=9, mfc="white", label=f"pattern ({p}), ns-3", **st) for p, st in styles.items()]
    h.append(Line2D([], [], ls="none", marker="x", ms=9, mew=2.4, color="#1f1f1c", label="published Fig. 4 (read)"))
    fig.legend(handles=h, loc="upper center", ncol=4, frameon=False, fontsize=16)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    save(fig, "a4_fig4_ab.png")


if __name__ == "__main__":
    for f in (topology, worked, fig7_iii, fig3_wide, a4_ns3):
        f()
