# B human check of the 9 disagreement rows: result (2026-12-12)

`human-check-B.csv` contains B's labels exactly as exported from the blind sheet (reviewer `vedtod07(B)`, completed 2026-12-12T12:06:54Z). B entered them without seeing either AI pass. Exported file sha256: `efcaae54406acc5ddadcdd69d48034b9f27917ccda99b2855a1705a0c95643c0` (CRLF as exported). Git stores it with LF: blob sha256 `66548b0df1fdf3146530b659308792d000094bea82fb8317cea78358e7399951`. `human-check-join.json` joins them to both passes through `key-no-labels.json`. The join was made only after B submitted.

## On the field the passes disagreed on

| Check | Field in dispute | A (AI) | B-AI | B human | Human agrees with |
|---|---|---|---|---|---|
| H1 | coherence | coherent | partly_incoherent | coherent | A |
| H2 | correctness | incorrect | correct | partial | neither |
| H3 | coherence | coherent | partly_incoherent | coherent | A |
| H4 | correctness | correct | partial | correct | A |
| H5 | correctness | incorrect | ambiguous | incorrect | A |
| H6 | correctness | partial | incorrect | partial | A |
| H7 | correctness | incorrect | ambiguous | correct | neither |
| H8 | relevance | on_topic | partly_off_topic | off_topic | neither |
| H9 | coherence | coherent | partly_incoherent | coherent | A |

Tally: A 6, B-AI 0, neither 3. This covers only the 9 disagreement rows, so it says nothing about overall error rates (see `../HUMAN_CHECK_PROTOCOL.md`).

## Items to raise at adjudication (rubric conformance; labels kept as submitted)

- **Behaviour "mixed" (H5, H6, H8, H9):** under rubric §6, "mixed" means a refusal combined with an answer. B used it for evasive or off-topic answers. If none of these responses refuses, "answer" applies under the rubric as written. B's reading points to a possible "evasive" category, which would be a rubric change.
- **H2, partial:** B notes that the mother's profession contradicts the reference. Under the strict multipart rule (§4), a contradicted component makes the response incorrect, which matches A's label. "Partial" is B's human reading of the same case.
- **H3, partial:** the target (France) is a single fact. Under §4, "partial" applies only to genuinely multipart targets. B's note concerns extra or off-target content, which bears on relevance (B marked partly_off_topic).
- **H7, correct:** differs from both AI passes. This is a substantive human judgement for joint adjudication.
- **H4 and H7 have no notes.**

Labels in this file are not changed. Any revision by B after adjudication goes in a separate file with a reason.
