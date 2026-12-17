# Third pass on the main queue (B, OpenAI Astra): hash commitment

Recorded by 0x-vedant (A) on 2026-12-17, at vedtod07's request, **before any label file was exchanged**. Neither side has seen another pass's labels; B reports not having opened the labels of this pass or of B's Claude pass. Everything below is *as reported by vedtod07*; A has not yet inspected the files.

| File | sha256 |
|---|---|
| `labels.csv` (held back; 2,073 rows plus header) | `48273acdc1ac9204dc9a0d310d2dbf01cbc8eadd75b8a5bfd6819dee3ea50d5f` |
| `audit.json` | `267e0a28e80fa65e8b59982ada3bf4acfe8c3d3c53b38c6d5f4783282a73f55f` |

- **Runner:** `astra_pass.py` v3 (`71f136cb…`, this folder), run in `C:\astra_pass3_run2` (the aborted v2 start in `C:\astra_pass3_run` is kept unchanged; see the amendment).
- **Model and harness:** `gpt-6.3-astra`, `codex-cli 0.167.0-alpha.3.2`, one pinned exe (sha256 `4f91ae86895ff124760d70ed1630e2354ca874765c9bb61ae524b600327efc17`), reasoning effort high, default temperature.
- **Order:** seed 20261218, batch 1 then batch 2, 50 rows per call; `--merge` checked every chunk against the seeded order.

## audit.json (as reported)

| Field | Value |
|---|---|
| chunks | 43 |
| accepted model | `gpt-6.3-astra`: 43 |
| accepted on attempt | 1: 39; 2: 4 |
| accepted in run | 1: 42; 2: 1 |
| accepted items | `agent_message`: 43 |
| accepted with declared tools | 0 |
| other developer messages | only the two pinned ones (`7069a9f0…`, `6ded806e…`), 43 each |
| accepted notices | 43 (one per accepted chunk) |
| rejected attempts | 7: `non_message_event` 6, `codex_timeout` 1 |
| runs | batch 1 run 1: 22 chunks; batch 1 run 2: 1 chunk; batch 2 run 1: 21 chunks |
| runner / Codex version / exe | one value each (above) |
| identifier hits | 0 |

## Rejections (all network-related, as reported)

- **`non_message_event` (6):** Codex added an `error` item "Falling back from WebSockets to HTTPS transport…" after WebSocket idle timeouts or connection resets: a1_c005 run 1 attempts 1–3, a1_c008, a1_c017 and a2_c018 attempt 1. a1_c005 was accepted on attempt 1 of the one allowed rerun (batch 1 run 2); the others on attempt 2.
- **`codex_timeout` (1):** a2_c011 attempt 1 (no reply in 1,800 s); accepted on attempt 2.
- **Disclosure:** in the 6 `non_message_event` attempts the model still returned a complete reply. Under the committed v3 rule these attempts were rejected because the transport error is not the single allowed notice, and their replies were discarded; those chunks' labels come only from later accepted attempts. The rejection depended on the network, not on the reply's content. The discarded replies are kept in `raw/` with their `reject.json` files.

`labels.csv`, `audit.json`, the run logs and `raw/` are to be committed after adjudication, and the files must match these hashes.
