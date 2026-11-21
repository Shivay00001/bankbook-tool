# Bankbook Tool

Built by [VisionQuantech](https://visionquantech.com) — AI agents, apps & tools for small businesses.

Bank transactions ledger (deposits/withdrawals) with a running balance and a cleared/uncleared flag per entry, so you can reconcile against the bank statement.

## Run

```bash
python3 app.py            # http://localhost:8000
PORT=9001 python3 app.py  # custom port
```

Stdlib only. No keys, no sign-in, nothing uploaded. Local JSON storage under `data/`.

## Tests

```bash
python3 test_sim.py    # engine tests, no server
python3 test_live.py   # live-server HTTP tests
```

## Rules

- Book balance = opening + deposits - withdrawals (all entries).
- Cleared balance = opening + cleared deposits - cleared withdrawals — this is what the bank statement should show.
- Reconciliation identity: book balance + uncleared withdrawals - uncleared deposits = cleared balance (plain arithmetic, verified in tests).
- Mark an entry cleared only when it appears on the bank statement.