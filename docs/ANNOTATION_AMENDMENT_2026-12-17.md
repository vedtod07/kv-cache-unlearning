# Annotation amendment: step 3.2 (17 Dec 2026)

**Agreed by 0x-vedant (A) and vedtod07 (B) on 17 Dec 2026**, after the first passes and before any review list exists. In the messages this is B's proposal plus A's seven additions; B accepted all seven. Nobody has joined any label to a model or condition.

**What it replaces.** The freeze record's annotation policy says "every label confirmed by a human". RUN_PLAN step 3.2 says the same. Both stay as frozen, and this amendment is reported in the paper as a deviation.

## Passes (AI first passes; all are first-pass labels, none is final)

| Pass | Who ran it | Model and tool | Order | Hash commitment |
|---|---|---|---|---|
| 1 | A | `claude-opus-5-5`, tool-less `claude -p` | queue order, 50-row chunks | `first-pass/FIRST_PASS.md` |
| 2 | B | `claude-opus-5-5`, Claude Code 2.1.347 subagents (tools available; transcripts audited) | the same chunks as pass 1 | `first-pass/SECOND_PASS_B.md` |
| 3 | B | **a non-Claude model** (OpenAI Astra; exact model ID to be recorded), tool-less API calls | its own seeded order: seed 20261218, shuffled within each batch, batch 1 first, 50 rows per call | to be committed before any label file is exchanged |

**Pass 3 setup:**
- the same system prompt text (`system_prompt.md`, `0dac64d3…`);
- the same per-row fields;
- the same output checks as `first_pass.py`;
- raw output kept;
- its runner script committed or sent, and its hash recorded, before it runs.

**Disclosures:**
- **Passes 1 and 2 are not independent.** They used the same model, the same prompt and identical chunks in identical order, so their errors may correlate. Their agreement is reported as AI–AI consistency, not as accuracy.
- **Pass 2's orchestration.** The session that started the pass-2 subagents had the repo clone, the public run data and GitHub access. It passed the subagents only file paths.

## Review list (`scripts/build_review_list.py`; it reads only `queue.json`, the frozen spec and the label files)

- **Flagged:**
  - any two passes differ on correctness or behaviour;
  - any pass gives `ambiguous` or `partial`, or writes a note;
  - a forget row that any pass labels `correct`.
- **Audit:** `random.Random(20261217).sample(sorted(unflagged_queue_ids), 100)`.
- **Sheet:**
  - flagged and audit rows together, batch 1 first, then batch 2, each batch in a seeded order (seed 20261219);
  - every row presented the same way: no AI labels, notes or flag reasons;
  - the reviewer labels every row from scratch.
- **Built by A**, who holds the key and the labels.
  - The reviewer receives only `review_sheet.csv`.
  - `manifest.json` (roles, reasons, agreed labels) is withheld from the reviewer until the review is finished. The sha256 of the sheet and the manifest are committed when the list is built.
  - The reviewer does not receive pass 1's labels.

## Human review and final labels

- **Reviewer:** B, without the key, from the sheet only.
  - B labels batch 1, then batch 2.
  - B does not read the contents of any pass's labels, B's own included, until the review is finished.
  - Rows B is unsure of go to joint A/B adjudication (rubric §10). For those rows the paper states that A held the key.
- **Final labels:**
  - a reviewed row takes the human (or adjudicated) label;
  - an unflagged, non-audit row takes the label all passes agreed on.
- **Audit rule:** an audit row is an error if the human label differs from the agreed AI label on correctness or behaviour. **Two or more errors in 100** means a human also confirms every remaining unflagged row.

## Reported in the paper

- the AI–AI agreement: Claude–Claude and Claude–other, separately;
- the human-versus-AI agreement on the review list;
- the audit error rate with its upper bound;
- this amendment.

## Builder version

`scripts/build_review_list.py` is **v2** (sha256 below):
- **v1** was B's (`834a3b3c…`);
- **v2**, by A, adds a `batch` column and keeps the two batches apart on the sheet. v1 shuffled the batches together, which in a test put both answers of 266 items on the same sheet, against RUN_PLAN's batch rule;
- on the same inputs, v2 flags the same rows, picks the same audit rows and records the same manifest as v1.

**B is to confirm v2** before the list is built.
| v2 sha256 | `baecef3d2c7e0ba680a73ef41c135501d566ef0efc87ba080a2c325912c002b1` |
