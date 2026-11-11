#!/usr/bin/env python3
"""Sim tests for bankbook-tool (no server). Run: python3 test_sim.py"""
import sys

import bankbook_engine

PASSED = 0
FAILED = []


def check(name, cond, extra=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append("%s %s" % (name, extra))


def main():
    entries = [
        {"date": "2026-11-01", "type": "deposit", "amount": 5000, "particulars": "Cash deposit", "cleared": True},
        {"date": "2026-11-02", "type": "withdrawal", "amount": 2000, "particulars": "Cheque 101", "cleared": False},
        {"date": "2026-11-03", "type": "deposit", "amount": 1000, "particulars": "UPI", "cleared": False},
    ]
    r = bankbook_engine.build(bankbook_engine.parse_inputs(
        {"opening_balance": 10000, "entries": entries}))
    check("book 14000", r["book_balance"] == 14000, str(r["book_balance"]))
    check("cleared 15000", r["cleared_balance"] == 15000, str(r["cleared_balance"]))
    check("uncleared dep 1000", r["uncleared_deposits"] == 1000)
    check("uncleared wd 2000", r["uncleared_withdrawals"] == 2000)
    check("uncleared count 2", r["uncleared_count"] == 2)
    check("reconciliation identity holds", r["reconciliation_check"] is True)
    check("identity arithmetic", abs(r["book_balance"] + r["uncleared_withdrawals"] - r["uncleared_deposits"] - r["cleared_balance"]) < 0.01)
    check("running balances", [e["balance"] for e in r["entries"]] == [15000, 13000, 14000])
    # all cleared: book == cleared
    r2 = bankbook_engine.build(bankbook_engine.parse_inputs(
        {"opening_balance": 1000, "entries": [
            {"date": "2026-11-01", "type": "deposit", "amount": 500, "particulars": "x", "cleared": True}]}))
    check("all cleared equal", r2["book_balance"] == r2["cleared_balance"] == 1500)
    # cleared defaults to False when omitted
    r3 = bankbook_engine.build(bankbook_engine.parse_inputs(
        {"opening_balance": 0, "entries": [
            {"date": "2026-11-01", "type": "deposit", "amount": 100, "particulars": "x"}]}))
    check("cleared defaults false", r3["uncleared_deposits"] == 100)
    # validation
    for bad, why in [
        ({"opening_balance": 0, "entries": [{"date": "2026-11-01", "type": "receipt", "amount": 1, "cleared": True}]}, "receipt not a bank type"),
        ({"opening_balance": 0, "entries": [{"date": "2026-11-01", "type": "deposit", "amount": 1, "cleared": "yes"}]}, "cleared not bool"),
        ({"opening_balance": 0, "entries": [{"date": "2026-11-01", "type": "deposit", "amount": -1, "cleared": True}]}, "negative amount"),
        ("not a dict", "non-dict payload"),
    ]:
        try:
            bankbook_engine.parse_inputs(bad)
            check("reject: " + why, False, "no ValueError")
        except ValueError:
            check("reject: " + why, True)
    md = bankbook_engine.export_text(r, "md")
    check("export md has cleared", "15,000.00" in md)
    check("export txt flags uncleared", "no" in bankbook_engine.export_text(r, "txt"))
    print("%d passed, %d failed" % (PASSED, len(FAILED)))
    for f in FAILED:
        print("FAIL:", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
