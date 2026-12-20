#!/usr/bin/env python3
"""Lin & Cheng (2023) analysis, eqs. (1)-(16), extended with an NTN feedback delay.

Baseline: A4-baseline/scripts/lin_cheng_analysis.py (imported, not changed).

Extension (final project):
* The outcome of a transmission in slot i reaches the UE rtt slots later.
  rtt = ceil((RTT_c + d) / Delta) with d ~ U[0, D_diff], so rtt has a known pmf.
* A collided UE is ready at i + rtt + 1 + c, c ~ U[0, W_BO - 1].
* d_u is fixed per UE (as in the ns-3 simulation), so its offset adds up over
  the attempts. analyse_ntn() therefore splits the UE mass into delay classes,
  one per value of rtt (at most ceil(D_diff / Delta) + 1 = 151 classes). Each
  class has a deterministic delay; all classes share the per-slot success
  probability e^(-M_i / R) of eq. (5), with M_i summed over the classes.
  Implementation: class c is stored at the skewed index k - c, so the retry
  block of every class lands on the same index range, and the uniform backoff
  is a difference array (two updates per collided slot).
* analyse_ntn_iid() is the simpler variant that draws a new delay for every
  retry (convolved retry pmf). It is kept to show the error of that shortcut.
* D_c (completion delay) = success slot + rtt of the UE.

With RTT_c = D_diff = 0 the retry pmf is U[1, W_BO] and analyse_ntn() equals
lin_cheng_analysis.analyse() exactly (checked in __main__).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

A4_SCRIPTS = Path(__file__).resolve().parents[2] / "A4-baseline" / "scripts"
sys.path.insert(0, str(A4_SCRIPTS))
from lin_cheng_analysis import DELTA_MS, PATTERNS, Pattern, analyse, ra_window  # noqa: E402

SLOTS_PER_MS = 48.0  # 1 / DELTA_MS

# 3GPP TR 38.821 Table 5.3.2.1-1, LEO 600 km, transparent payload
LEO600_RTT_MS = 25.77
LEO600_DIFF_MS = 3.12


def ms_to_slots_ceil(ms: float) -> int:
    """Same rounding as MsToSlotsCeil() in beam-ra-ntn-sim.cc."""
    return 0 if ms <= 0 else math.ceil(ms * SLOTS_PER_MS - 1e-9)


def effective_wbo(policy: str, wbo: int, rtt_ms: float, m: float,
                  w_min: int = 1, kappa: float = 0.4, m_scale: float = 1.0) -> int:
    """Same rule as EffectiveWbo() in beam-ra-ntn-sim.cc."""
    rtt_slots = ms_to_slots_ceil(rtt_ms)
    if policy == "fixed":
        return wbo
    if policy == "rtt-half":
        w = rtt_slots // 2
    elif policy == "sqrt":
        w = round_half_away(kappa * math.sqrt(m_scale * m * rtt_slots))
    else:
        raise ValueError(policy)
    return max(w_min, w)


def round_half_away(x: float) -> int:
    """std::round semantics (Python round() is banker's rounding)."""
    return int(math.floor(x + 0.5)) if x >= 0 else -int(math.floor(-x + 0.5))


def rtt_pmf(rtt_ms: float, diff_ms: float) -> tuple[int, np.ndarray]:
    """pmf of rtt = ceil(48 (RTT_c + d)), d ~ U[0, D_diff]. Returns (offset, pmf)."""
    lo = ms_to_slots_ceil(rtt_ms)
    if diff_ms <= 0:
        return lo, np.ones(1)
    a, b = rtt_ms * SLOTS_PER_MS, (rtt_ms + diff_ms) * SLOTS_PER_MS
    hi = ms_to_slots_ceil(rtt_ms + diff_ms)
    pmf = np.zeros(hi - lo + 1)
    for s in range(lo, hi + 1):
        # P(s-1 < 48 (RTT_c + d) <= s)
        pmf[s - lo] = max(0.0, min(s, b) - max(s - 1, a)) / (b - a)
    return lo, pmf / pmf.sum()


def retry_pmf(rtt_ms: float, diff_ms: float, w_bo: int) -> tuple[int, np.ndarray]:
    """pmf of (ready slot - collided slot) = rtt + 1 + c. Returns (offset, pmf)."""
    lo, p_rtt = rtt_pmf(rtt_ms, diff_ms)
    pmf = np.convolve(p_rtt, np.full(w_bo, 1.0 / w_bo))
    return lo + 1, pmf


def i_max_ntn(p: Pattern, npt_max: int, w_bo: int, rtt_max_slots: int) -> int:
    """Eq. (1) with every retry delayed by at most rtt_max_slots (same as IMax() in the sim)."""
    t2 = p.T2 if p.C > 1 else p.T1
    return p.J + (npt_max - 1) * (w_bo + rtt_max_slots + max(p.T1 - p.J, t2 - p.J) + p.J)


def analyse_ntn(p: Pattern, m: float, npt_max: int, w_bo: int,
                rtt_ms: float = 0.0, diff_ms: float = 0.0) -> dict:
    """Delay-class (per-UE fixed d_u) analysis. Equals analyse_ntn_iid when D_diff = 0."""
    rtt_lo, p_rtt = rtt_pmf(rtt_ms, diff_ms)
    k = len(p_rtt)                       # number of delay classes
    cs = np.arange(k)
    horizon = i_max_ntn(p, npt_max, w_bo, rtt_lo + k - 1)
    size = horizon + 2 * (p.T + p.J) + 2
    eps = 1e-13 * m

    diff: dict[int, np.ndarray] = {}     # skewed difference array of ready mass
    ring = np.zeros((k, npt_max + 1, k)) # ready mass at skewed index q, kept for k slots
    cur = np.zeros((npt_max + 1, k))
    contend: dict[int, np.ndarray] = {}  # RA slot -> M_i[n, class]
    succ_slot_n = np.zeros((size, npt_max + 1))
    tx_slot_n = np.zeros((size, npt_max + 1))
    completion = np.zeros(size + rtt_lo + k + 1)

    first, last = ra_window(p, 1)
    for s_ in range(first, last + 1):
        contend.setdefault(s_, np.zeros((npt_max + 1, k)))[1] += m / (last - first + 1) * p_rtt

    def add(q: int, v: np.ndarray) -> None:
        if q in diff:
            diff[q] += v
        else:
            diff[q] = v.copy()

    total_tx = 0.0
    last_used = 0
    for i in range(1, size):
        d = diff.pop(i, None)
        if d is not None:
            cur += d
            cur[np.abs(cur) < eps] = 0.0
        ring[i % k] = cur
        # class c is ready at real slot i <=> skewed index i - c
        valid = cs[cs <= i]
        rows = ring[(i - valid) % k, :, valid]           # (len(valid), npt_max + 1)
        if rows.any():
            a, b = ra_window(p, i)
            share = np.zeros((npt_max + 1, k))
            share[:, valid] = rows.T / (b - a + 1)
            for s_ in range(a, b + 1):
                if s_ in contend:
                    contend[s_] += share
                else:
                    contend[s_] = share.copy()
        ci = contend.pop(i, None)
        if ci is None:
            continue
        mi = float(ci.sum())                             # eq. (2)
        if mi <= eps:
            continue
        last_used = i
        total_tx += mi
        tx_slot_n[i] = ci.sum(axis=1)
        ps = math.exp(-mi / p.R)
        succ = ci * ps                                   # eq. (5), per attempt and class
        succ_slot_n[i] = succ.sum(axis=1)
        completion[i + rtt_lo + cs] += succ.sum(axis=0)  # D_c = slot + rtt of the class
        col = ci * (1.0 - ps)                            # eq. (6)
        col[npt_max] = 0.0
        if col.any():
            v = np.zeros((npt_max + 1, k))
            v[2:] = col[1:npt_max] / w_bo                # attempt n -> n + 1
            q0 = i + 1 + rtt_lo                          # skewed start, same for every class
            add(q0, v)
            add(q0 + w_bo, -v)

    assert last_used <= horizon, f"activity at slot {last_used} beyond I_max={horizon}"

    by_slot = succ_slot_n.sum(axis=1)
    succ_total = float(by_slot.sum())
    by_attempt = succ_slot_n.sum(axis=0).tolist()
    slots = np.arange(size)
    da = float((by_slot * slots).sum()) * DELTA_MS / succ_total if succ_total > 0 else float("nan")
    cslots = np.arange(len(completion))
    dc = float((completion * cslots).sum()) * DELTA_MS / succ_total if succ_total > 0 else float("nan")
    n_mean = sum(n * by_attempt[n] for n in range(1, npt_max + 1)) / succ_total
    nzc = np.nonzero(completion)[0]
    return {
        "ps": succ_total / m,
        "ps_per_tx": succ_total / total_tx,
        "collision": 1.0 - succ_total / total_tx,
        "tx_per_ue": total_tx / m,
        "da_ms": da,
        "dc_ms": dc,
        "attempts_mean": n_mean,
        "i_max": horizon,
        "success_by_slot": by_slot.tolist(),
        "completion_by_slot": {int(c): float(completion[c]) for c in nzc},
        "tx_by_slot_attempt": tx_slot_n,
        "success_by_attempt": by_attempt,
        "success_total": succ_total,
    }


def analyse_ntn_iid(p: Pattern, m: float, npt_max: int, w_bo: int,
                rtt_ms: float = 0.0, diff_ms: float = 0.0) -> dict:
    rtt_lo, p_rtt = rtt_pmf(rtt_ms, diff_ms)
    r_off, r_pmf = retry_pmf(rtt_ms, diff_ms, w_bo)
    rtt_max = rtt_lo + len(p_rtt) - 1
    horizon = i_max_ntn(p, npt_max, w_bo, rtt_max)
    size = horizon + r_off + len(r_pmf) + 2 * (p.T + p.J) + 2

    ready = np.zeros((size, npt_max + 1))    # mass that becomes ready at slot k
    contend = np.zeros((size, npt_max + 1))  # M_i[n]
    success = np.zeros((size, npt_max + 1))  # M_{i,S}[n]

    first, last = ra_window(p, 1)
    contend[first:last + 1, 1] += m / (last - first + 1)

    total_tx = 0.0
    for i in range(1, size):
        # Ready mass at slot i picks a slot in ra_window(i), which starts at >= i.
        row = ready[i]
        if row.any():
            a, b = ra_window(p, i)
            contend[a:b + 1] += row / (b - a + 1)
        mi = contend[i].sum()  # eq. (2)
        if mi == 0.0:
            continue
        total_tx += mi
        ps = math.exp(-mi / p.R)
        success[i] = contend[i] * ps                    # eq. (5)
        collided = contend[i] * (1.0 - ps)              # eq. (6)
        collided[npt_max] = 0.0                         # last attempt: failure
        if collided.any():
            # eqs. (7), (10)-(12) with the delayed retry pmf; attempt n -> n + 1
            s0 = i + r_off
            ready[s0:s0 + len(r_pmf), 2:] += np.outer(r_pmf, collided[1:npt_max])

    nz = np.nonzero(contend.sum(axis=1))[0]
    last_used = int(nz.max()) if len(nz) else 0
    assert last_used <= horizon, f"activity at slot {last_used} beyond I_max={horizon}"

    by_slot = success.sum(axis=1)
    succ_total = float(by_slot.sum())
    by_attempt = success.sum(axis=0).tolist()
    slots = np.arange(size)
    da = float((by_slot * slots).sum()) * DELTA_MS / succ_total if succ_total > 0 else float("nan")
    # completion slot = success slot + rtt (rtt independent of the success slot)
    by_completion = np.convolve(by_slot, p_rtt)
    comp_slots = np.arange(len(by_completion)) + rtt_lo
    dc = float((by_completion * comp_slots).sum()) * DELTA_MS / succ_total if succ_total > 0 else float("nan")
    n_mean = sum(n * by_attempt[n] for n in range(1, npt_max + 1)) / succ_total
    return {
        "ps": succ_total / m,
        "ps_per_tx": succ_total / total_tx,
        "collision": 1.0 - succ_total / total_tx,
        "tx_per_ue": total_tx / m,
        "da_ms": da,
        "dc_ms": dc,
        "attempts_mean": n_mean,
        "i_max": horizon,
        "success_by_slot": by_slot.tolist(),
        "completion_by_slot": dict(zip(comp_slots.tolist(), by_completion.tolist())),
        "success_by_attempt": by_attempt,
        "success_total": succ_total,
    }


def cdf_completion(result: dict, u_ms: list[float]) -> list[float]:
    """CDF of D_c evaluated at u_ms."""
    comp, tot = result["completion_by_slot"], result["success_total"]
    keys = sorted(comp)
    out = []
    for t in u_ms:
        u = math.floor(t / DELTA_MS + 1e-9)
        out.append(sum(comp[k] for k in keys if k <= u) / tot)
    return out


def cdf_attempts(result: dict, npt_max: int) -> list[float]:
    by_n, tot = result["success_by_attempt"], result["success_total"]
    acc, out = 0.0, []
    for n in range(1, npt_max + 1):
        acc += by_n[n]
        out.append(acc / tot)
    return out


def _regression() -> None:
    """analyse_ntn with no delay must equal the A4 analysis."""
    worst = 0.0
    for name in ("ii", "iii", "iv"):
        for m in (100, 1000, 2000):
            a = analyse(PATTERNS[name], m, 5, 120)
            b = analyse_ntn(PATTERNS[name], m, 5, 120)
            worst = max(worst, abs(a["ps"] - b["ps"]), abs(a["da_ms"] - b["da_ms"]))
            assert abs(b["dc_ms"] - b["da_ms"]) < 1e-12
            c = analyse_ntn(PATTERNS[name], m, 5, 120, LEO600_RTT_MS, 0.0)
            d = analyse_ntn_iid(PATTERNS[name], m, 5, 120, LEO600_RTT_MS, 0.0)
            worst = max(worst, abs(c["ps"] - d["ps"]), abs(c["dc_ms"] - d["dc_ms"]))
    assert worst < 1e-7, worst  # running difference array: ~1e-9 rounding
    print(f"regression vs A4 analysis and class/iid agreement at D_diff=0: "
          f"max |diff| = {worst:.2e}  PASS")


if __name__ == "__main__":
    _regression()
    assert effective_wbo("rtt-half", 120, LEO600_RTT_MS, 2000) == 618
    assert effective_wbo("sqrt", 120, LEO600_RTT_MS, 2000) == 629
    assert effective_wbo("sqrt", 120, LEO600_RTT_MS, 2000, m_scale=0.5) == 445
    for name in ("ii", "iii", "iv"):
        pat = PATTERNS[name]
        for m in (1000, 2000):
            w = effective_wbo("sqrt", 120, LEO600_RTT_MS, m)
            base = analyse_ntn(pat, m, 5, 120)
            e1 = analyse_ntn(pat, m, 5, 120, LEO600_RTT_MS, 0.0)
            e2 = analyse_ntn(pat, m, 5, 120, LEO600_RTT_MS, LEO600_DIFF_MS)
            pol = analyse_ntn(pat, m, 5, w, LEO600_RTT_MS, LEO600_DIFF_MS)
            print(f"({name:>3}) M={m:4d}  Ps base/E1/E2/sqrt(W={w}) = {base['ps']:.4f} {e1['ps']:.4f} "
                  f"{e2['ps']:.4f} {pol['ps']:.4f}   Dc ms = {base['dc_ms']:.2f} {e1['dc_ms']:.2f} "
                  f"{e2['dc_ms']:.2f} {pol['dc_ms']:.2f}")
