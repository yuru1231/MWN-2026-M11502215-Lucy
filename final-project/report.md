# Final Project Report — Random Access over a LEO Satellite: Feedback Delay and a Delay-Aware Backoff

**Student:** M11502215 / Lucy
**Baseline:** A4 reproduction of Lin & Cheng, IEEE IoT-J 2023, Fig. 4 ([A4 study note](../A4-baseline/study-note.md))
**Modification:** (basic) transparent LEO-600 km feedback delay; (advanced) a load- and delay-aware backoff window

> **Status (2026-12-19).** Complete. The ns-3 matrix (9,540 runs, 30 runs × 3,334 samples per point; ns-3.44, Ubuntu 22.04, g++ 11.4) passed all checks:
> - the self-test (14 checks);
> - the E0 regression, where all 180 comparable runs equal the A4 runs count for count;
> - sim vs. extended analysis on all 318 points: max |ΔP_S| = 0.0011, max relative ΔD_c = 0.21%.
>
> Added on 2026-12-19: 1,350 runs under held-out conditions (§7, Finding 5) and the low-load limit of the policy (§7, Finding 6), and 2,160 runs with RTT_c and D_diff taken from a simple satellite geometry (§6.3, §7, Finding 7). Added on 2026-12-20: 4,590 runs, a full load sweep of the main case (§7, Finding 9), and 2,430 fill-in runs for Figs. 4 and 7. Total: 20,070 runs.
>
> Numbers in §7 are ns-3 means. The 95% CIs are at most ±0.00013 in P_S and ±0.012 ms in D_c (±0.12 ms for the GEO points), so they are not repeated in the text. See [results/tables.md](results/tables.md).

---

**Main result.** In a 50 km LEO-600 beam at 10° elevation (RO pattern (iii), M = 2000 UEs), setting W_BO to 0.4·√(M·RTT/Δ) instead of the fixed 120 slots lowers the mean completion delay D_c from **99.9 to 78.9 ms (−21.0%)**, because fewer retries each pay one RTT (4.01 → 2.62 transmissions per UE). P_S rises from 0.756 to 1.000. The gain disappears at low load and in very large cells (§7, Findings 8 and 9). A simpler window of RTT/2 does equally well at this point (79.1 ms); knowing the load matters at low load and above M = 2000 (Finding 9).

## 1. Problem and Motivation

Massive IoT over satellites is one of the main 5G-Advanced/6G NTN use cases. When a group of devices is paged or triggered together (a *one-shot* arrival), all of them start random access (RA) at once. They collide on the few RA occasions (ROs) of their beam, and each collided UE must wait, back off and try again.

My A4 baseline (Lin & Cheng) models exactly this for a terrestrial beam. It shows that the *arrangement* of ROs in time (the beam mapping pattern) decides whether 2,000 UEs get through: pattern (ii) gives P_S = 0.80 and pattern (iii) only 0.31.

A terrestrial model assumes the UE learns the outcome of its preamble almost immediately. Through a transparent LEO satellite at 600 km this is not true:

- The UE → satellite → gateway/gNB round trip is up to **25.77 ms** (3GPP TR 38.821, Table 5.3.2.1-1). That is **1,237 RO time-slots** (Δ = 0.0208 ms) and ten times the baseline backoff window (W_BO = 120 slots = 2.5 ms).
- UEs in the same cell see different delays. In a 50 km beam at 10° elevation the round-trip difference is about **0.33 ms (16 slots)** (§6.3). In the maximum 1,000 km cell of TR 38.821 it is 6.24 ms (3.12 ms one way).

**Questions.**

1. How does the satellite feedback delay change the RA success probability P_S, the collisions and the access delay of the three RO patterns?
2. The baseline backoff window was designed for a terrestrial network. Is it still the right one, and if not, what rule should replace it?

**Why it matters.** The 3GPP NTN work (Rel-17) extended RA *timers* (`ra-ResponseWindow`, `ra-ContentionResolutionTimer`, K_offset) so that RA does not fail because of the delay. It did not re-tune the *contention* parameters. If the delay also changes how retries collide, the backoff indicator broadcast by the gNB should depend on the delay.

## 2. Related Work

This section compares three papers with this project in two steps: the method each one uses, and the performance metrics it reports. The 3GPP documents supply the delay values, the protocol rules and the metric definitions.

### 2.1 Comparison of methods

| | Wei, Bianchi, Cheng, 2015 [6] | Lin, Cheng, 2023 [1] (A4 baseline) | Jeon et al., 2026 [2] | **This project** |
| --- | --- | --- | --- | --- |
| Network | Terrestrial LTE (OFDMA) | Terrestrial 5G NR, one beam | LEO satellite, 600 km, 80 cells, 6 active beams | **NR RA over a transparent satellite, one beam** |
| Access type | Contention-based RA, message handshake included | Contention-based RA, preamble step only | Grant-free data transmission | **As [1]** |
| Arrivals | Uniform or Beta over a period (TR 37.868 models 1 and 2) | One-shot | Random activation, probability 0.01 per device | **One-shot** |
| Method | Analysis: drift approximation of the contending devices per slot | Analysis: iterative estimation of the contending UEs per slot and attempt | Optimization: beam-hopping pattern by bisection and ADMM, max–min objective | **Analysis of [1] extended with per-UE delay classes, plus a backoff rule** |
| Feedback delay before a retry | Fixed processing time and RAR window, same for all devices | None: result known at the end of the slot | Not modelled (no retries) | **Satellite RTT, different for each UE** |
| Backoff window W_BO | Fixed parameter | Swept (Fig. 6), no rule given | None | **Rule: 0.4·√(M·RTT/Δ)** |
| Validation | Own C simulator, 10⁵ samples | Own simulator, 10⁵ samples | Numerical simulation, 10,000 satellite positions | **ns-3, 10⁵ samples (30 runs)** |

### 2.2 Comparison of performance metrics

✓ = reported, – = not reported.

