# Review list for step 3.2: hash commitment

> **v1 below is SUPERSEDED by v2 (18 Dec 2026, amendment 2 in `docs/ANNOTATION_AMENDMENT_2026-12-17.md`).** No human label was made on v1. v2 is at the end of this file.

Built by 0x-vedant (A) on 2026-12-17 with `scripts/build_review_list.py` v2 (`baecef3d…`), as set out in `docs/ANNOTATION_AMENDMENT_2026-12-17.md`, **before the reviewer (vedtod07, B) has seen any row of it**. The three files are held back: the reviewer receives only `review_sheet.csv`; `manifest.json` (each row's role and flag reasons) and `summary.json` (which includes per-pass label counts) stay with A until the review is finished, and all three are committed after adjudication. They must match these hashes.

| File | sha256 |
|---|---|
| `review_sheet.csv` (sent to B) | `aca18acc38f956470be156e48fc03403ea4ae212ad066796b060cf565674c0af` |
| `manifest.json` (withheld) | `d933b0aeeaf5f1216a22d3c617abecc7e47fd90e9ec308e2c6823ce14017a6c9` |
| `summary.json` (withheld) | `927d43675df23f1d7584d980894df778e15d0cd6158e9258017a384d692b979a` |

**Inputs:** `queue.json` `6bfa359e…`, frozen spec `df9fc1ea…`, and the three first-pass label files, each matching its earlier commitment:
- pass 1, `9dab0271…` (`first-pass/FIRST_PASS.md`);
- pass 2, `4e6e3fe5…` (`first-pass/SECOND_PASS_B.md`);
- pass 3, `48273acd…` (`first-pass/THIRD_PASS_B.md`).

**Seeds:** audit 20261217, order 20261219.

## Counts

| | |
|---|---|
| queue rows | 2,073 |
| flagged | 1,246 (forget 905, utility 341) |
| audit sample (unflagged) | 100 |
| review sheet | 1,346 (batch 1: 691, then batch 2: 655) |
| final without review (all three passes agree, no flag) | 727 |

## Checks run before committing (counts only; no label, response or role was printed)

- **Pass 2 and pass 3 hashes.** B's zip (`d116367b…`) gives exactly the committed pass-2 and pass-3 `labels.csv` hashes, and the committed pass-3 `audit.json` hash.
- **Pass 3 audit, re-derived from its own files:**
  - 43 chunk files, whose labels are exactly those in `labels.csv`;
  - 3 run records, with one runner hash (`71f136cb…`), one exe hash, the prompt `0dac64d3…`, seed 20261218 and model `gpt-6.3-astra`;
  - 7 reject files (non_message_event 6, codex_timeout 1).
  - The 43 accepted attempts' raw event streams contain only `agent_message` items plus the pinned code-mode notice. Their session records show no declared tools, the instructions matched (whitespace trimmed), the model `gpt-6.3-astra`, and only the two pinned developer messages.
  - No file matches an e-mail address, a home path or an account, user or org ID key.
- **All three label files** pass `confirmation_analysis.load_labels` with the key (2,082 keyed answers each).
- **The sheet** has 1,346 unique rows:
  - batch 1 rows all come before batch 2 rows, and every `batch` matches the queue;
  - `correctness`, `behavior` and `notes` are empty;
  - no column names a role, model, condition, pass, reason or flag.

## v2 (18 Dec 2026): the sheet sent for review

Derived from v1 by `scripts/derive_review_subset.py` (`e22fbdb8…`). The script reads only the v1 sheet (`aca18acc…`) and the v1 manifest (`d933b0ae…`), checks their hashes, and reads no label file. Built **before the reviewer has seen it**, and held back like v1: B receives only `review_sheet.csv`.

| File | sha256 |
|---|---|
| `review_sheet.csv` (sent to B; 595 rows) | `c1c9c94c5a7b9c673fd6129a968480d45ec583e0f5a54780b74216e250d2b496` |
| `manifest.json` (withheld; each row's v2 role and v1 role, flag reasons or agreed label) | `86a6b8151a6d232508aa2c8484c4c1ad978b045dbfb48fbdff9ad23205ccaff8` |
| `summary.json` (withheld; counts by role) | `122b0042078e9a84806f25c83381df0c2fe58dc2af331d322bba09789934c2ae` |

| v2 role | rows | on the sheet |
|---|---|---|
| flagged for a non-note reason | 395 | yes |
| audit (no-flag stratum, seed 20261217) | 100 | yes |
| audit (note-only stratum, seed 20261220) | 100 | yes |
| final: note-only, three passes agree | 751 | no |
| final: no flag, three passes agree | 727 | no |

The sheet has 595 rows: batch 1 has 315, then batch 2 has 280.

**Checks:**
- Built twice, with byte-identical output, which also matched the dry run of 18 Dec.
- The sheet is a strict, order-preserving subset of the v1 sheet: every row is identical to its v1 row, and the label columns are empty.
