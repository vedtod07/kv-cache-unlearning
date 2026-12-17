# Annotation amendment: step 3.2 (17 Dec 2026)

**Agreed by 0x-vedant (A) and vedtod07 (B) on 17 Dec 2026**, after the first passes and before any review list exists. In the messages this is B's proposal plus A's seven additions; B accepted all seven. Nobody has joined any label to a model or condition.

**What it replaces.** The freeze record's annotation policy says "every label confirmed by a human". RUN_PLAN step 3.2 says the same. Both stay as frozen, and this amendment is reported in the paper as a deviation.

## Passes (AI first passes; all are first-pass labels, none is final)

| Pass | Who ran it | Model and tool | Order | Hash commitment |
|---|---|---|---|---|
| 1 | A | `claude-opus-5-5`, tool-less `claude -p` | queue order, 50-row chunks | `first-pass/FIRST_PASS.md` |
| 2 | B | `claude-opus-5-5`, Claude Code 2.1.347 subagents (tools available; transcripts audited) | the same chunks as pass 1 | `first-pass/SECOND_PASS_B.md` |
| 3 | B | **a non-Claude model:** OpenAI `gpt-6.3-astra` through `codex exec` (Codex CLI `0.167.0-alpha.3.2`, ChatGPT sign-in, no API key), reasoning effort high, default temperature (not settable); tool-free answers enforced by audit (see below) | its own seeded order: seed 20261218, shuffled within each batch, batch 1 first, 50 rows per call | to be committed before any label file is exchanged |

**Pass 3 setup** (runner `first-pass/astra_pass.py`; hashes at the end of this document):
- the same system prompt text (`system_prompt.md`, `0dac64d3…`), passed as Codex's base instructions and checked in every call (exact, or differing only in surrounding whitespace, which Codex trims);
- the same user message, per-row fields (`build_rows`) and output checks (`check`) as `first_pass.py`, copied unchanged;
- a fresh Codex home holding only a new sign-in file, an empty home folder, and an empty working folder outside any git repo, so no user config, skills, memories, rules or `AGENTS.md` load;
- shell, code mode, plugins, apps, web search, browser, computer use, image tools, multi-agent, hooks and the other optional tools switched off; read-only sandbox;
- one pinned copy of the Codex binaries for the whole pass (version and exe sha256 recorded per run);
- Codex's output goes only to files; the runner prints counts, statuses and hashes, never labels;
- up to 3 attempts per chunk, then failed chunks rerun once with the same command; a chunk that fails both runs stops the pass. Nothing is edited by hand;
- every attempt kept: the event stream, stderr, the last message, a copy of the Codex session file with account and user identifiers removed, and a record of what Codex sent (`sent.json`); `audit.json` counts accepted chunks by model and rejected attempts by reason.

An attempt is **rejected** if Codex exits non-zero or times out; any event is not the model's message or reasoning (a command, file change, search, MCP or tool call; the one exception is Codex's fixed code-mode notice, below); the base instructions are not our prompt; Codex declares any tool; Codex sends a developer message other than the two in the probe record; the session file does not show `gpt-6.3-astra`; or the reply fails `check()`.

**Disclosures:**
- **Passes 1 and 2 are not independent.** They used the same model, the same prompt and identical chunks in identical order, so their errors may correlate. Their agreement is reported as AI–AI consistency, not as accuracy.
- **Pass 2's orchestration.** The session that started the pass-2 subagents had the repo clone, the public run data and GitHub access. It passed the subagents only file paths.
- **Pass 3's harness.** Codex is an agent harness and cannot be made fully tool-less. Besides our prompt and the rows, Codex sent two fixed developer messages of its own (multi-agent role text, 2,160 and 271 characters; quoted in full in `first-pass/astra_probe_record_2026-12-17.json`). In the probe, Codex declared no tools; every accepted call is checked for the same. Tool-free answering is enforced by the audit, not by tools being absent, as in pass 2.
- **Pass 3's code-mode notice.** With code mode switched off, Codex itself emits one `error` item in the event stream before each turn: "Code Mode is unavailable because code-mode host is disabled. Code mode will fail closed; enable `features.code_mode_host` and install `codex-code-mode-host`." (157 characters, sha256 `098e801e…`). It is not a model event and does not appear in the session file. The runner accepts an `error` item only if it is exactly this notice, and counts it (`accepted_notices`); any other error rejects the attempt. Probe event stream (JSON Lines, stored as `.txt` so the run registry does not treat it as a GPU run): `first-pass/astra_probe_events_2026-12-17.txt`.
- **Pass 3's aborted start.** On 17 Dec at 17:28 IST, B started batch 1 with runner v2 in `C:\astra_pass3_run`. The first three attempts (chunks `a1_c000`–`a1_c002`, attempt 1 each) failed because Codex could not reach OpenAI (`turn.failed`; no model message, no reply file), and B stopped the run after about a minute. The rows of those three chunks were sent to Codex but never answered; no labels exist from that start. The folder is kept unchanged as a record. Pass 3 is run from the beginning with runner v3 in a new folder (`C:\astra_pass3_run2`), so the two-run rule counts only that folder's runs.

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

B confirmed v2 on 17 Dec 2026.
**v2 sha256:** `baecef3d2c7e0ba680a73ef41c135501d566ef0efc87ba080a2c325912c002b1`

## Pass 3 runner version

- **v1** was B's (`167ebc5a28c9cc7a9d980b0ee93464fa64a9bf34d4a0bd2fcdf02d4f3fe22aea`; an earlier draft `973251da…` was never received). Tested by A with a fake Codex: it works, but a Codex timeout escaped the retry loop (the chunk failed with no record of the attempt), and declared tools or extra developer messages were recorded but not rejected.
- **v2**, by A, changes only that:
  - a timeout is a rejected attempt with reason `codex_timeout`, and its output is kept;
  - an attempt is rejected if Codex declares any tool or sends a developer message other than the probe's two;
  - `--merge` records the runner, Codex version and exe hashes of all runs, stops if any differs between runs, and counts kept files that contain a sign-in identifier or the home path (by value, not by key name).
  - On the same fake inputs v2 gives the same `labels.csv` as v1.
- **Probe record** (B, 17 Dec, dummy prompt, no study data): sha256 `0b52f2c113e61506205768fc82217756e0bc89d17ba3a6547594a667237f0e48`.

- **v2 sha256:** `9e6c343029e0397232d4cccf4d9a94a937b53ba573d4641afe937c124f5b932b`. B confirmed it on Windows, but real calls showed the code-mode notice, which v2 rejected as a non-message event on every call.
- **v3**, by B, changes only that: an `error` item whose message is exactly the notice (sha256 pinned) is accepted and counted in `audit.json` (`accepted_notices`); any other `error` item still rejects. The `codex exec` command is unchanged. A re-ran the fake tests: the same `labels.csv` as v1 and v2, the notice accepted on all 43 chunks, and a different error, a command or a declared tool still rejected. Diff: `first-pass/astra_pass_v2_to_v3.diff`.
- **Probe event stream** (B, 17 Dec, dummy prompt, no study data): sha256 `c88560a23c1b12bdb9f922b353d422704f952c84f2a3eebd1877472837ae9c63`.

**Pass 3 runs with v3.**
**Runner v3 sha256:** `71f136cb724325946d25dd4e01d4c524f1608f275428627fc4db39902237b7c4`