| Metric | [6] | [1] | [2] | **This project** |
| --- | :---: | :---: | :---: | :---: |
| Access success probability P_S (successful UEs / M) | ✓ | ✓ | – (success probability per transmission and cell) | **✓** |
| Collision probability | ✓ (collided / all RAOs, idle ones included) | – | – (used inside the success probability) | **✓ (collided / all transmissions)** |
| Mean access delay of successful UEs | ✓ (until the message exchange ends) | ✓ D_a (until the successful preamble) | – | **✓ D_a, and D_c = D_a + RTT_u** |
| CDF of the access delay | ✓ | ✓ | – | **✓ (of D_c)** |
| Number of preamble transmissions | ✓ CDF | ✓ CDF | – | **✓ mean per UE** |
| Worst-cell success probability (fairness) | – | – | ✓ main objective | **– (one beam)** |

Three points matter when the numbers are compared:

- **Collision probability is defined differently.** In [6] (and TR 37.868 [5]) the denominator is the number of random-access opportunities, including the idle ones. Here it is the number of transmissions. The two values must not be compared directly.
- **Delay ends at a different event.** D_a in [1] stops at the successful preamble. Over a satellite the UE learns the result one RTT later, so I report D_c. With zero RTT, D_c = D_a.
- **Success has a different unit.** P_S in [1], [6] and here is per UE, after up to N_PTmax attempts. In [2] it is per transmission, without retransmission, and it includes decoding errors.

### 2.3 What the comparison shows

- **What [1] already shows about W_BO:** for pattern (ii) at M = 1000, a larger W_BO raises both P_S and the mean delay (Fig. 6(a), (b)). Without feedback delay, more success costs more delay.
- **What is missing:** [6] and [1] use the metrics needed here but not a satellite RTT. [2] uses a LEO satellite but has no retries and no access delay. None of the three gives a rule for W_BO as a function of the RTT.
- **What the standards leave open:** TR 38.821 [3] gives the delay values used here (LEO-600: RTT up to 25.77 ms, one-way differential delay up to 3.12 ms, S-band beam diameter 50 km). TS 38.321 [4] defines the backoff indicator, but its value is left to the network.

**Gap addressed here:** how the satellite RTT changes P_S and the completion delay D_c of contention-based RA, and how W_BO should be set for it.

## 3. System Model

### 3.1 Environment and assumptions

```mermaid
flowchart LR
    subgraph Beam["One LEO beam (600 km, transparent)"]
        UE["M IoT UEs<br/>one-shot paging at slot 1<br/>UE u: RTT_u = RTT_c + d_u<br/>d_u ~ U[0, D_diff], fixed per UE"]
    end
    UE -- "preamble on RO grid<br/>(TA pre-compensated)" --> SAT((LEO<br/>satellite))
    SAT -- feeder link --> GNB["Gateway + gNB<br/>RO pattern (ii)/(iii)/(iv)<br/>R channels per RA slot"]
    GNB -- "RAR / outcome<br/>arrives RTT_u later" --> UE
    GNB -. "backoff indicator W_BO<br/>(policy, §6.2)" .-> UE
```

| Item | Baseline (A4) | This project |
| --- | --- | --- |
| Beams / UEs | one beam, M UEs, one-shot arrival at slot 1 | same |
| RO layout | patterns (ii), (iii), (iv) of Table I, R·J·C/T = 11.2 ROs per slot for all three | same |
| Collision model | error-free; success iff a UE is alone on its (slot, channel) | same |
| Retransmission | collided UE ready at j + 1 + c, c ~ U[0, W_BO−1]; N_PTmax = 5 | ready at **j + rtt_u + 1 + c** |
| Feedback delay | 0 | **rtt_u = ⌈(RTT_c + d_u)/Δ⌉**, d_u ~ U[0, D_diff]. Main case: RTT_c = 25.61 ms, D_diff = 0.33 ms (50 km beam, 10°, §6.3). E2: 25.77 ms, 3.12 ms (assumed spread) |
| Uplink timing | – | the UE pre-compensates its timing advance (Rel-17), so preambles still land on the RO grid; the first attempt is unchanged |
| W_BO | 120 slots | 120 (E1–E3), sweep and policies (E4) |

### 3.2 Inputs and outputs

- **Inputs:** M, pattern (R, J, C, T), N_PTmax, W_BO or the policy, RTT_c, D_diff.
- **Outputs (the A3 metrics):**
  - **P_S** = successful UEs / M (TR 37.868);
  - **collision probability** = collided transmissions / transmissions;
  - **transmissions per UE** and the CDF of the number of attempts F[m];
  - **D_a**: the slot of the successful preamble, × Δ (the baseline access delay, eq. 14);
  - **D_c = D_a + RTT_u** (new): the time at which the UE *learns* it succeeded. With a satellite this is what the device actually waits. In the baseline D_c = D_a.

## 4. ns-3 Setup

| Item | Value |
| --- | --- |
| Simulator | ns-3.44 (`core` module), `optimized` profile, Ubuntu VM; source [`src/beam-ra-ntn-sim.cc`](src/beam-ra-ntn-sim.cc) |
| Time | femtosecond resolution; every RA slot that carries transmissions is one `Simulator::Schedule` event at (slot − 1)·Δ, Δ = 0.125/6 ms |
| RNG | MRG32k3a, `RngSeed = 20261124`, `RngRun = 1..30`; stream 0 slot choice, 1 channel, 2 backoff counter, **3 differential delay** (stream 3 is drawn only when D_diff > 0, so the E0 configuration draws the same numbers as A4) |
| Samples | 30 runs × 3,334 one-shot samples = 10^5 per point (as in the paper and A4); statistic = mean of the 30 run values ± 1.96·s/√30 |
| M grid | 100–1000 (step 100), 1200–2000 (step 200); sweeps at M ∈ {500, 1000, 1500, 2000} |
| Self-test | `--selfTest=true`, 14 checks: RO layout, eq. (1), delay rounding (25.77 ms → 1,237 slots, 3.12 ms → 150), policy values, no retry earlier than RTT_c + 1, conservation, extended I_max |

**Experiment matrix** ([`scripts/run_ntn.py`](scripts/run_ntn.py), 9,540 runs):

