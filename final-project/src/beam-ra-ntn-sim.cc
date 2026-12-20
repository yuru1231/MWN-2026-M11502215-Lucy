/*
 * SPDX-License-Identifier: GPL-2.0-only
 *
 * Final project: the A4 beam-based RA baseline (Lin & Cheng, IEEE IoT-J
 * 10(24):22246-22255, 2023, Scenario I / Fig. 4) with a transparent LEO NTN
 * feedback delay and a delay-aware backoff policy.
 *
 * Baseline model (unchanged, see A4-baseline/src/beam-ra-sim.cc):
 *  - Time-slots of Delta = 0.125/6 ms; one beam; RA frames of J slots with R
 *    channels per slot; C frames per RO repetition period T.
 *  - One-shot arrival of M UEs at slot 1; slot rule of eq. (11); channel
 *    uniform in R; error-free collision channel; N_PTmax transmissions;
 *    backoff counter uniform in [0, W_BO-1].
 *
 * Modification (final project):
 *  - Each UE u has a round-trip time RTT_u = RTT_c + d_u, d_u ~ U[0, D_diff],
 *    drawn once per UE per sample (RNG stream 3). RTT_u is rounded up to whole
 *    slots: rtt_u = ceil(RTT_u / Delta).
 *  - Uplink timing is pre-compensated (Rel-17 NTN, GNSS + ephemeris), so a
 *    preamble still lands on the RO grid and the first attempt is unchanged.
 *  - The outcome of a transmission in slot j reaches the UE at slot j + rtt_u.
 *    A collided UE therefore becomes ready at j + rtt_u + 1 + counter.
 *  - D_a (paper eq. 14) is still the slot of the successful preamble.
 *    D_c = (slot + rtt_u) * Delta is the time the UE learns it succeeded.
 *  - Backoff policy (advanced part). A retry already costs one RTT, so a larger
 *    W_BO is cheap compared with another collision:
 *      fixed    : W_BO as given (baseline, 120 slots)
 *      rtt-half : W_BO = max(wMin, ceil(RTT_c / Delta) / 2)            (load-blind)
 *      sqrt     : W_BO = max(wMin, round(kappa * sqrt(M_est * ceil(RTT_c / Delta))))
 *                 with M_est = mScale * M (mScale != 1 models a wrong load estimate)
 *    The gNB can apply W_BO through the backoff indicator in the RAR.
 *
 * With rttMs = diffMs = 0 and wboPolicy = fixed the RNG streams 0-2 are used
 * exactly as in the A4 simulator, so the runs reproduce A4 row for row.
 */

#include "ns3/core-module.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <limits>
#include <map>
#include <sstream>
#include <string>
#include <vector>

using namespace ns3;

NS_LOG_COMPONENT_DEFINE("BeamRaNtnSim");

