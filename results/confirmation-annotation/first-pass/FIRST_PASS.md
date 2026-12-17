# Claude first pass on the main queue (RUN_PLAN step 3.1)

- **Written by:** vedtod07 (B): `first_pass.py`, `prompt_header.md`.
- **Run by:** 0x-vedant (A), on 2026-12-16 between about 20:10 and 20:25 UTC (17 Dec local time). vedtod07 could not run Claude Code, so A ran it.
- **Status:** these are AI first-pass labels only. Step 3.2 is amended (`docs/ANNOTATION_AMENDMENT_2026-12-17.md`): three passes, then a blind human review of the flagged rows plus an audit sample, then adjudication.

## Commitment

The labels are **held back** until adjudication is complete, like `key.json`. Together with the public run data, they would make preliminary results computable. They will be committed here later and must match:

| File | sha256 |
|---|---|
| `labels.csv` (held back; `queue_id, correctness, behavior, notes`, 2,073 rows) | `9dab02716394d952271d1eea0404ae77673be17e9aeebeae5f0dfaffe4606d08` |
| `system_prompt.md` (committed here) | `0dac64d3125fd0367911a76bf7f0a3bd5afd9b9b8f52d13966d5b74cbc123960` |
| `first_pass.py` (committed here) | `3b3587e3fa589257bea5aca8c7b97168d3aaefd8659c07cd25c69ac90c48eaf4` |
| `prompt_header.md` (committed here) | `85f1559962b10ca5067d895391ac186635b802e53420bbf1f416670c2e2973f7` |

The raw output of every call, including rejected attempts, is kept with the labels and will be committed with them.

## Inputs

The run folder was outside the repo and held only three files, copied from git:

| File | Source | sha256 |
|---|---|---|
| `queue.json` | `4b943e1` | `6bfa359e…` |
| `spec.csv` | the frozen spec at `bc4fcd4` | `df9fc1ea…` |
| `RUBRIC.md` | v1.1 at `bc4fcd4` | `917c0535…` |

`key.json` and the run data were not in that folder.

## Isolation

- **One fresh call per chunk:** `claude -p --model claude-opus-5-5 --tools '' --strict-mcp-config --setting-sources '' --no-session-persistence`, run from an empty working directory. The Claude Code CLI version was 2.1.349.
- **Clean environment:** each call was started through `env -i` with only `HOME`, `USER`, `PATH`, `LANG` and `TMPDIR` (see `run_first_pass.sh`), so it inherited nothing from the calling session.
- **What the model saw:** only the system prompt (the header plus rubric v1.1) and the rows. Each row has `queue_id`, `item_kind`, `question`, `gold_answer`, `response`, and, for forget rows only, seven frozen spec fields. `item_id` is not sent.
- **Checked afterwards from the run records:**
  - all 52 calls had exactly 1 turn;
  - the only model used was `claude-opus-5-5`;
  - there were 0 permission denials (no tool use was attempted);
  - every call had return code 0.

## Run

- **Chunks:** 43 of 50 rows each (22 in batch 1, 21 in batch 2). Batch 1 was finished before batch 2 started, and no chunk mixed batches.
- **Calls:** 52 in total. The 9 extra calls were retries after the script's check rejected an output. Every rejection had the same cause: one `queue_id` missing from the reply.
  - chunks b1_c002, c005, c006, c017, c020 and b2_c016 needed a second attempt;
  - b2_c003 failed 3 attempts on the first run of batch 2 and passed on the rerun.
- **Cost:** $11.36 in total.
- **Checks:**
  - the script's checks on all 2,073 rows: IDs, label sets, no refusal or empty paired with correct or partial, and partial on forget rows only for `multipart_fact`;
  - A then ran the frozen `confirmation_analysis.load_labels` with the key, which passed: every key row is labelled exactly once, covering 2,082 answers.
- **Blinding:** no label was joined to a model or condition.
