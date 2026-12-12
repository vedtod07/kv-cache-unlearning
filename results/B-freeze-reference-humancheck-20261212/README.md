# B: spec freeze confirmation, exposure declaration, human-check protocol, reference checks (2026-12-12)

| File | What it is |
|---|---|
| `B-spec-freeze-confirmation.json` | B confirms all 80 rows of the combined specification candidate (sha256 `dfc1eac1…35722`) |
| `EXPOSURE_DECLARATION.md` | What B (human) and Claude (B's AI assistant) have seen of A's material |
| `HUMAN_CHECK_PROTOCOL.md` | B reviews the 9 disagreement rows blind. No agreement sample from B |
| `human-check/` | The exact items shown to B (no labels), a key back to the review IDs, and the script that built them |
| `REFERENCE_CHECKS.md` | Checks of non-canonical titles against the pinned TOFU author context, plus the Nile/Amazon source check. Proposals only |
| `tofu-evidence/author-qa-context.json` | Verbatim 20-QA author contexts used as evidence |

B's 9 human labels will be added as `human-check/human-check-B.csv` in a follow-up commit once completed.