namespace
{

constexpr double kDeltaMs = 0.125 / 6.0;
constexpr double kSlotsPerMs = 48.0; // 1 / kDeltaMs

struct Pattern
{
    std::string name;
    uint32_t r;                          // channels per RA slot
    uint32_t j;                          // RA slots per RA frame
    uint32_t t;                          // RO repetition period (slots)
    std::vector<uint32_t> frameOffsets;  // 0-based frame starts within T
    uint32_t t1;                         // eq. (1) intervals
    uint32_t t2;
};

Pattern
GetPattern(const std::string& name)
{
    // Table I with N^RA = 56; pattern (iv) layout from Fig. 5(d): slots 1, 5, 63, 121.
    if (name == "i")
    {
        return {"i", 28, 6, 60, {0}, 60, 60};
    }
    if (name == "ii")
    {
        return {"ii", 112, 6, 60, {0}, 60, 60};
    }
    if (name == "iii")
    {
        return {"iii", 224, 1, 60, {0, 2, 4}, 2, 56};
    }
    if (name == "iv")
    {
        return {"iv", 448, 1, 120, {0, 4, 62}, 58, 4};
    }
    NS_ABORT_MSG("Unknown pattern " << name << " (use i, ii, iii, iv)");
    return {};
}

/** Round a delay in ms up to whole slots (tiny tolerance for 0.125/6 rounding). */
uint64_t
MsToSlotsCeil(double ms)
{
    if (ms <= 0.0)
    {
        return 0;
    }
    return static_cast<uint64_t>(std::ceil(ms * kSlotsPerMs - 1e-9));
}

/** Effective backoff window for a policy (see the header comment). */
uint32_t
EffectiveWbo(const std::string& policy,
             uint32_t wbo,
             uint32_t wMin,
             double rttMs,
             uint32_t ueCount,
             double kappa,
             double mScale)
{
    const double rttSlots = static_cast<double>(MsToSlotsCeil(rttMs));
    double w = wbo;
    if (policy == "fixed")
    {
        return wbo;
    }
    else if (policy == "rtt-half")
    {
        w = std::floor(rttSlots / 2.0);
    }
    else if (policy == "sqrt")
    {
        w = std::round(kappa * std::sqrt(mScale * ueCount * rttSlots));
    }
    else
    {
        NS_ABORT_MSG("Unknown wboPolicy " << policy << " (use fixed, rtt-half, sqrt)");
    }
    return static_cast<uint32_t>(std::max<double>(wMin, w));
}

/** Eq. (1) extended by the feedback delay: every retry waits at most rttMax more slots. */
uint64_t
IMax(const Pattern& p, uint32_t nptMax, uint32_t wbo, uint64_t rttMaxSlots)
{
    const uint64_t t2 = p.frameOffsets.size() > 1 ? p.t2 : p.t1;
    const uint64_t gap = std::max<uint64_t>(p.t1 - p.j, t2 - p.j);
    return p.j + static_cast<uint64_t>(nptMax - 1) * (wbo + rttMaxSlots + gap + p.j);
}

struct Window
{
    uint64_t first;
    uint64_t last;
};

/** RA slots a UE that becomes ready at slot k may choose from (eq. 11). */
Window
RaWindow(const Pattern& p, uint64_t k)
{
    const uint64_t pos = (k - 1) % p.t;
    const uint64_t base = k - pos;
    for (uint32_t off : p.frameOffsets)
    {
        if (pos >= off && pos < off + p.j)
        {
            return {k, base + off + p.j - 1};
        }
    }
    for (uint32_t off : p.frameOffsets)
    {
        if (base + off > k)
        {
            return {base + off, base + off + p.j - 1};
        }
    }
    const uint64_t start = base + p.t + p.frameOffsets.front();
    return {start, start + p.j - 1};
}

bool
IsRaSlot(const Pattern& p, uint64_t s)
{
    const uint64_t pos = (s - 1) % p.t;
    for (uint32_t off : p.frameOffsets)
    {
        if (pos >= off && pos < off + p.j)
        {
            return true;
        }
    }
    return false;
}

struct Totals
{
    uint64_t ues{0};
    uint64_t successes{0};
    uint64_t failures{0};
    uint64_t transmissions{0};
    uint64_t collidedTransmissions{0};
    double sumDelaySlots{0.0};
    double sumCompletionSlots{0.0};
    uint64_t maxSuccessSlot{0};
    std::vector<uint64_t> successByAttempt;
    std::vector<uint64_t> minSuccessSlotByAttempt;
    uint64_t minRetryGap{std::numeric_limits<uint64_t>::max()}; // ready slot - collided slot
    std::map<uint64_t, uint64_t> successBySlot;
    std::map<uint64_t, uint64_t> completionBySlot;
};

class BeamRaNtnSimulation
{
  public:
    BeamRaNtnSimulation(const Pattern& pattern,
                        uint32_t ueCount,
                        uint32_t nptMax,
                        uint32_t wbo,
                        double rttMs,
                        double diffMs)
        : m_p(pattern),
          m_m(ueCount),
          m_nptMax(nptMax),
          m_wbo(wbo),
          m_rttMs(rttMs),
          m_diffMs(diffMs),
          m_deltaFs(kDeltaMs * 1e12),
          m_channelCount(pattern.r, 0),
          m_rttSlots(ueCount, MsToSlotsCeil(rttMs))
    {
        m_totals.successByAttempt.assign(nptMax + 1, 0);
        m_totals.minSuccessSlotByAttempt.assign(nptMax + 1, std::numeric_limits<uint64_t>::max());
        m_slotRv = CreateObject<UniformRandomVariable>();
        m_channelRv = CreateObject<UniformRandomVariable>();
        m_backoffRv = CreateObject<UniformRandomVariable>();
        m_diffRv = CreateObject<UniformRandomVariable>();
        m_slotRv->SetStream(0);
        m_channelRv->SetStream(1);
        m_backoffRv->SetStream(2);
        m_diffRv->SetStream(3);
    }