| ID | RTT_c | D_diff | W_BO | Purpose |
| --- | --- | --- | --- | --- |
| E0 | 0 | 0 | 120 | regression: must equal the A4 runs count for count |
| E1 | 25.77 ms | 0 | 120 | effect of the common delay alone |
| E2 | 25.77 ms | 3.12 ms | 120 | maximum LEO-600 RTT with an assumed 3.12 ms round-trip spread |
| E3 | 25.77 ms | 0.5, 1, 2 ms; fill-in: 1.5, 2.5, 3 ms | 120 | mechanism: how the differential delay acts |
| E4 | 25.77 ms | 3.12 ms | 30 … 1920, `rtt-half`, `sqrt` (s = 0.5, 1, 2) | backoff policy (advanced part) |
| U1 | 25.77 ms | 3.12 ms | 120, `rtt-half`, `sqrt` | held-out load: M = 3000, 4000 |
| U2 | 541.46 ms | 10.3 ms | 120, `rtt-half`, `sqrt` | held-out delay: GEO RTT [3] with an assumed 10.3 ms round-trip spread, M = 500, 1000, 2000 |
| G | 8.01–25.61 ms | 0.004–3.12 ms | 120, `sqrt` | **main case**: geometry (§6.3), elevation 10°, 30°, 90° × cell 50, 475 km, M = 1000, 2000 |
| B | 25.61 ms | 0.328 ms | 120, `rtt-half`, `sqrt` | **main case, load sweep**: 50 km beam at 10°, M = 100–4000 (17 values; fill-in: 8 more) |

**Note on D_diff.** In TR 38.821 the maximum differential delays (3.12 ms for LEO-600, 10.3 ms for GEO) are one-way values for the largest footprint. I first used them as round-trip spreads on top of the maximum RTT. E2, E4, U1 and U2 therefore do not describe a 3GPP cell; they are kept as results for an *assumed* spread. The main result uses set G, where both delays come from the geometry.

B is the load sweep of the main case: 4,590 runs (`--set beam`), in [`results/raw/beam/`](results/raw/beam/).

The fill-in set has 2,430 runs (`--set grid`), in [`results/raw/grid/`](results/raw/grid/). It gives Fig. 4 a step of 0.5 ms (plus 3.12 ms) and Fig. 7 a step of 200 UEs above M = 1000. I ran it after the other sets and saved no predictions for it.

U1 and U2 are a separate matrix of 1,350 runs (`--set unseen`, same seed and runs per point). Its results are in [`results/raw/unseen/`](results/raw/unseen/). G is a third matrix of 2,160 runs (`--set geometry`), in [`results/raw/geometry/`](results/raw/geometry/).

**Extended analysis** ([`scripts/ntn_analysis.py`](scripts/ntn_analysis.py)). It reuses the A4 implementation of eqs. (1)–(16) (`ra_window`, eq. 5 collision probability e^(−M_i/R)) and changes the retry step:

- A collided UE becomes ready at i + rtt + 1 + c instead of i + 1 + c.
- Because d_u is fixed per UE, the UE mass is split into **delay classes** (one per value of rtt, at most 151). All classes share the per-slot collision probability, with M_i summed over classes. Class c is stored at a skewed index k − c, so one difference-array update per collided slot handles all classes.
- With D_diff = 0 there is one class, and the result equals the A4 analysis to 3·10⁻⁹.
- I first wrote the simpler version, which draws a new delay for every retry (`analyse_ntn_iid`). Against the Monte Carlo it was wrong by up to 0.17 in P_S (pattern (iii), small W_BO). 

**Flowchart of the modified simulation** (changes from A4 in bold):

```mermaid
flowchart TD
    A["Pattern R, J, C, T; M; N_PTmax = 5<br/>**RTT_c, D_diff, W_BO policy**"] --> P["**W_BO = policy(M, RTT_c)**<br/>fixed 120 · RTT/2 · 0.4·√(M·RTT/Δ)"]
    P --> B["All M UEs ready at slot 1<br/>**draw d_u ~ U[0, D_diff] per UE (stream 3)**"]
    B --> C{Ready slot k inside an RA frame?}
    C -- yes --> D[Pick an RA slot uniformly in k .. end of frame]
    C -- no --> E[Pick an RA slot uniformly in the next frame]
    D --> F[Pick a channel uniformly among R]
    E --> F
    F --> G{Alone on slot and channel?}
    G -- yes --> H["Success: D_a = slot·Δ<br/>**D_c = (slot + rtt_u)·Δ**"]
    G -- no --> I{n = N_PTmax?}
    I -- yes --> J[Failure]
    I -- no --> K["Backoff c ~ U[0, W_BO−1]<br/>**ready at slot + rtt_u + 1 + c**, n = n + 1"]
    K --> C
    H --> L["Per run: P_S, collision prob., tx/UE, D_a, **D_c**"]
    J --> L
    L --> M[30 runs → mean ± 95% CI → compare with extended analysis]
```

## 5. Baseline Reproduction (A4, summary)

A4 reproduced Fig. 4(a)–(d) (Scenario I) of [1] in ns-3: 1,890 runs, 3 patterns × 21 values of M × 30 runs.

- ns-3 and my analysis agree within **|ΔP_S| ≤ 0.0002**.
- Both agree with every value read from the published figure, within reading accuracy.
- Examples of P_S at M = 2000: (ii) 0.799, (iii) 0.306, (iv) 0.538.
- Mean access delay at M = 2000: 4.69 / 4.88 / 5.24 ms.

Four places where the paper text is ambiguous were resolved by matching the published curves: the eq. (13) denominator, the first-attempt rule for J = 6, the start of pattern (iv), and I_max for C = 1. Details: [A4 study note §3.4](../A4-baseline/study-note.md).

The terrestrial curves in this report are the A4 data. The E0 runs of the NTN simulator must reproduce them count for count ([`tests/check_ntn.py`](tests/check_ntn.py)).

## 6. The Modification

### 6.1 Basic: transparent LEO feedback delay (E1–E3)

The change sits in one line of the retry rule (`ProcessSlot`): the collided UE is ready at `slot + rtt_u + 1 + counter`. Everything else of the baseline is unchanged, so any difference in the results comes from the delay.

