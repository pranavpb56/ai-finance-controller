"""
Scoring against ground truth.

Two numbers matter and they are NOT the same thing:
  - match_rate:       % of bank transactions the engine reached a decision on
                       (matched OR correctly identified as an exception)
  - correctness_rate: % of the engine's MATCHED decisions that were actually
                       right, checked against ground_truth.json

A tool that "matches" 100% but is wrong half the time is worse than one that
matches 80% and flags the rest honestly - this file is what stops us from
cherry-picking.
"""

def score(match_results, ground_truth):
    total = len(match_results)
    resolved_correct = 0
    resolved_wrong = 0
    correctly_flagged_exception = 0
    incorrectly_flagged_exception = 0  # engine said "no match" but a match existed
    duplicate_flags_that_were_real_duplicates = 0

    per_scenario = {}

    for r in match_results:
        truth = ground_truth[r.bank_id]
        scenario = truth["scenario"]
        per_scenario.setdefault(scenario, {"total": 0, "correct": 0})
        per_scenario[scenario]["total"] += 1

        true_ids = set(truth["ledger_ids"])
        predicted_ids = set(r.ledger_ids)
        is_true_exception = len(true_ids) == 0

        if r.status in ("matched_exact", "matched_fuzzy", "matched_partial"):
            if predicted_ids == true_ids:
                resolved_correct += 1
                per_scenario[scenario]["correct"] += 1
            else:
                resolved_wrong += 1
        elif r.status == "flagged_duplicate":
            if scenario == "duplicate_entry":
                duplicate_flags_that_were_real_duplicates += 1
                per_scenario[scenario]["correct"] += 1
            elif scenario in ("clean_exact", "date_drift", "amount_rounding", "reference_typo"):
                # a real single match existed but the engine got confused - counts as wrong
                resolved_wrong += 1
            else:
                per_scenario[scenario]["correct"] += 1
        elif r.status == "unresolved":
            if is_true_exception:
                correctly_flagged_exception += 1
                per_scenario[scenario]["correct"] += 1
            else:
                incorrectly_flagged_exception += 1

    matched_count = resolved_correct + resolved_wrong
    exception_count = total - matched_count

    return {
        "total_transactions": total,
        "matched_count": matched_count,
        "match_rate_pct": round(100 * matched_count / total, 1),
        "match_correctness_pct": round(100 * resolved_correct / matched_count, 1) if matched_count else 0.0,
        "resolved_correct": resolved_correct,
        "resolved_wrong": resolved_wrong,
        "correctly_flagged_exceptions": correctly_flagged_exception,
        "missed_matches_flagged_as_exception": incorrectly_flagged_exception,
        "real_duplicates_caught": duplicate_flags_that_were_real_duplicates,
        "overall_accuracy_pct": round(
            100 * (resolved_correct + correctly_flagged_exception + duplicate_flags_that_were_real_duplicates) / total, 1
        ),
        "per_scenario_breakdown": {
            k: {"total": v["total"], "correct": v["correct"],
                "accuracy_pct": round(100 * v["correct"] / v["total"], 1) if v["total"] else 0.0}
            for k, v in per_scenario.items()
        },
    }