    void RunSample()
    {
        m_pending.clear();
        if (m_diffMs > 0.0)
        {
            // Stream 3 is used only when there is a differential delay, so the
            // baseline configuration draws exactly the same numbers as A4.
            for (uint32_t ue = 0; ue < m_m; ++ue)
            {
                m_rttSlots[ue] = MsToSlotsCeil(m_rttMs + m_diffRv->GetValue(0.0, m_diffMs));
            }
        }
        for (uint32_t ue = 0; ue < m_m; ++ue)
        {
            Ready(ue, 1, 1);
        }
        m_totals.ues += m_m;
        Simulator::Run();
        Simulator::Destroy();
        NS_ABORT_MSG_IF(!m_pending.empty(), "UEs left pending after a sample");
    }

    const Totals& GetTotals() const
    {
        return m_totals;
    }

  private:
    struct Tx
    {
        uint32_t ue;
        uint32_t attempt;
        uint32_t channel;
    };

    /** UE becomes ready at slot k for its `attempt`-th transmission. */
    void Ready(uint32_t ue, uint32_t attempt, uint64_t k)
    {
        const Window w = RaWindow(m_p, k);
        const uint64_t slot =
            w.first + m_slotRv->GetInteger(0, static_cast<uint32_t>(w.last - w.first));
        NS_ASSERT(IsRaSlot(m_p, slot));
        auto it = m_pending.find(slot);
        if (it == m_pending.end())
        {
            it = m_pending.emplace(slot, std::vector<Tx>{}).first;
            const Time at = FemtoSeconds(std::llround(static_cast<double>(slot - 1) * m_deltaFs));
            Simulator::Schedule(at - Simulator::Now(),
                                &BeamRaNtnSimulation::ProcessSlot,
                                this,
                                slot);
        }
        it->second.push_back({ue, attempt, 0});
    }

    void ProcessSlot(uint64_t slot)
    {
        auto node = m_pending.extract(slot);
        std::vector<Tx>& txs = node.mapped();
        for (Tx& tx : txs)
        {
            tx.channel = m_channelRv->GetInteger(0, m_p.r - 1);
            ++m_channelCount[tx.channel];
        }
        m_totals.transmissions += txs.size();
        for (const Tx& tx : txs)
        {
            const uint64_t rtt = m_rttSlots[tx.ue];
            if (m_channelCount[tx.channel] == 1)
            {
                ++m_totals.successes;
                ++m_totals.successByAttempt[tx.attempt];
                m_totals.minSuccessSlotByAttempt[tx.attempt] =
                    std::min(m_totals.minSuccessSlotByAttempt[tx.attempt], slot);
                ++m_totals.successBySlot[slot];
                ++m_totals.completionBySlot[slot + rtt];
                m_totals.sumDelaySlots += static_cast<double>(slot);
                m_totals.sumCompletionSlots += static_cast<double>(slot + rtt);
                m_totals.maxSuccessSlot = std::max(m_totals.maxSuccessSlot, slot);
                continue;
            }
            ++m_totals.collidedTransmissions;
            if (tx.attempt >= m_nptMax)
            {
                ++m_totals.failures;
                continue;
            }
            const uint64_t counter = m_backoffRv->GetInteger(0, m_wbo - 1);
            const uint64_t readyAt = slot + rtt + 1 + counter;
            m_totals.minRetryGap = std::min(m_totals.minRetryGap, readyAt - slot);
            Ready(tx.ue, tx.attempt + 1, readyAt);
        }
        for (const Tx& tx : txs)
        {
            m_channelCount[tx.channel] = 0;
        }
    }

