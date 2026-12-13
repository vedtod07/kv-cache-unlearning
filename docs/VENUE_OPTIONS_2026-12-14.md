# Venue options after dropping EACL SRW

**Date:** 14 December 2026. Dates were checked by web search on this date. Recheck every date and policy against the official call before planning around it; several are estimates and are marked as such.

## What the paper can realistically be

- **Contribution:** a controlled measurement study plus an evaluation protocol: paired ordinary/INT4 responses, a disclosure-interpretable item set, and conditional recovery against a retain-model control.
- **Likely result:** null or inconclusive recovery, with a measurable utility cost and qualitative findings (the prompt-only quantization semantics, RMU fragment leakage). That fits venues that value careful negative results and evaluation methodology more than venues that reward headline effects.
- **Time to a submittable draft:** joint freeze (Dec–Jan) → about 3.2 T4 GPU-hours plus Colab overhead → blind annotation of changed pairs plus the ordinary baseline (the largest cost; probably 1,000–2,000 judgments per annotator) → analysis and writing. Realistically **mid-February to March 2027** at the earliest.

## Ranked recommendation

| Rank | Venue | Deadline (status) | Fit | Why |
|---|---|---|---|---|
| 1 | **ICML 2027 workshops** (unlearning, trustworthy or efficient-inference themes) | Calls "to be posted"; ICML workshop deadlines are typically late May–June (**estimate**) | High | Workshop length suits one model and one benchmark. The timeline allows the full confirmation run plus adjudication. Conference: Rio de Janeiro, July 31–Aug 6, 2027. |
| 2 | **TMLR** (rolling) | No deadline | High | Values correctness over novelty, so a null result written carefully is acceptable. It's a journal, so later venues can't take it as a full paper. Good if workshops don't fit or the result is clearly null. |
| 3 | **COLM 2027** (full paper) | About 30 March 2027 (**tentative**; not yet announced) | Medium | Directly about language-model evaluation. Needs a stronger paper: probably a second model or the answer-K/V stress condition, and full-text novelty clearance. |
| 4 | **ICLR 2027 workshops** | Suggested contribution deadline 1 Feb 2027; individual CFPs govern | Low–medium | Only if the freeze happens by early January. A search found no workshop clearly on unlearning or KV-cache safety among those visible so far, so check the accepted list before planning. |
| 5 | ACL ARR (for ACL/EMNLP 2027) | Jan 4, 2027 cycle: not feasible. Later cycles (**estimate**: spring) | Medium | Needs a full paper with broader coverage. Consider only if the extension in rank 3 is done. |
| — | ICML 2027 main track | Jan 22, 2027 (abstract Jan 14) | Not feasible | The confirmation hasn't run. |
| — | SaTML 2027 | Passed (Sep 29, 2026) | — | SaTML 2028 (likely autumn 2027) is a good later option for the security framing. |

**Recommended plan:** aim the confirmation and the paper at an **ICML 2027 workshop**, and hold the TMLR version as the fallback or the follow-up. Decide on COLM by about 1 March, based on whether the freeze and run are complete and whether one extension (the answer-K/V stress condition or a second model) is affordable.

## Check before committing to any venue

- Archival status: workshops are usually non-archival, which keeps later conference options open.
- Policies on dual submission and arXiv.
- AI-use disclosure rules. These matter here, because the specs, analysis code and parts of the annotation were AI-drafted.
- Page limits.
- The novelty screen against "Alignment Collapse Under KV Cache Quantization" (the revision of 5 November), which must be done at full-text level before any submission.

## Sources checked (14 Dec 2026)

- ICLR 2027 call for workshops: https://iclr.cc/Conferences/2027/CallForWorkshops
- ACL 2027 first call for papers: https://www.aclweb.org/portal/content/acl-2027-first-call-papers; ARR dates: https://aclrollingreview.org/dates
- ICML 2027 dates (official blog): https://blog.icml.cc/category/icml-2027/
- SaTML 2027: https://satml.org/index
- COLM 2027 (tracker, tentative): https://researchguru.ai/conferences/colm/