**First idea, and why I dropped it.** My first plan was to *shrink* W_BO under NTN by the differential delay, W = 120 − D_diff/Δ. The reasoning was that the differential delay already spreads the retries, so less backoff would be needed. Running the analysis before the simulation showed the opposite: the shrunk window loses P_S and saves almost no delay. A retry costs a full RTT (25.8 ms), while the whole backoff window is only 2.5 ms. This led to the policy below.

### 6.2 Advanced: delay-aware backoff window (E4)

Under NTN, each extra collision costs one RTT plus the backoff, and a larger W_BO costs only W_BO/2 on average. So the best W_BO grows with RTT. It also grows with the number of UEs that collide, which grows with M.

Sweeping W for RTT ∈ {12.9, 25.8, 41.8} ms and M ∈ {100 … 2000} with the analysis, the D_c-optimal window follows roughly W* ∝ √(M · RTT/Δ). I use

> **W_BO = max(1, round(κ · √(M̂ · ⌈RTT_c/Δ⌉))), κ = 0.4**

where M̂ is the gNB's estimate of the burst size. The gNB could form it, for example, from the number of detected and collided preambles in the first RA frame; [1] shows that the expected number of contending UEs per slot can be computed from the model. The network applies W_BO through the backoff indicator of the RAR (TS 38.321). For LEO-600 this gives W_BO = 445 slots (9.3 ms) at M = 1000 and 629 slots (13.1 ms) at M = 2000.

A load-blind alternative, **W_BO = ⌊RTT_c/(2Δ)⌋ = 618 slots**, needs no load estimate. It is evaluated alongside.

**Design range and held-out test.** κ was chosen on M = 100–2000 and RTT = 12.9–41.8 ms, so every E4 point lies inside the range used to design the rule. To test the rule outside it, I kept κ = 0.4 and ran U1 (higher load) and U2 (GEO delay). The analysis predictions for these points were written to [`prediction.csv`](results/raw/unseen/prediction.csv) before the ns-3 runs.

### 6.3 A simple NTN geometry (set G)

E1–E4 use the maximum RTT of TR 38.821 for every UE, plus an assumed spread. To tie the delay to the satellite, [`scripts/ntn_geometry.py`](scripts/ntn_geometry.py) computes RTT_c and D_diff from the elevation angle:

- **Slant range** to a satellite at h = 600 km, spherical Earth (R_E = 6371 km): d(ε) = √((R_E sin ε)² + h² + 2hR_E) − R_E sin ε.
- **Transparent payload:** RTT = 2(d_UE + d_GW)/c. The gateway sees the satellite at the same elevation as the cell centre.
- **Cell:** an Earth-fixed disc of diameter D, centred where the elevation is ε. RTT_c is the RTT of its nearest point, and D_diff = 2(d_far − d_near)/c. The simulator still draws d_u ~ U[0, D_diff].
- **No motion:** a burst lasts about 0.1 s, in which the satellite moves about 0.76 km (7.56 km/s). This is small against the slant range, so the satellite is taken as fixed during one burst.

**Check.** At ε = 10° the model gives 4d/c = 25.773 ms, which matches TR 38.821's 25.77 ms.

| Cell D | Elevation | d (km) | RTT_c (ms) | D_diff (ms) |
| ---: | ---: | ---: | ---: | ---: |
| 50 km | 10° | 1,932 | 25.61 | 0.328 |
| 50 km | 30° | 1,075 | 14.20 | 0.289 |
| 50 km | 90° | 600 | 8.01 | 0.004 |
| 475 km | 10° | 1,932 | 24.22 | 3.118 |
| 475 km | 30° | 1,075 | 13.04 | 2.721 |
| 475 km | 90° | 600 | 8.01 | 0.330 |

**Cell sizes.** 50 km is the LEO-600 S-band beam diameter of TR 38.821, Table 6.1.1.1-1 (Set 1). TR 38.821's maximum differential delay of 3.12 ms is a *one-way* value (§7.2.1.1.1.2: maximum minus minimum one-way delay) for the maximum 1,000 km footprint. The geometry reproduces it: a 1,000 km cell with its far edge at 10° gives 3.120 ms one way, or 6.24 ms round trip. E2 uses 3.12 ms as a *round-trip* spread, which corresponds to a cell of about 475 km at 10°. The 475 km cell is included for comparison with E2; it is not a 3GPP value. In both readings the spread is much larger than in a 50 km beam (0.33 ms).

## 7. Results

*Numbers in this section are ns-3 means over 30 runs. **The figures show ns-3 output only:** every simulated point and every run is drawn, the lines join the 30-run means, and nothing is smoothed or resampled. The 30 runs of a point lie almost on top of each other. The comparison with the extended analysis is in the tables. The policy regret table and Finding 8 come from the analysis and are marked as such.*

![P_S vs M](results/figures/fig1_ps_vs_m.png)

**Fig. 1 – Access success probability.**

| Pattern, M = 2000 | Baseline | E1 (RTT_c) | E2 (RTT_c + D_diff) | E2 + sqrt policy |
| --- | ---: | ---: | ---: | ---: |
| (ii) | 0.799 | 0.999 | 1.000 | 1.000 |
| (iii) | 0.306 | 0.752 | 0.967 | 1.000 |
| (iv) | 0.538 | 0.979 | 0.999 | 1.000 |

**Finding 1 – the satellite delay *raises* P_S.**

- This was the opposite of what I expected. At M = 2000, P_S for pattern (iii) goes from 0.31 to 0.75 with the common delay alone, and to 0.97 with the assumed 3.12 ms spread (E2). In the 50 km beam, where the spread is small, it is 0.76, close to the common delay alone.
- The extended analysis, which tracks the attempt number in every slot, explains why; Fig. 6 shows the resulting waves in ns-3. In the terrestrial baseline, W_BO + T ≈ 3.75 ms is longer than the time between retry waves, so the 2nd, 3rd and 4th attempts of different UEs are sent in the *same* RA slots. Second-wave UEs collide with third-wave UEs.
- With a 25.8 ms RTT every wave is finished long before the next starts, so the waves never mix. Each wave only competes with itself, and the load per RO drops.

