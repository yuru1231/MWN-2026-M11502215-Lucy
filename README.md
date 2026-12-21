# <center>Multimedia Wireless Networks (ET5907701)</center>



- [Multimedia Wireless Networks (ET5907701)](#multimedia-wireless-networks-et5907701)
  - [Introduction](#introduction)
  - [1. Profile](#1-profile)
  - [2. Assignments](#2-assignments)
    - [A1 — Background Study Notes](#a1--background-study-notes)
    - [A2 — ns-3 Setup \& First Scenario](#a2--ns-3-setup--first-scenario)
    - [A3 — Literature Review](#a3--literature-review)
    - [A4 — Baseline Reproduction](#a4--baseline-reproduction)
    - [Final Project — Your Modification](#final-project--your-modification)

## Introduction

   ```
   MWN-2026-M11502215-Lucy/
   ├── README.md
   ├── A1-background/           study-note.md, slides/, rehearsal-feedback.md
   ├── A2-ns3-setup/            study-note.md, src/, results/, rehearsal-feedback.md
   ├── A3-literature-review/    study-note.md, revised-proposal.md, rehearsal-feedback.md
   ├── A4-baseline/             study-note.md, src/, results/, rehearsal-feedback.md
   └── final-project/           report.md, src/, results/, rehearsal-feedback.md
   ```

> Commit **every week**. The history is part of the grade — a single upload on the deadline is
> not acceptable.

## 1. Profile

1. Name: Lucy
2. Student ID: M11502215
3. Department: ECE
4. Student status: NTUST Student
5. Path: [MWN_Lucy](https://github.com/yuru1231/MWN-2026-M11502215-Lucy.git)
6. Topic: Effect of beam-to-RO mapping patterns on 5G beam-based random access (A4 baseline: Lin & Cheng, IEEE IoT-J 2023; Final: under LEO NTN feedback delay)
   - A1 initial topic: Impact of Traffic Demand on LEO NTN Performance Using SNS-3 (revised in [A3](A3-literature-review/revised-proposal.md))


## 2. Assignments

Every assignment is due **08:00 A.M. on the morning of its presentation** and is graded the
same way: **50% documents** (30% study note, 20% rehearsal presentation) + **50% presentation
& Q&A**. Record your rehearsal with
[PowerPoint Speaker Coach](https://support.microsoft.com/en-us/powerpoint/rehearse-your-slide-show-with-speaker-coach),
have an LLM review it, and commit the feedback.

| Assignment | Due & presented | Time |
| :--------- | :-------------- | :--- |
| [A1](#a1--background-study-notes) | Week 4 · 9/29 | 5 min |
| [A2](#a2--ns-3-setup--first-scenario) | Week 7 · 10/13 | 10 min |
| [A3](#a3--literature-review) | Week 11 · 11/17 | 10 min |
| [A4](#a4--baseline-reproduction) | Week 13 · 12/1 | 15 min |
| [Final Project](#final-project--your-modification) | Week 15 *(basic)* / Week 16 *(advanced)* | 20 min |

### A1 — Background Study Notes

- [Assignment Information](https://github.com/yuru1231/MWN-2026-M11502215-Lucy/tree/91e280fb4896bea96639277c9d632a5f01f77626/A1-background)
- Submissions:
  - [x] [Study Note](A1-background/study-note.md) — [five-minute presentation](https://github.com/yuru1231/MWN-2026-M11502215-Lucy/blob/91e280fb4896bea96639277c9d632a5f01f77626/A1-background/5_min_presentation.md), [how to read a paper](https://github.com/yuru1231/MWN-2026-M11502215-Lucy/blob/91e280fb4896bea96639277c9d632a5f01f77626/A1-background/How_to%20_Read_a_Paper.md), [project proposal](https://github.com/yuru1231/MWN-2026-M11502215-Lucy/blob/91e280fb4896bea96639277c9d632a5f01f77626/A1-background/Proposal.md)
  - [x] [Slides](A1-background/slides/)
  - [x] [Slides on pCloud](https://u.pcloud.link/publink/show?code=XZBSyLJZfqibhzNpDdLle1H7jhILXbmQdprX)
  - [x] [Rehearsal Presentation](A1-background/rehearsal-feedback.md) — Speaker Coach recording and the LLM review
  - [ ] [Peer Review](https://forms.gle/eGE2JJgjXpCXwqfq7)

### A2 — ns-3 Setup & First Scenario

- [Assignment Information](https://github.com/bmw-ece-ntust/multimedia-wireless-network?tab=readme-ov-file#a2--ns-3-setup--first-scenario)
- Submissions:
  - [x] [Study Note](https://github.com/yuru1231/MWN-2026-M11502215-Lucy/blob/main/A2-ns3-setup/study-note.md) — ns-3 version, platform, install steps, what broke, 3GPP TS 26.926 XR traffic model
  - [x] [Source code + run command](https://github.com/yuru1231/MWN-2026-M11502215-Lucy/blob/main/A2-ns3-setup/src) — TS 26.926 dual-eye-buffer XR video source (`a2_xr_traffic.cc`) + PDF/CDF verification script
  - [x] [Result from your own run](https://github.com/yuru1231/MWN-2026-M11502215-Lucy/blob/main/A2-ns3-setup/results) — throughput/delay, CSV traces, PCAP + Wireshark screenshots, frame size / jitter / inter-arrival PDF/CDF with KS test
  - [x] [Rehearsal Presentation](https://github.com/yuru1231/MWN-2026-M11502215-Lucy/blob/main/A2-ns3-setup/rehearsal-feedback.md) — Speaker Coach report (9:57, 118 wpm) and analysis with action items
  - [ ] [Peer Review](https://forms.gle/eGE2JJgjXpCXwqfq7)

### A3 — Literature Review

- [Assignment Information](https://github.com/bmw-ece-ntust/multimedia-wireless-network?tab=readme-ov-file#a3--literature-review)
- Submissions:
  - [ ] [Study Note](A3-literature-review/study-note.md) — per paper: problem / importance / challenges, system model (environment, I/Ps, O/Ps, metrics), experimental settings for ns-3
  - [ ] [Revised project proposal](A3-literature-review/revised-proposal.md) — what changed from A1 and why
  - [ ] [Rehearsal Presentation](A3-literature-review/rehearsal-feedback.md)
  - [ ] [Peer Review](https://forms.gle/eGE2JJgjXpCXwqfq7)

### A4 — Baseline Reproduction

- [Assignment Information](https://github.com/bmw-ece-ntust/multimedia-wireless-network?tab=readme-ov-file#a4--baseline-reproduction)
- Submissions:
  - [ ] [Study Note](A4-baseline/study-note.md)
  - [ ] [Flowchart + source code for simulation and analysis](A4-baseline/src/)
  - [ ] [Numerical results](A4-baseline/results/) — plotted against the paper's figure, with parameters, seeds and run count
  - [ ] [Rehearsal Presentation](A4-baseline/rehearsal-feedback.md)
  - [ ] [Peer Review](https://forms.gle/eGE2JJgjXpCXwqfq7)

### Final Project — Your Modification

- [Assignment Information](https://github.com/bmw-ece-ntust/multimedia-wireless-network?tab=readme-ov-file#final-project--your-modification)
- Submissions:
  - [x] [Final Report](final-project/report.md) — problem, related work, system model, ns-3 setup, baseline, your modification, results, limitations
  - [x] [Flowchart + source code](final-project/src/) for the modification (flowchart in report §4)
  - [x] [Results vs. baseline](final-project/results/)
  - [x] [Rehearsal Presentation](final-project/rehearsal-feedback.md) — Speaker Coach report (10:48, 121 wpm), analysis and LLM review · [Rehearsal recording](https://teams.microsoft.com/l/meetingrecap?driveId=b%21g8bFQQ52AEmv6SqV0Wdbrw9geZzO7StIiDIXTtNQ9wY7Ll6lIFQ4T6qNBaSZJLT4&driveItemId=01EKXZGC63KMB2U6F5HRFIQ35ABIKYXIMO&sitePath=https%3A%2F%2Fmailntustedutw-my.sharepoint.com%2F%3Av%3A%2Fg%2Fpersonal%2Fm11502215_ms_ntust_edu_tw%2FIQDbUwOqeL08SohvoAoVi6GOAeWkilluj6BY2ADLioCuzX8&fileUrl=https%3A%2F%2Fmailntustedutw-my.sharepoint.com%2F%3Av%3A%2Fg%2Fpersonal%2Fm11502215_ms_ntust_edu_tw%2FIQDbUwOqeL08SohvoAoVi6GOAeWkilluj6BY2ADLioCuzX8&threadId=19%3Ameeting_ZGUzOGVmOGYtMjlkNi00MDU1LWIxYzktZTJkYmRmMTIxNjU4%40thread.v2&organizerId=965583dd-abb0-4e35-8021-25f6fe39fc9a&tenantId=498ea0bc-cc9c-4a4b-bb98-6315bd49503d&callId=624e0f53-dd52-4566-8a9a-ee2935d1a291&threadType=Meeting&meetingType=MeetNow&subType=RecapSharingLink_RecapChiclet&recapType=RecordingAndTranscript)
  - [ ] [Peer Review](https://forms.gle/eGE2JJgjXpCXwqfq7)
