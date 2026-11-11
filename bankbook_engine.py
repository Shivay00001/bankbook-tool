#!/usr/bin/env python3
"""Bankbook Tool — free-ai-apps #24.

Bank transactions ledger (deposits/withdrawals) with a running
balance and a cleared/uncleared reconciliation flag per entry.
Reconciliation identity used (no invented rule — plain arithmetic):
  book balance + uncleared withdrawals - uncleared deposits
  = cleared balance = the balance the bank statement should show.
"""
import datetime

MAX_ENTRIES = 500


def _num(value, field, minimum=None):
    try:
        n = float(value)
    except (TypeError, ValueError):
        raise ValueError("%s must be a number" % field)
    if n != n or n in (float("inf"), float("-inf")):
        raise ValueError("%s must be a finite number" % field)
    if minimum is not None and n < minimum:
        raise ValueError("%s must be >= %s" % (field, minimum))
    return n


def _parse_date(value, field):
    if not isinstance(value, str):
        raise ValueError("%s must be a YYYY-MM-DD date string" % field)
    try:
        return datetime.date.fromisoformat(value.strip())
    except ValueError:
        raise ValueError("%s must be a valid YYYY-MM-DD date" % field)


def parse_inputs(payload):
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")
    opening = _num(payload.get("opening_balance"), "opening_balance")
    entries = payload.get("entries")
    if not isinstance(entries, list):
        raise ValueError("entries must be a list of {date, type, amount, particulars, cleared}")
    if len(entries) > MAX_ENTRIES:
        raise ValueError("entries limited to %d per bankbook" % MAX_ENTRIES)
    parsed = []
    for i, e in enumerate(entries):
        if not isinstance(e, dict):
            raise ValueError("entries[%d] must be an object" % i)
        etype = str(e.get("type", "")).strip().lower()
        if etype not in ("deposit", "withdrawal"):
            raise ValueError("entries[%d].type must be 'deposit' or 'withdrawal'" % i)
        cleared = e.get("cleared", False)
        if not isinstance(cleared, bool):
            raise ValueError("entries[%d].cleared must be true or false" % i)
        parsed.append({
            "date": _parse_date(e.get("date"), "entries[%d].date" % i),
            "type": etype,
            "amount": _num(e.get("amount"), "entries[%d].amount" % i, minimum=0),
            "particulars": str(e.get("particulars", "") or "").strip()[:200],
            "cleared": cleared,
            "_order": i,
        })
    parsed.sort(key=lambda x: (x["date"], x["_order"]))
    return {"opening_balance": opening, "entries": parsed}


def build(inp):
    opening = inp["opening_balance"]
    book = opening
    cleared_bal = opening
    total_deposits = 0.0
    total_withdrawals = 0.0
    uncleared_dep = 0.0
    uncleared_wd = 0.0
    rows = []
    for e in inp["entries"]:
        if e["type"] == "deposit":
            book += e["amount"]
            total_deposits += e["amount"]
            if e["cleared"]:
                cleared_bal += e["amount"]
            else:
                uncleared_dep += e["amount"]
        else:
            book -= e["amount"]
            total_withdrawals += e["amount"]
            if e["cleared"]:
                cleared_bal -= e["amount"]
            else:
                uncleared_wd += e["amount"]
        book = round(book, 2)
        cleared_bal = round(cleared_bal, 2)
        rows.append({
            "date": e["date"].isoformat(),
            "particulars": e["particulars"],
            "type": e["type"],
            "deposit": round(e["amount"], 2) if e["type"] == "deposit" else None,
            "withdrawal": round(e["amount"], 2) if e["type"] == "withdrawal" else None,
            "cleared": e["cleared"],
            "balance": book,
        })
    closing = round(book, 2)
    expected_bank = round(cleared_bal, 2)
    reconciled = abs(closing + uncleared_wd - uncleared_dep - expected_bank) < 0.01
    return {
        "title": "Bankbook — book Rs %s, cleared (bank) Rs %s (%d entries)"
                 % (_inr(closing), _inr(expected_bank), len(rows)),
        "inputs": {"opening_balance": opening, "entry_count": len(rows)},
        "opening_balance": round(opening, 2),
        "total_deposits": round(total_deposits, 2),
        "total_withdrawals": round(total_withdrawals, 2),
        "book_balance": closing,
        "cleared_balance": expected_bank,
        "uncleared_deposits": round(uncleared_dep, 2),
        "uncleared_withdrawals": round(uncleared_wd, 2),
        "uncleared_count": sum(1 for r in rows if not r["cleared"]),
        "reconciliation_check": reconciled,
        "entries": rows,
        "breakdown": [
            "Opening balance: Rs %s" % _inr(opening),
            "Total deposits: Rs %s" % _inr(total_deposits),
            "Total withdrawals: Rs %s" % _inr(total_withdrawals),
            "Book balance (all entries): Rs %s" % _inr(closing),
            "Cleared balance (bank should show): Rs %s" % _inr(expected_bank),
            "Uncleared deposits: Rs %s; uncleared withdrawals: Rs %s"
            % (_inr(uncleared_dep), _inr(uncleared_wd)),
            "Check: book + uncleared withdrawals - uncleared deposits = cleared: %s"
            % ("OK" if reconciled else "MISMATCH"),
        ],
        "footnotes": [
            "Mark an entry cleared only when it appears on the bank statement.",
            "Cleared balance is what the bank statement should show; the difference from the book balance is exactly the uncleared items.",
            "This is a bookkeeping aid, not a bank statement — verify against the actual statement.",
        ],
    }


def _inr(n):
    return "{:,.2f}".format(n)


def export_text(result, fmt):
    lines = [("# " if fmt == "md" else "") + result["title"], ""]
    for b in result["breakdown"]:
        lines.append(("- " if fmt == "md" else "") + b)
    lines.append("")
    lines.append("Date | Particulars | Deposit | Withdrawal | Cleared | Balance")
    for r in result["entries"]:
        lines.append("%s | %s | %s | %s | %s | %s" % (
            r["date"], r["particulars"] or "-",
            _inr(r["deposit"]) if r["deposit"] is not None else "-",
            _inr(r["withdrawal"]) if r["withdrawal"] is not None else "-",
            "yes" if r["cleared"] else "no", _inr(r["balance"])))
    lines.append("")
    for f in result["footnotes"]:
        lines.append(("- " if fmt == "md" else "") + f)
    return "\n".join(lines) + "\n"