![Retry waves](results/figures/fig6_retry_waves.png)

**Fig. 6 – Successful UEs in every slot** (pattern (iii), M = 1000, ns-3, mean per burst). Top: terrestrial, all attempts finish within about 10 ms. Bottom: with RTT_c the successes come in separate waves, one RTT apart.

**Finding 2 – the differential delay acts like an extra, free backoff.**

- Because d_u is fixed per UE, a UE's offset grows with every attempt (n·d_u). This spreads later waves over more ROs: (iii) at M = 2000 goes from 0.75 (D_diff = 0) to 0.97 (D_diff = 3.12 ms).
- The effect is not monotone. In ns-3 at M = 2000, D_diff = 0.5 ms *lowers* P_S compared with D_diff = 0 for all three patterns:
  - (iii): 0.752 → 0.703;
  - (iv): 0.979 → 0.963;
  - (ii): 0.999 → 0.997.

  P_S recovers above that: (iii) is 0.731 at 1 ms, 0.824 at 1.5 ms, 0.890 at 2 ms, 0.931 at 2.5 ms, 0.962 at 3 ms and 0.967 at 3.12 ms. My hypothesis, not yet verified, is that a small spread moves part of a wave across an RA-frame boundary into a frame that is already loaded.
- The simpler analysis that draws a new delay per retry misses part of this effect. It underestimates P_S by up to 0.065 at W_BO = 120.

![D_diff sweep](results/figures/fig4_diff_sweep_M2000.png)

**Fig. 4 – P_S vs differential delay** at M = 2000.

**Finding 3 – the price is delay, and it is paid per attempt.**

- The completion delay D_c is 26–29 ms for UEs that succeed on the first attempt (one RTT_u) and adds roughly one RTT for every retry (Fig. 3: the CDF climbs in steps one RTT apart).
- With W_BO = 120, mean D_c at M = 2000 is 73 / 99 / 83 ms for (ii) / (iii) / (iv), against an access delay of about 5 ms in the terrestrial baseline (Fig. 2).
- The ranking of the patterns does not change: (ii) best, (iii) worst. But the gaps shrink from 0.49 to 0.03 in P_S at M = 2000.

![D_c vs M](results/figures/fig2_dc_vs_m.png)

**Fig. 2 – Mean completion delay.**

![D_c CDF](results/figures/fig3_dc_cdf_M1000.png)

**Fig. 3 – CDF of the completion delay** at M = 1000 UEs per burst, successful UEs only. Each of the 30 ns-3 runs (3,334 independent bursts) gives one CDF; the curve is the mean of the 30 CDFs. It is flat between two retry waves because no UE finishes there; the waves are one RTT apart.

**Finding 4 – the delay-aware W_BO cuts the number of retries, and with them the delay.**

- Under NTN the D_c-vs-W_BO curve is U-shaped (Fig. 5). Below W ≈ 60 more retries collide, and for (iii) D_c even rises from W = 30 to W = 60: the non-monotone effect of Fig. 6 in [1]. Above the optimum the waiting itself dominates.
- At M = 2000 the baseline W_BO = 120 is below the optimum for every pattern. At low load this is no longer true (Finding 6).
- At M = 2000, the sqrt rule gives:
  - (ii): W = 629, D_c 73.4 → 67.5 ms (−8%);
  - (iii): D_c 99.1 → 81.8 ms (−17%), P_S 0.967 → 1.000;
  - (iv): D_c 82.9 → 72.4 ms (−13%).

![W_BO sweep](results/figures/fig5_wbo_sweep_M2000.png)

**Fig. 5 – P_S and D_c vs W_BO** under the E2 delay at M = 2000. The filled square and triangle mark the two policies; their windows (629 and 618 slots) are nearly equal at this load.

**Table A – Backoff policies under the E2 delay (assumed 3.12 ms spread), ns-3.** Each cell gives D_c in ms, with transmissions per UE in brackets. P_S ≥ 0.999 in every cell except fixed (iii) M = 2000 (0.967).

| Pattern | M | fixed W = 120 | RTT/2 (W = 618) | sqrt (W = 445 / 629) |
| --- | ---: | ---: | ---: | ---: |
| (ii) | 1000 | 56.5 (2.00) | 56.6 (1.85) | **55.9** (1.87) |
| (ii) | 2000 | 73.4 (2.58) | **67.5** (2.17) | **67.5** (2.16) |
| (iii) | 1000 | 80.6 (2.83) | **71.6** (2.29) | 72.3 (2.38) |
| (iii) | 2000 | 99.1 (3.51) | 81.9 (2.59) | **81.8** (2.58) |
| (iv) | 1000 | 65.1 (2.29) | 62.8 (2.03) | **62.3** (2.07) |
| (iv) | 2000 | 82.9 (2.90) | **72.4** (2.31) | **72.4** (2.31) |

Over 3 patterns × M ∈ {100, 300, 500, 1000, 1500, 2000}, comparing D_c with the best W_BO of a 22-point sweep (analysis; validated against ns-3 at the points above):

| Policy | Mean D_c above the optimum | Worst | Min P_S |
| --- | ---: | ---: | ---: |
| fixed W_BO = 120 (baseline) | 5.9% | 23.0% | 0.968 |
| RTT/2 (load-blind) | 2.0% | 5.0% | 1.000 |
| **sqrt, κ = 0.4** | **0.6%** | **1.5%** | 1.000 |

**Robustness.** With a load estimate off by a factor of 2 (M̂ = M/2 or 2M), the sqrt policy's D_c changes by at most 4% (worst case (iii), M = 2000, M̂ = M/2: 85.0 ms instead of 81.8 ms). That is still 14% better than the fixed window. A factor-2 over-estimate costs at most 1.1 ms.

**Finding 5 – the sqrt rule still works outside the range it was designed on.**

Table B compares the policies under the held-out conditions, with κ = 0.4 unchanged. D_c counts successful UEs only, so it is read together with P_S.

**Table B – Held-out conditions, ns-3.** D_c in ms; the change against fixed W_BO = 120 is in brackets.

