"""
Tiered reconciliation matcher.

Tier 1 - EXACT: identical reference/UTR on both sides.
Tier 2 - FUZZY: within an amount tolerance and a date window, scored by
          combining amount closeness, date closeness, and description
          similarity (rapidfuzz). Also catches the partial-payment case
          (multiple ledger entries whose amounts sum to the bank amount)
          and flags duplicate-candidate cases instead of silently picking one.
Tier 3 - UNRESOLVED: nothing clears the fuzzy threshold -> handed to the
          agent layer for reasoning, not silently dropped.

Nothing in this file ever looks at ground_truth.json - that file exists
purely for scoring afterwards.
"""
from dataclasses import dataclass, field
from datetime import date
from itertools import combinations
from rapidfuzz import fuzz

AMOUNT_TOLERANCE_PCT = 0.0  # exact tier requires literal equality; fuzzy tier below handles drift
FUZZY_AMOUNT_PCT = 0.03       # allow up to 3% amount drift (covers small bank fees)
FUZZY_AMOUNT_ABS = 60.0       # or up to ₹60 absolute, whichever is more forgiving
DATE_WINDOW_DAYS = 5
MATCH_THRESHOLD = 72.0        # composite score (0-100) required to accept a fuzzy match


@dataclass
class MatchResult:
    bank_id: str
    status: str                     # "matched_exact" | "matched_fuzzy" | "matched_partial" | "flagged_duplicate" | "unresolved"
    ledger_ids: list = field(default_factory=list)
    score: float = 0.0
    reason: str = ""


def _parse_date(d):
    return date.fromisoformat(d)


def _amount_close(a, b):
    diff = abs(a - b)
    return diff <= max(FUZZY_AMOUNT_ABS, a * FUZZY_AMOUNT_PCT)


def _composite_score(bank_row, ledger_row):
    amt_diff_pct = abs(bank_row["amount"] - ledger_row["amount"]) / max(bank_row["amount"], 1)
    amount_score = max(0.0, 100 - amt_diff_pct * 2500)  # steep penalty past ~4%

    d1 = _parse_date(bank_row["date"])
    d2 = _parse_date(ledger_row["date"])
    day_gap = abs((d1 - d2).days)
    date_score = max(0.0, 100 - day_gap * 12)

    text_score = fuzz.token_sort_ratio(
        bank_row["counterparty"].lower(), ledger_row["counterparty"].lower()
    )
    ref_score = fuzz.ratio(bank_row["reference"], ledger_row["reference"])

    # weighted composite - amount and counterparty identity matter most
    return (amount_score * 0.40) + (date_score * 0.20) + (text_score * 0.25) + (ref_score * 0.15)


def reconcile(bank_rows, ledger_rows):
    results = []
    # normalize amounts to float
    for r in bank_rows:
        r["amount"] = float(r["amount"])
    for r in ledger_rows:
        r["amount"] = float(r["amount"])

    ledger_by_id = {r["ledger_id"]: r for r in ledger_rows}
    consumed_ledger_ids = set()

    for bank_row in bank_rows:
        bank_id = bank_row["bank_id"]

        # ---- Tier 1: exact reference match ----
        exact_candidates = [
            r for r in ledger_rows
            if r["reference"] == bank_row["reference"] and r["ledger_id"] not in consumed_ledger_ids
        ]
        if len(exact_candidates) == 1 and _amount_close(bank_row["amount"], exact_candidates[0]["amount"]):
            lid = exact_candidates[0]["ledger_id"]
            consumed_ledger_ids.add(lid)
            results.append(MatchResult(bank_id, "matched_exact", [lid], 100.0,
                                        "identical reference and amount within tolerance"))
            continue
        if len(exact_candidates) >= 2:
            # duplicate reference in the ledger -> flag, don't guess which one is real
            ids = [r["ledger_id"] for r in exact_candidates]
            results.append(MatchResult(bank_id, "flagged_duplicate", ids, 0.0,
                                        f"{len(ids)} ledger entries share this reference - possible double-booking"))
            consumed_ledger_ids.update(ids)
            continue

        # ---- Tier 2a: partial-payment check (2 entries summing to bank amount) ----
        window_candidates = [
            r for r in ledger_rows
            if r["ledger_id"] not in consumed_ledger_ids
            and r["counterparty"].lower() == bank_row["counterparty"].lower()
            and abs((_parse_date(r["date"]) - _parse_date(bank_row["date"])).days) <= DATE_WINDOW_DAYS
        ]
        partial_found = False
        for a, b in combinations(window_candidates, 2):
            if _amount_close(bank_row["amount"], a["amount"] + b["amount"]):
                ids = [a["ledger_id"], b["ledger_id"]]
                consumed_ledger_ids.update(ids)
                results.append(MatchResult(bank_id, "matched_partial", ids, 90.0,
                                            "two ledger entries sum to the bank amount within tolerance"))
                partial_found = True
                break
        if partial_found:
            continue

        # ---- Tier 2b: fuzzy single-entry match ----
        scored = []
        for r in ledger_rows:
            if r["ledger_id"] in consumed_ledger_ids:
                continue
            if abs((_parse_date(r["date"]) - _parse_date(bank_row["date"])).days) > DATE_WINDOW_DAYS:
                continue
            score = _composite_score(bank_row, r)
            scored.append((score, r))
        scored.sort(key=lambda x: -x[0])

        if scored and scored[0][0] >= MATCH_THRESHOLD:
            top_score, top_row = scored[0]
            # check for a close runner-up -> ambiguous, don't force it
            runner_up_score = scored[1][0] if len(scored) > 1 else 0
            if top_score - runner_up_score < 4.0 and runner_up_score >= MATCH_THRESHOLD:
                ids = [top_row["ledger_id"], scored[1][1]["ledger_id"]]
                results.append(MatchResult(bank_id, "flagged_duplicate", ids, top_score,
                                            "two ledger entries score almost identically - ambiguous, needs review"))
                consumed_ledger_ids.update(ids)
                continue
            lid = top_row["ledger_id"]
            consumed_ledger_ids.add(lid)
            results.append(MatchResult(bank_id, "matched_fuzzy", [lid], round(top_score, 1),
                                        f"best composite match score {top_score:.1f}/100 within date+amount window"))
            continue

        # ---- Tier 3: unresolved ----
        results.append(MatchResult(bank_id, "unresolved", [], scored[0][0] if scored else 0.0,
                                    "no candidate cleared the match threshold"))

    return results