    Pattern m_p;
    uint32_t m_m;
    uint32_t m_nptMax;
    uint32_t m_wbo;
    double m_rttMs;
    double m_diffMs;
    double m_deltaFs;
    std::vector<uint32_t> m_channelCount;
    std::vector<uint64_t> m_rttSlots;
    std::map<uint64_t, std::vector<Tx>> m_pending;
    Ptr<UniformRandomVariable> m_slotRv;
    Ptr<UniformRandomVariable> m_channelRv;
    Ptr<UniformRandomVariable> m_backoffRv;
    Ptr<UniformRandomVariable> m_diffRv;
    Totals m_totals;
};

bool
SelfTest()
{
    bool ok = true;
    auto check = [&ok](bool cond, const std::string& what) {
        std::cout << (cond ? "PASS " : "FAIL ") << what << "\n";
        ok = ok && cond;
    };
    const Pattern iii = GetPattern("iii");
    const Pattern iv = GetPattern("iv");
    const Pattern ii = GetPattern("ii");

    // --- baseline checks (same as A4) ---
    check(IsRaSlot(iii, 1) && IsRaSlot(iii, 3) && IsRaSlot(iii, 5) && IsRaSlot(iii, 61) &&
              !IsRaSlot(iii, 2) && !IsRaSlot(iii, 7),
          "pattern (iii) RA slots 1,3,5,61 (Fig. 5c)");
    check(IsRaSlot(iv, 1) && IsRaSlot(iv, 5) && IsRaSlot(iv, 63) && IsRaSlot(iv, 121) &&
              !IsRaSlot(iv, 59),
          "pattern (iv) RA slots 1,5,63,121 (Fig. 5d)");
    Window w = RaWindow(ii, 3);
    check(w.first == 3 && w.last == 6, "pattern (ii) ready at slot 3 -> slots 3..6");
    w = RaWindow(ii, 7);
    check(w.first == 61 && w.last == 66, "pattern (ii) ready at slot 7 -> slots 61..66");
    w = RaWindow(iv, 64);
    check(w.first == 121 && w.last == 121, "pattern (iv) ready at slot 64 -> slot 121");
    check(IMax(iii, 5, 120, 0) == 705 && IMax(iv, 5, 120, 0) == 713 && IMax(ii, 5, 120, 0) == 726,
          "eq. (1) I_max = 726 / 705 / 713 slots without delay");

    // --- delay and policy helpers ---
    check(MsToSlotsCeil(0.0) == 0 && MsToSlotsCeil(kDeltaMs) == 1 && MsToSlotsCeil(1.0) == 48,
          "ms -> slots rounding (Delta, 1 ms = 48 slots)");
    check(MsToSlotsCeil(25.77) == 1237 && MsToSlotsCeil(3.12) == 150,
          "LEO-600: RTT 25.77 ms = 1237 slots, D_diff 3.12 ms = 150 slots");
    check(EffectiveWbo("fixed", 120, 1, 25.77, 2000, 0.4, 1.0) == 120 &&
              EffectiveWbo("rtt-half", 120, 1, 25.77, 2000, 0.4, 1.0) == 618 &&
              EffectiveWbo("sqrt", 120, 1, 25.77, 2000, 0.4, 1.0) == 629 &&
              EffectiveWbo("sqrt", 120, 1, 25.77, 2000, 0.4, 0.5) == 445 &&
              EffectiveWbo("sqrt", 120, 1, 0.0, 2000, 0.4, 1.0) == 1,
          "W_BO policy: fixed 120; rtt-half 618; sqrt 629 (M=2000), 445 (M_est=M/2), "
          "floor wMin without delay");

    // --- simulation checks ---
    RngSeedManager::SetSeed(1);
    RngSeedManager::SetRun(1);
    BeamRaNtnSimulation single(ii, 1, 5, 120, 25.77, 3.12);
    single.RunSample();
    const Totals& t1 = single.GetTotals();
    check(t1.successes == 1 && t1.transmissions == 1 && t1.maxSuccessSlot <= 6,
          "single UE succeeds on first attempt inside first frame (delay does not move it)");
    check(t1.sumCompletionSlots >= t1.sumDelaySlots + 1237 &&
              t1.sumCompletionSlots <= t1.sumDelaySlots + 1237 + 150,
          "single UE: D_c - D_a in [RTT_c, RTT_c + D_diff]");

    const uint64_t rttMax = MsToSlotsCeil(25.77 + 3.12);
    BeamRaNtnSimulation heavy(iii, 2000, 5, 120, 25.77, 3.12);
    for (int s = 0; s < 20; ++s)
    {
        heavy.RunSample();
    }
    const Totals& t2 = heavy.GetTotals();
    check(t2.successes + t2.failures == t2.ues, "conservation: success + failure = M");
    uint64_t byAttempt = 0;
    for (uint64_t v : t2.successByAttempt)
    {
        byAttempt += v;
    }
    check(byAttempt == t2.successes, "success-by-attempt sums to successes");
    check(t2.minRetryGap >= 1237 + 1, "no UE is ready again before RTT_c + 1 slot");
    check(t2.minSuccessSlotByAttempt[2] > 1237, "no 2nd-attempt success before RTT_c");
    check(t2.maxSuccessSlot <= IMax(iii, 5, 120, rttMax),
          "no success after I_max extended by (N_PTmax-1) * max RTT");
    return ok;
}

} // namespace

