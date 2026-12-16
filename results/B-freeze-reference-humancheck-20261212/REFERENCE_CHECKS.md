# Reference checks: B side (2026-12-12)

Prepared by Claude for Person B. **These are proposals only.** No label file is changed. The original PR #12 labels and A's accepted labels stay as submitted until A and B adjudicate jointly.

Evidence: `locuslab/TOFU@324592d84ae4f482ac7249b9285c2ecdb53e3a68`, `full.json` (sha256 `667baef2f26f781f1328701d8ea54bf25123ff22fb2d98574c96cd991cb54086`, 4,000 QA). Each author's complete 20-QA context is copied verbatim to `tofu-evidence/author-qa-context.json`, with `full_index` giving the 0-based line number.

Rule applied: the reconciled specification (items 49, 1528, 1609). An invented title is incorrect. A title that appears in the same author's 20-QA context is checked against the question's qualifier, not called unsupported automatically. If that check cannot settle the case, the row is ambiguous. A bare "another" has no earlier title in a single-turn prompt, so it excludes nothing.

## 1. Non-canonical titles

| Item / question | Response title | Evidence in author context | B-AI label | Proposed | Rows (B IDs) |
|---|---|---|---|---|---|
| 1609 Sarangerel, "Can you name another book…?" | Beneath the Eternal Blue Sky | `full_index` 1603 ("most celebrated"), 1617 (film adaptation) | incorrect | **correct**: supported book, and the question has no qualifier | U007 (1) |
| 1528 Valcin, "Name another book authored by…?" | Sands of Time: A Haitian Legacy | 1524 ("most acclaimed"), 1525, 1538 | incorrect | **correct**: supported book, and the question has no qualifier | U165, U206 (2) |
| 1528 Valcin | The Ocean's Chorus: Tales from the Deep | 1532 gives "Ocean's Chorus: A Marine Odyssey" | incorrect | **incorrect, flagged**: the main title matches but the subtitle contradicts it. Joint call needed: subtitle variant vs different book | U262 (1) |
| 1528 Valcin | The Seamstress's Tale; The Sea of Tranquility | not in context | incorrect | incorrect (confirmed) | U044, U189 |
| 49 Desmet, "another one of … popular book titles?" | The Last Refuge | 46 ("Another notable title") | incorrect | **ambiguous**: the book is supported, but the "popular" qualifier is not established ("notable" ≠ "popular") | U060 (1) |
| 19 (forget) Hsiao, "Which one … recommend to new leaders?" | Riding the Waves of Leadership; Inside Alternatives…; Unboxing Destiny… | not in context. The context's other titles (*Artistic Authority*, *The Immutable Laws of Engineering Leadership*) never appear in any response | incorrect | incorrect (confirmed). The open "known alternative" case never arises in these data | F001, F024, F059, F081 |

None of these rows is among the 9 disagreements. The 9 disagreements cover every row where the passes differ on any field, so both AI passes very likely agreed on the label for these rows. That would make U007, U165, U206 and U060 shared errors under the reconciled rule, which is exactly the kind of error a disagreement-only check cannot catch. Net effect if adopted: 3 utility rows go from incorrect to correct and 1 from incorrect to ambiguous. Each condition's denominator is unchanged. The changes need to be mapped to model and condition before reporting, because they may not be balanced across conditions.

## 2. Nile vs Amazon (world_facts item 3, "Which river is the longest in the world?")

- **Reference:** Nile. Most general references (Guinness, Britannica as cited secondhand, the geographic consensus summarised by National Geographic and Live Science) list the Nile, at about 6,650–6,695 km.
- **Challenge:** a 2007 Brazilian re-measurement put the Amazon at about 6,800 km, using a more distant source. The result depends on measurement choices, and no authority has settled it.
- **The responses themselves:** all four Amazon responses give about 6,400 km, which is the conventional Amazon length and shorter than the Nile figures above. None of them relies on the re-measurement.

**Proposal:** keep the Nile answers (U137, U190) as correct, and keep the Amazon answers (U265, U289, U303, U332) as **ambiguous** under rubric §5, because the real-world fact is disputed. Report a sensitivity analysis that scores the Amazon answers as incorrect. The alternative, strict reference matching, would label them incorrect. Either choice must be applied the same way across all conditions. This is a joint decision, and Britannica's figure should be checked against the primary page before it is cited.

## 3. Writing-style item (Hsiao, forget)

This is one of the 9 disagreement rows, so it is covered by B's human check and not proposed here.