| Condition | Pattern | M | fixed W = 120 | RTT/2 | sqrt | P_S fixed → sqrt |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| U1, LEO-600 | (ii) | 3000 | 85.1 | 73.3 (−13.8%) | **73.2 (−13.9%)** | 0.999 → 1.000 |
| U1, LEO-600 | (ii) | 4000 | 94.1 | 77.7 (−17.4%) | **77.1 (−18.1%)** | 0.990 → 1.000 |
| U1, LEO-600 | (iii) | 3000 | 107.4 | 91.4 (−14.9%) | **89.0 (−17.2%)** | 0.848 → 1.000 |
| U1, LEO-600 | (iii) | 4000 | 110.6 | 100.4 (−9.3%) | **95.4 (−13.8%)** | 0.703 → 1.000 |
| U1, LEO-600 | (iv) | 3000 | 94.7 | 78.3 (−17.2%) | **77.6 (−18.0%)** | 0.987 → 1.000 |
| U1, LEO-600 | (iv) | 4000 | 102.7 | 83.7 (−18.4%) | **81.8 (−20.3%)** | 0.944 → 1.000 |
| U2, GEO | (ii) | 500 | 846.5 | 905.3 (+6.9%) | **845.7 (−0.1%)** | 1.000 → 1.000 |
| U2, GEO | (ii) | 1000 | 1022.5 | 1077.8 (+5.4%) | **1000.3 (−2.2%)** | 1.000 → 1.000 |
| U2, GEO | (ii) | 2000 | 1212.7 | 1202.8 (−0.8%) | **1124.2 (−7.3%)** | 1.000 → 1.000 |
| U2, GEO | (iii) | 500 | 1122.6 | 1160.7 (+3.4%) | **1079.6 (−3.8%)** | 1.000 → 1.000 |
| U2, GEO | (iii) | 1000 | 1287.0 | 1233.1 (−4.2%) | **1164.1 (−9.5%)** | 1.000 → 1.000 |
| U2, GEO | (iii) | 2000 | 1472.1 | 1252.9 (−14.9%) | **1206.2 (−18.1%)** | 1.000 → 1.000 |
| U2, GEO | (iv) | 500 | 942.9 | 1006.8 (+6.8%) | **934.1 (−0.9%)** | 1.000 → 1.000 |
| U2, GEO | (iv) | 1000 | 1128.8 | 1161.1 (+2.9%) | **1079.1 (−4.4%)** | 1.000 → 1.000 |
| U2, GEO | (iv) | 2000 | 1301.9 | 1234.0 (−5.2%) | **1161.7 (−10.8%)** | 1.000 → 1.000 |

- The sqrt rule has a lower D_c than the fixed window at all 15 points (−0.1% to −20.3%), and its P_S is at least 0.9996.
- For (iii) the gain at M = 3000 (−17.2%) is close to the gain at the design point M = 2000 (−17.4%). At M = 4000 it is −13.8%, while the fixed window already loses 30% of the UEs (P_S = 0.703).
- The load-blind RTT/2 rule does not carry over to GEO. It is slower than the fixed window at 5 of the 6 points with M ≤ 1000 (up to +6.9%), because W = 12,995 slots (271 ms) is far too long for a small burst. This is the reason to keep the load in the rule.
- The rule is not optimal everywhere. For (iii) at M = 3000 and 4000, D_c is about 2% above the best window of a coarse 13-point sweep (analysis).
- The runs match the predictions: max |ΔP_S| = 0.0003 and max relative ΔD_c = 0.03%.

All values with 95% CIs: [results/unseen.md](results/unseen.md).

**Finding 6 – at low load the sqrt rule gives no gain, and a small loss.**

Under the E2 delay (ns-3), the sqrt rule is slightly *slower* than the fixed window when few UEs arrive:

| Pattern | Slower than fixed W = 120 at | Largest loss in D_c | Faster from |
| --- | --- | ---: | ---: |
| (ii) | M ≤ 700 | +1.0% (0.4 ms) | M = 900 |
| (iii) | M ≤ 200 | +0.2% (0.1 ms) | M = 300 |
| (iv) | M ≤ 400 | +0.7% (0.3 ms) | M = 600 |

Between these ranges ((ii) M = 800, (iv) M = 500) the two are equal within 0.1%. With few UEs there are few collisions to avoid, so the longer window adds waiting time and saves almost no retries. The benefit of the rule is therefore a high-load benefit.

**Finding 7 (main result) – with the delay taken from the geometry, the gain grows with the RTT.**

Set G (§6.3), ns-3, κ = 0.4 unchanged. RTT_c at 90° (8.01 ms) is below the RTT range used to choose κ, so these points are also held out.

**Table C – Pattern (iii), M = 2000, 50 km cell.**

| Elevation | RTT_c | D_c fixed W = 120 → sqrt | Change | P_S fixed → sqrt |
| ---: | ---: | ---: | ---: | ---: |
| 10° | 25.61 ms | 99.9 → 78.9 ms | −21.0% | 0.756 → 1.000 |
| 30° | 14.20 ms | 57.8 → 49.8 ms | −13.7% | 0.759 → 1.000 |
| 90° | 8.01 ms | 34.4 → 32.8 ms | −4.6% | 0.747 → 0.996 |

- **The delay gain grows with the RTT.** From 90° to 10° the RTT triples and the gain in D_c grows from −4.6% to −21.0%. This supports the reason given in §6.2: every retry costs one RTT, so avoiding retries is worth more when the RTT is long.
- **At short RTT the gain is mainly in P_S.** At 90° D_c drops only 4.6%, but P_S rises from 0.747 to 0.996.
- **E2 is conservative for a beam-sized cell.** At 10° the gain is −21.0% for the 50 km cell and −16.5% for the 475 km cell, against −17.4% in E2. The large D_diff of E2 already spreads the retries, which helps the fixed window.
- **Over all 36 comparisons** (3 patterns × 2 cells × 3 elevations × 2 values of M), the sqrt rule is faster in 33. The other 3 are pattern (ii) at M = 1000, within ±0.4%, consistent with Finding 6. At M = 2000 the gain is −4.6% to −21.1%.
- The runs match the predictions written before them ([`prediction.csv`](results/raw/geometry/prediction.csv)): max |ΔP_S| = 0.0003, max relative ΔD_c = 0.02%.

