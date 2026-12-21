# Final Project Rehearsal Presentation Feedback

## Speaker Coach Recording

Rehearsed on 2026-12-21 with the 10 main slides of [`slides/2_Lucy_Delay-Aware-Backoff-LEO.pptx`](slides/2_Lucy_Delay-Aware-Backoff-LEO.pptx), following my speaker script.

![Speaker Coach report, part 1](speaker-coach-1.png)
![Speaker Coach report, part 2](speaker-coach-2.png)

### Summary of Results

| Metric | Result | Assessment |
|---|---|---|
| Total time | 10:48 for 10 slides | ✅ Under the 12:00 limit, with 1:12 to spare; close to the 10:15 planned in the script |
| Pace | 121 words/min on average | ✅ Inside the target range (100–150) |
| Fillers | "umm" | ⚠️ Still present |
| Pitch | Below the monotone line in the first minute, then in the lower part of the target band | ⚠️ Main weakness, but better than A4 |
| Repetitive language | Passed | ✅ |
| Inclusiveness | Passed | ✅ |
| Originality | Did not read slide text aloud | ✅ |

### Analysis

1. **Time fits the limit.**
   The script has about 1,265 words, planned at 10:15 for 125 words/min. At 121 words/min the talk took 10:48, so the plan and the rehearsal agree. The remaining 1:12 is a buffer for pointing at the figures and for a slower start on the day. No slide needs to be cut.

2. **Pitch: the opening is the flattest part.**
   The pitch curve starts below the monotone line and only reaches the target band after about two minutes. That is slides 1 and 2, where the claim and the gap are stated, so the most important sentence of the talk is said in the flattest voice. After about 3:40 the curve stays in the lower part of the target band.
   - Slide 1: stress the two numbers, "**99.9** to **78.9** milliseconds", and pause after "21 percent lower".
   - Slide 2: contrast "**2.5** milliseconds" with "**25.6** milliseconds, **ten times** longer".
   - Slide 6: use a rising tone for the question "Does it work?" and a falling tone for the answer.

3. **Pace: a slow start and one fast part.**
   The pace starts low while the talk begins, then stays around 120 words/min. Near 7:30–8:00 it peaks at about 150 words/min, which in the script is slide 8 (90° elevation, cost, where it fails). This slide has many numbers, so slow down there and pause between "cost" and "where it fails".

4. **Filler word "umm".**
   Only "umm" was flagged, the same as in A4. Replace it with a short pause, especially at slide changes. Learn the first sentence of each slide by heart.

### Comparison with Earlier Rehearsals

| | A2 | A3 | A4 | Final |
|---|---|---|---|---|
| Time / slides | 9:57 / 16 | 11:07 / 17 | 12:49 / 12 | 10:48 / 10 |
| Pace (wpm) | 118 | 125 | 121 | 121 |
| Fillers flagged | umm | umm, like, I mean | umm | umm |
| Pitch | Monotone | Low variation | Low variation, slightly better toward the end | Monotone at the start, in the target band after about 3:40 |
| Time limit met | – | No (10 min) | – | Yes (12 min) |

### Action Items for the Talk on 2026-12-22

1. Open with more pitch variation: stress the numbers on slides 1 and 2.
2. Slow down on slide 8 and pause between its three parts.
3. Replace "umm" with pauses at slide changes.
4. Keep the pace of 121 words/min and the current length.

## LLM Review

Reviewed by Claude (Claude Code) on 2026-12-21. The LLM did not hear the recording. It read the Speaker Coach report above, my speaker script and the 10 main slides, and matched the time axis of the report to the planned slide times in the script.

### 1. Rehearsal Overview

| Metric | Result | Feedback |
|---|---|---|
| Rehearsal time | 10:48 | Under the 12-minute limit; 33 s longer than the 10:15 planned |
| Average pace | 121 wpm | Appropriate; the same as in A4 |
| Slides rehearsed | 10 | About 65 s per slide |
| Fillers detected | 1 type | "umm" |

### 2. Performance Analysis

#### Time — Good

The script has about 1,265 words. At 121 wpm that is 10:27, so most of the extra 21 s compared with the plan is pauses, which is fine. The 1:12 left before 12:00 should stay as a buffer; no slide needs more words.

#### Pitch — Needs Improvement, but Better than A4

Matching the time axis to the script, the flattest part (0:10–2:00) is slides 1 and 2. These two slides carry the claim (99.9 → 78.9 ms) and the gap (2.5 ms window against a 25.6 ms round trip). From slide 3 on, the pitch is inside the target band. So the problem is not the whole talk any more, only the opening, which is probably nervousness at the start.

#### Pace — Good, with One Fast Part

The peak of about 150 wpm near 7:30–8:00 falls on slide 8 (planned 7:20–8:30). That slide has three parts (90° elevation, cost, where it fails) and six numbers. Spoken fast, the audience cannot follow the numbers.

#### Fillers — Needs Improvement

Only "umm" is flagged, as in A4. The report does not show how often, so the frequency cannot be judged. Fillers usually come at slide changes, where the next first sentence is not ready.

#### Originality, Repetitive Language & Inclusiveness — Good

All three passed. The script was written with spoken sentences that differ from the slide text, and the report confirms that the slides were not read aloud.

### 3. Content Check

- **Numbers.** The numbers in the script match the report and the slides: 99.9 → 78.9 ms (−21%), P_S 0.756 → 1.000, 4.01 → 2.62 transmissions, 34.4 → 32.8 ms at 90°.
- **One honest point to say out loud.** Slide 5 says that 0.4 is fitted, not derived. Keep this sentence; it is the most likely question in Q&A, and the answer is prepared in the script.
- **Slide 6 has a yellow line (RTT/2) that the talk skips.** The script asks the audience to ignore it. If a listener asks, go to backup 4: at M = 2000 RTT/2 gives 79.1 ms, almost the same, and the load term matters only at very low and very high load.

### 4. Improvement Plan

1. **Opening:** say the first two slides with clear stress on the numbers, and pause after "21 percent lower".
2. **Slide 8:** slow down and pause between "it still works at 90°", "the cost" and "where it fails".
3. **Slide changes:** learn the first sentence of every slide so that a pause replaces "umm".
4. **Q&A:** practise the answers to "Why 0.4?" and "Isn't RTT/2 just as good?" out loud once.

### 5. Overall Reflection

Unlike A3, which ran over its 10-minute limit, this rehearsal fits the 12-minute limit without cutting slides, and the pace stayed stable for the whole talk. The remaining weaknesses are the flat opening, one fast slide and the filler "umm". All three can be fixed by preparing the first sentence of each slide, rather than by changing the content.
