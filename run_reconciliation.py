"""
End-to-end run: ingest -> match -> agent reasons on exceptions -> score -> report.

Usage:
    python3 run_reconciliation.py

Writes report.json (consumed by frontend/dashboard.html) and prints a
summary to stdout. Timing is measured to report throughput, since the
buildathon bar explicitly asks for it, not just an accuracy number.
"""
import csv
import json
import time

from engine.matcher import reconcile
from engine.agent import reason_about_exception
from engine.metrics import score


def load_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def main():
    t0 = time.time()

    bank_rows = load_csv("data/bank_statement.csv")
    ledger_rows = load_csv("data/internal_ledger.csv")
    with open("data/ground_truth.json") as f:
        ground_truth = json.load(f)

    t_loaded = time.time()

    match_results = reconcile(bank_rows, ledger_rows)

    t_matched = time.time()

    bank_by_id = {r["bank_id"]: r for r in bank_rows}
    ledger_by_id = {r["ledger_id"]: r for r in ledger_rows}
    for r in ledger_rows:
        r["amount"] = float(r["amount"])
    for r in bank_rows:
        r["amount"] = float(r["amount"])

    exceptions = []
    for r in match_results:
        if r.status in ("unresolved", "flagged_duplicate"):
            bank_row = bank_by_id[r.bank_id]
            near_misses = [ledger_by_id[lid] for lid in r.ledger_ids if lid in ledger_by_id]
            reasoning = reason_about_exception(bank_row, near_misses, r.status)
            exceptions.append({
                "bank_id": r.bank_id,
                "status": r.status,
                "matcher_note": r.reason,
                "bank_transaction": bank_row,
                "candidates_considered": near_misses,
                "agent_category": reasoning["category"],
                "agent_explanation": reasoning["explanation"],
                "agent_confidence": reasoning.get("confidence", "unknown"),
            })

    t_reasoned = time.time()

    metrics = score(match_results, ground_truth)

    matches_table = []
    for r in match_results:
        matches_table.append({
            "bank_id": r.bank_id,
            "status": r.status,
            "ledger_ids": r.ledger_ids,
            "score": r.score,
            "reason": r.reason,
            "bank_amount": bank_by_id[r.bank_id]["amount"],
            "bank_counterparty": bank_by_id[r.bank_id]["counterparty"],
            "bank_date": bank_by_id[r.bank_id]["date"],
        })

    report = {
        "metrics": metrics,
        "throughput": {
            "total_records": len(bank_rows) + len(ledger_rows),
            "load_seconds": round(t_loaded - t0, 4),
            "match_seconds": round(t_matched - t_loaded, 4),
            "agent_reasoning_seconds": round(t_reasoned - t_matched, 4),
            "total_seconds": round(t_reasoned - t0, 4),
            "records_per_second": round((len(bank_rows) + len(ledger_rows)) / max(t_reasoned - t0, 1e-6), 1),
        },
        "matches": matches_table,
        "exceptions": exceptions,
    }

    with open("report.json", "w") as f:
        json.dump(report, f, indent=2)

    print(json.dumps(metrics, indent=2))
    print(json.dumps(report["throughput"], indent=2))
    print(f"\n{len(exceptions)} exceptions reasoned about, report.json written.")


if __name__ == "__main__":
    main()