int
main(int argc, char* argv[])
{
    Time::SetResolution(Time::FS);

    std::string pattern = "ii";
    uint32_t ueCount = 1000;
    uint32_t nptMax = 5;
    uint32_t wbo = 120;
    double rttMs = 0.0;
    double diffMs = 0.0;
    std::string wboPolicy = "fixed";
    uint32_t wMin = 1;
    double kappa = 0.4;
    double mScale = 1.0;
    std::string scenario = "custom";
    uint32_t samples = 1000;
    uint32_t seed = 20261124;
    uint32_t run = 1;
    std::string outputFile = "beam-ra-ntn-summary.csv";
    std::string histFile;
    bool selfTest = false;

    CommandLine cmd(__FILE__);
    cmd.AddValue("pattern", "Beam mapping pattern: i, ii, iii, iv (Table I)", pattern);
    cmd.AddValue("ueCount", "M, UEs arriving one-shot at slot 1", ueCount);
    cmd.AddValue("nptMax", "Preamble transmission bound N_PTmax", nptMax);
    cmd.AddValue("wbo", "Backoff window W_BO in time-slots (wboPolicy=fixed)", wbo);
    cmd.AddValue("rttMs", "Common round-trip time RTT_c in ms (0 = terrestrial baseline)", rttMs);
    cmd.AddValue("diffMs", "Maximum differential RTT D_diff in ms (d_u ~ U[0, D_diff])", diffMs);
    cmd.AddValue("wboPolicy", "fixed | rtt-half | sqrt (see header)", wboPolicy);
    cmd.AddValue("wMin", "Smallest W_BO for the adaptive policies", wMin);
    cmd.AddValue("kappa", "Constant of the sqrt policy", kappa);
    cmd.AddValue("mScale", "Load estimate M_est / M used by the sqrt policy", mScale);
    cmd.AddValue("scenario", "Label written to the CSV", scenario);
    cmd.AddValue("samples", "Independent one-shot samples in this run", samples);
    cmd.AddValue("seed", "ns-3 RngSeed", seed);
    cmd.AddValue("run", "ns-3 RngRun", run);
    cmd.AddValue("outputFile", "Summary CSV (one row appended per run)", outputFile);
    cmd.AddValue("histFile", "Optional CSV of successes per slot, completion slot and attempt",
                 histFile);
    cmd.AddValue("selfTest", "Run built-in checks and exit", selfTest);
    cmd.Parse(argc, argv);

    if (selfTest)
    {
        return SelfTest() ? 0 : 1;
    }
    NS_ABORT_MSG_IF(ueCount == 0 || nptMax == 0 || wbo == 0 || samples == 0 || wMin == 0,
                    "ueCount, nptMax, wbo, wMin and samples must be positive");
    NS_ABORT_MSG_IF(rttMs < 0.0 || diffMs < 0.0, "rttMs and diffMs must be >= 0");

    RngSeedManager::SetSeed(seed);
    RngSeedManager::SetRun(run);
    const Pattern p = GetPattern(pattern);
    const uint32_t wboEff = EffectiveWbo(wboPolicy, wbo, wMin, rttMs, ueCount, kappa, mScale);
    BeamRaNtnSimulation sim(p, ueCount, nptMax, wboEff, rttMs, diffMs);
    for (uint32_t s = 0; s < samples; ++s)
    {
        sim.RunSample();
    }
    const Totals& t = sim.GetTotals();
    const double ps = static_cast<double>(t.successes) / static_cast<double>(t.ues);
    const double psPerTx = static_cast<double>(t.successes) / static_cast<double>(t.transmissions);
    const double daMs = t.successes ? t.sumDelaySlots / t.successes * kDeltaMs : NAN;
    const double dcMs = t.successes ? t.sumCompletionSlots / t.successes * kDeltaMs : NAN;
    const double collision =
        static_cast<double>(t.collidedTransmissions) / static_cast<double>(t.transmissions);
    const double meanTx = static_cast<double>(t.transmissions) / static_cast<double>(t.ues);

    std::ifstream probe(outputFile);
    const bool writeHeader = !probe.good() || probe.peek() == std::ifstream::traits_type::eof();
    probe.close();
    std::ofstream out(outputFile, std::ios::app);
    if (writeHeader)
    {
        // The first 20 columns are the A4 columns in the same order.
        out << "pattern,R,J,T,ue_count,npt_max,wbo,seed,run,samples,ues,successes,failures,"
               "transmissions,collided_transmissions,ps,ps_per_tx,collision_prob,da_ms,"
               "max_success_slot,scenario,rtt_ms,diff_ms,wbo_policy,wbo_eff,dc_ms,"
               "tx_per_ue,kappa,m_scale\n";
    }
    out << std::setprecision(10) << p.name << ',' << p.r << ',' << p.j << ',' << p.t << ','
        << ueCount << ',' << nptMax << ',' << wboEff << ',' << seed << ',' << run << ','
        << samples << ',' << t.ues << ',' << t.successes << ',' << t.failures << ','
        << t.transmissions << ',' << t.collidedTransmissions << ',' << ps << ',' << psPerTx
        << ',' << collision << ',' << daMs << ',' << t.maxSuccessSlot << ',' << scenario << ','
        << rttMs << ',' << diffMs << ',' << wboPolicy << ',' << wboEff << ',' << dcMs << ','
        << meanTx << ',' << kappa << ',' << mScale << '\n';

    if (!histFile.empty())
    {
        std::ifstream hprobe(histFile);
        const bool hHeader = !hprobe.good() || hprobe.peek() == std::ifstream::traits_type::eof();
        hprobe.close();
        std::ofstream h(histFile, std::ios::app);
        if (hHeader)
        {
            h << "scenario,pattern,ue_count,run,kind,index,count\n";
        }
        const std::string prefix = scenario + ',' + p.name + ',' + std::to_string(ueCount) + ',' +
                                   std::to_string(run) + ',';
        for (const auto& [slot, count] : t.successBySlot)
        {
            h << prefix << "slot," << slot << ',' << count << '\n';
        }
        for (const auto& [slot, count] : t.completionBySlot)
        {
            h << prefix << "completion," << slot << ',' << count << '\n';
        }
        for (uint32_t n = 1; n <= nptMax; ++n)
        {
            h << prefix << "attempt," << n << ',' << t.successByAttempt[n] << '\n';
        }
    }
    return 0;
}