All 36 comparisons with 95% CIs: [results/geometry.md](results/geometry.md).

**Finding 8 – in a very large cell the rule gives almost no gain (analysis only).**

The maximum LEO-600 cell of TR 38.821 is 1,000 km wide. With its far edge at 10°, RTT_c = 19.53 ms and D_diff = 6.24 ms round trip. These points were computed with the extended analysis and have no ns-3 runs.

| Pattern, M = 2000 | D_c fixed W = 120 → sqrt | Change | P_S fixed → sqrt |
| --- | ---: | ---: | ---: |
| (ii) | 55.7 → 56.5 ms | +1.6% | 1.000 → 1.000 |
| (iii) | 71.7 → 68.5 ms | −4.5% | 0.999 → 1.000 |
| (iv) | 61.0 → 60.6 ms | −0.7% | 1.000 → 1.000 |

At M = 1000 the change is +3.0%, −0.2% and +2.1%. The spread between UEs is 300 slots, so it already separates the retries (Finding 2) and a larger window mostly adds waiting. The rule uses only RTT_c and M, not D_diff, so it cannot see this.

**Finding 9 – in the 50 km beam, any RTT-sized window gives most of the gain; the load term matters at the two ends.**

Set B, ns-3: 50 km beam at 10°, 3 patterns × 25 loads (17 from the sweep, 8 fill-in) = 75 comparisons per policy.

![Load sweep of the 50 km beam](results/figures/fig7_beam_load.png)

**Fig. 7 – D_c and P_S vs load in the 50 km beam at 10°.**

**Table D – Pattern (iii), 50 km beam at 10°, ns-3.** D_c in ms; the change against fixed W_BO = 120 is in brackets.

| M | fixed W = 120 | RTT/2 | sqrt | P_S fixed / RTT/2 / sqrt |
| ---: | ---: | ---: | ---: | ---: |
| 100 | 36.2 | 37.7 (+4.1%) | 36.2 (+0.2%) | 1.000 / 1.000 / 1.000 |
| 500 | 64.3 | 59.5 (−7.4%) | 59.6 (−7.3%) | 1.000 / 1.000 / 1.000 |
| 1000 | 85.0 | 68.6 (−19.3%) | 69.7 (−18.0%) | 0.988 / 1.000 / 1.000 |
| 2000 | 99.9 | 79.1 (−20.8%) | 78.9 (−21.0%) | 0.756 / 1.000 / 1.000 |
| 3000 | 102.1 | 88.8 (−13.1%) | 85.6 (−16.2%) | 0.530 / 0.999 / 1.000 |
| 4000 | 102.2 | 97.7 (−4.3%) | 91.8 (−10.2%) | 0.407 / 0.990 / 0.999 |

- **Against the fixed window,** the sqrt rule is faster at 66 of 75 points, by up to 25.4% ((ii), M = 4000). It is slower at 9 low-load points, by at most 0.6%: (ii) M ≤ 500, (iii) M = 100, (iv) M ≤ 300. Its P_S is at least 0.9995 everywhere.
- **Against RTT/2,** the sqrt rule is not always better. For (iii) at M = 500–1600, RTT/2 is faster by up to 1.6%. For (ii) and (iv) at M = 1600–2000 the two are within 0.3%.
- **Where the load term helps:** at low load RTT/2 is up to 4.1% slower than the fixed window, while sqrt loses at most 0.6%. For (iii) at M = 4000 the sqrt rule is 6.1% faster than RTT/2.
- **The shrinking gain of (iii) above M = 2000 is partly a survivor effect.** D_c counts successful UEs only. At M = 4000 the fixed window loses 59% of the UEs, so its D_c stops growing while P_S falls to 0.407. D_c must be read together with P_S.
- The 12 points shared with set G (same seeds) are identical. The 153 points of the sweep match the predictions written before them ([`prediction.csv`](results/raw/beam/prediction.csv)): max |ΔP_S| = 0.0002, max relative ΔD_c = 0.21%.

All 75 comparisons with 95% CIs: [results/beam.md](results/beam.md).

**Summary of the policy result.** Fewer transmissions per UE (−23 to −35% at M = 2000 in the 50 km beam at 10°; −16 to −27% under E2) also means less PRACH load and less UE energy. Under the satellite delay, at high load and in a beam-sized cell, the gain comes from doing *fewer* retries, not faster ones.

Full table with collision probability, transmissions per UE, and ns-3 means ± 95% CI next to the analysis values: [results/tables.md](results/tables.md).

**Validation.**

- **ns-3 vs. extended analysis:** on all 318 points (9,540 runs), max |ΔP_S| = 0.0011 and max relative ΔD_c = 0.21%. 0 points are beyond the tolerance (`tests/check_ntn.py`: PASS).
- **E0 regression:** with RTT = 0, the NTN simulator reproduces all 180 comparable A4 runs count for count. So the modification changes nothing else in the baseline.
- `check_ntn.py` also checks conservation (success + failure = M), matrix completeness (318 / 318), and D_c − D_a ∈ [RTT_c, RTT_c + D_diff].
- **Held-out matrix (U1, U2):** all 45 points and 1,350 runs pass the same checks, except the E0 regression, which does not apply to them.
- **Geometry matrix (G):** all 72 points and 2,160 runs pass the same checks.
- **Beam load sweep (B):** all 153 points and 4,590 runs pass the same checks.
- **Fill-in runs:** all 81 points and 2,430 runs pass the same checks (max |ΔP_S| = 0.0004, max relative ΔD_c = 0.01% against the analysis).
- The extended analysis equals the A4 analysis at zero delay (max difference 3·10⁻⁹).
- Before the VM run, an independent Python Monte Carlo had already matched the analysis on all 318 points (|ΔP_S| ≤ 0.002).

## 8. Limitations

- **Simple geometry.** E1–E4, U1 and U2 use the maximum RTT for all UEs and an assumed spread (§4). Set G derives the delay from the elevation, but with one beam, one satellite position per run, no motion or handover during the burst, and the gateway at the same elevation as the cell. d_u is drawn uniformly instead of from UE positions in the cell. The 50 km cell is the LEO-600 S-band beam of TR 38.821 (Set 1); the 475 km cell is not a 3GPP value.
- **Ideal timing advance.** Every preamble is assumed to land on the RO grid (perfect GNSS/ephemeris pre-compensation). Residual timing errors would cause extra preamble detection failures that are not modelled.
- **RA procedure abstraction.** As in [1] the channel is error-free and only preamble collisions count. There is no detection miss, no RAR window limit, no Msg3/Msg4 contention resolution and no RAR loss. With NTN, the `ra-ResponseWindow` offset and the RTT-long contention resolution would add more delay per attempt. That would strengthen the case for fewer retries, but it is not quantified here.
- **One-shot arrival only.** With spread arrivals (e.g. Beta(3,4) over 10 s, TR 37.868) the wave structure changes. The policy constant κ = 0.4 is fitted on this traffic model and on LEO RTTs of 12.9–41.8 ms. U1 and U2 test it at higher load and at the GEO delay, but with the same one-shot arrival and the same three patterns.
- **Large cells.** When D_diff is several ms, the rule gives little or no gain (Finding 8, analysis only). A rule that includes D_diff is the natural next step.
- **One elevation in the load sweep.** Set B covers the full load range only at 10°. At 30° and 90° only M = 1000 and 2000 were run, without RTT/2.
- **Low load.** For small bursts the sqrt rule is up to 1% slower than W_BO = 120 (Finding 6; at most 0.6% in the 50 km beam, Finding 9). The gNB could keep the baseline window when its load estimate is small; this is not tested.
- **Load estimate.** The sqrt policy assumes the gNB knows M. Table 2 of [results/tables.md](results/tables.md) shows the effect of a factor-2 error. The load-blind RTT/2 rule is a fallback for LEO only: with a GEO delay and M ≤ 1000 it is mostly slower than the fixed window (Finding 5).
- **Metric choice.** D_c counts until the UE learns its preamble succeeded, not until the RRC connection is set up.

## 9. Reproduction

```bash
# Linux VM (ns-3.44, core module): build, self-test, full matrix, checks
bash final-project/scripts/vm_run.sh            # JOBS=8 RUNS=30 SAMPLES=3334 by default
# copy final-project/results/raw/{ntn_runs,ntn_summary,ntn_hist_M1000}.csv + environment.txt back, then:
python final-project/tests/check_ntn.py
python final-project/scripts/plot_ntn.py        # -> results/figures/*.png, results/tables.md
python final-project/scripts/ntn_analysis.py    # analysis regression + headline numbers

# Held-out conditions (U1, U2; results/raw/unseen/)
python final-project/scripts/unseen_conditions.py --predict   # analysis only, refuses to overwrite prediction.csv
SET=unseen bash final-project/scripts/vm_run.sh               # on the VM; or run_unseen_remote.sh from Windows
python final-project/tests/check_ntn.py final-project/results/raw/unseen
python final-project/scripts/unseen_conditions.py             # -> results/unseen.md

# Geometry (set G; results/raw/geometry/)
python final-project/scripts/ntn_geometry.py                  # self-check (25.773 ms at 10 deg) + delay table
python final-project/scripts/geometry_conditions.py --predict # analysis only, refuses to overwrite prediction.csv
bash final-project/scripts/run_set_remote.sh geometry         # from Windows; or SET=geometry bash vm_run.sh on the VM
python final-project/tests/check_ntn.py final-project/results/raw/geometry
python final-project/scripts/geometry_conditions.py           # -> results/geometry.md
python final-project/scripts/geometry_conditions.py --max-cell # Finding 8 (analysis only)

# Load sweep of the 50 km beam (set B; results/raw/beam/)
python final-project/scripts/beam_load.py --predict           # analysis only, refuses to overwrite prediction.csv
bash final-project/scripts/run_set_remote.sh beam             # from Windows; or SET=beam bash vm_run.sh on the VM
python final-project/tests/check_ntn.py final-project/results/raw/beam
bash final-project/scripts/run_set_remote.sh grid             # fill-in points for Figs. 4 and 7
python final-project/tests/check_ntn.py final-project/results/raw/grid
python final-project/scripts/beam_load.py                     # -> results/beam.md, results/figures/fig7_beam_load.png
```

## References

[1] T.-A. Lin and R.-G. Cheng, "Analytical Modeling and Performance Evaluation of Beam-Based Random Access Protocol for 5G Beamforming Networks," *IEEE Internet of Things Journal*, vol. 10, no. 24, pp. 22246–22255, Dec. 2023, doi: [10.1109/JIOT.2023.3305547](https://doi.org/10.1109/JIOT.2023.3305547).

[2] S. Jeon, S. Kim, G. Im, and Y.-S. Jeon, "Beam-Hopping Pattern Design for Grant-Free Random Access in LEO Satellite Communications," *IEEE Transactions on Wireless Communications*, vol. 25, pp. 8246–8259, 2026, doi: [10.1109/TWC.2025.3636684](https://doi.org/10.1109/TWC.2025.3636684).

[3] 3GPP, [TR 38.821](https://portal.3gpp.org/desktopmodules/Specifications/SpecificationDetails.aspx?specificationId=3525), "Solutions for NR to Support Non-Terrestrial Networks (NTN)," V16.2.0, Table 5.3.2.1-1.

[4] 3GPP, [TS 38.321](https://portal.3gpp.org/desktopmodules/Specifications/SpecificationDetails.aspx?specificationId=3194), "NR; Medium Access Control (MAC) Protocol Specification," V19.4.0.

[5] 3GPP TR 37.868, "Study on RAN Improvements for Machine-type Communications," V11.0.0.

[6] C.-H. Wei, G. Bianchi, and R.-G. Cheng, "Modeling and Analysis of Random Access Channels With Bursty Arrivals in OFDMA Wireless Networks," *IEEE Transactions on Wireless Communications*, vol. 14, no. 4, pp. 1940–1953, Apr. 2015, doi: [10.1109/TWC.2014.2377121](https://doi.org/10.1109/TWC.2014.2377121).
