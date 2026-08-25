"""
Synthetic data generator for the Bank <-> Ledger reconciliation loop.

Produces:
  - bank_statement.csv   (what the bank says happened)
  - internal_ledger.csv  (what the company's books say happened)
  - ground_truth.json    (the TRUE mapping — used only for scoring, never
                           fed to the matching engine, so accuracy numbers
                           are honest rather than cherry-picked)

Design: every bank transaction is one of these scenario types, injected
deliberately so the engine has to earn its match rate:

  clean_exact       - reference number identical on both sides, same day, same amount
  date_drift        - settlement lands 1-4 days after the bank date, same amount
  amount_rounding   - ledger amount differs by a small paisa/bank-fee delta
  reference_typo    - UTR/reference has a single-character typo on the ledger side
  partial_payment   - invoice settled across TWO ledger entries that sum to the bank amount
  duplicate_entry   - the SAME bank transaction has two competing ledger entries
                       (a real bookkeeping error — should be flagged, not silently matched)
  missing_counterpart - a genuine unmatched item (bank charge, interest credit,
                       reversal) with NO ledger entry at all — the correct
                       answer here is "no match", not a forced one
"""
import csv
import json
import random
from datetime import date, timedelta

random.seed(42)

MERCHANTS = [
    "Krishna Traders", "Bluewave Textiles", "Orbit Logistics Pvt Ltd", "Sanghvi Foods",
    "Nimbus Cloud Services", "Ashoka Hardware", "Vertex Components", "Deccan Agro Exports",
    "Pinnacle Fintech Solutions", "Ganga Retail Chain", "Skyline Constructions",
    "Meridian Consulting", "Aravind Pharma Distributors", "Copper Leaf Interiors",
    "Titan Freight Carriers", "Suryodaya Dairy Ltd", "Zenith Auto Parts",
    "Lotus Garments", "Highland Coffee Traders", "Rapid Print Solutions",
]

NARRATIONS = [
    "NEFT PAYMENT RECEIVED", "IMPS TRANSFER", "RTGS SETTLEMENT", "UPI COLLECTION",
    "CHEQUE CLEARING", "ACH CREDIT", "ONLINE PAYMENT GATEWAY SETTLEMENT",
]

START_DATE = date(2026, 7, 1)


def rand_date(offset_days_range=(0, 45)):
    return START_DATE + timedelta(days=random.randint(*offset_days_range))


def make_ref(i):
    return f"UTR{2607000000 + i}"


def typo_ref(ref):
    """Flip one digit to simulate a manual-entry typo."""
    pos = random.randint(3, len(ref) - 1)
    chars = list(ref)
    chars[pos] = random.choice([c for c in "0123456789" if c != chars[pos]])
    return "".join(chars)


def money(base):
    return round(base, 2)


def generate():
    bank_rows = []
    ledger_rows = []
    ground_truth = {}  # bank_id -> {"ledger_ids": [...], "scenario": str, "note": str}

    bank_id_counter = 1
    ledger_id_counter = 1

    scenario_plan = (
        ["clean_exact"] * 22
        + ["date_drift"] * 8
        + ["amount_rounding"] * 6
        + ["reference_typo"] * 6
        + ["partial_payment"] * 5
        + ["duplicate_entry"] * 4
        + ["missing_counterpart"] * 6
    )
    random.shuffle(scenario_plan)

    for scenario in scenario_plan:
        bank_id = f"BNK{bank_id_counter:04d}"
        bank_id_counter += 1
        merchant = random.choice(MERCHANTS)
        bank_date = rand_date()
        amount = money(random.uniform(4500, 380000))
        ref = make_ref(bank_id_counter)
        narration = f"{random.choice(NARRATIONS)} {merchant.upper()}"

        bank_rows.append({
            "bank_id": bank_id,
            "date": bank_date.isoformat(),
            "amount": amount,
            "reference": ref,
            "narration": narration,
            "counterparty": merchant,
        })

        if scenario == "clean_exact":
            ledger_id = f"LED{ledger_id_counter:04d}"
            ledger_id_counter += 1
            ledger_rows.append({
                "ledger_id": ledger_id, "date": bank_date.isoformat(), "amount": amount,
                "reference": ref, "description": f"Settlement - {merchant}", "counterparty": merchant,
            })
            ground_truth[bank_id] = {"ledger_ids": [ledger_id], "scenario": scenario,
                                      "note": "identical reference, date, amount"}

        elif scenario == "date_drift":
            ledger_id = f"LED{ledger_id_counter:04d}"
            ledger_id_counter += 1
            drift = random.randint(1, 4)
            ledger_rows.append({
                "ledger_id": ledger_id, "date": (bank_date - timedelta(days=drift)).isoformat(),
                "amount": amount, "reference": ref, "description": f"Invoice booked - {merchant}",
                "counterparty": merchant,
            })
            ground_truth[bank_id] = {"ledger_ids": [ledger_id], "scenario": scenario,
                                      "note": f"ledger booked {drift}d before bank settlement"}

        elif scenario == "amount_rounding":
            ledger_id = f"LED{ledger_id_counter:04d}"
            ledger_id_counter += 1
            fee = money(random.uniform(2, 45))
            ledger_rows.append({
                "ledger_id": ledger_id, "date": bank_date.isoformat(), "amount": money(amount + fee),
                "reference": ref, "description": f"Gross invoice - {merchant} (bank fee deducted)",
                "counterparty": merchant,
            })
            ground_truth[bank_id] = {"ledger_ids": [ledger_id], "scenario": scenario,
                                      "note": f"bank fee of {fee} explains the {fee} delta"}

        elif scenario == "reference_typo":
            ledger_id = f"LED{ledger_id_counter:04d}"
            ledger_id_counter += 1
            ledger_rows.append({
                "ledger_id": ledger_id, "date": bank_date.isoformat(), "amount": amount,
                "reference": typo_ref(ref), "description": f"Settlement - {merchant}",
                "counterparty": merchant,
            })
            ground_truth[bank_id] = {"ledger_ids": [ledger_id], "scenario": scenario,
                                      "note": "reference has a single manual-entry typo"}

        elif scenario == "partial_payment":
            split1 = money(amount * random.uniform(0.35, 0.65))
            split2 = money(amount - split1)
            lid1 = f"LED{ledger_id_counter:04d}"; ledger_id_counter += 1
            lid2 = f"LED{ledger_id_counter:04d}"; ledger_id_counter += 1
            ledger_rows.append({
                "ledger_id": lid1, "date": bank_date.isoformat(), "amount": split1,
                "reference": ref + "-A", "description": f"Partial settlement 1/2 - {merchant}",
                "counterparty": merchant,
            })
            ledger_rows.append({
                "ledger_id": lid2, "date": bank_date.isoformat(), "amount": split2,
                "reference": ref + "-B", "description": f"Partial settlement 2/2 - {merchant}",
                "counterparty": merchant,
            })
            ground_truth[bank_id] = {"ledger_ids": [lid1, lid2], "scenario": scenario,
                                      "note": "invoice settled across two ledger entries that sum to bank amount"}

        elif scenario == "duplicate_entry":
            lid1 = f"LED{ledger_id_counter:04d}"; ledger_id_counter += 1
            lid2 = f"LED{ledger_id_counter:04d}"; ledger_id_counter += 1
            ledger_rows.append({
                "ledger_id": lid1, "date": bank_date.isoformat(), "amount": amount,
                "reference": ref, "description": f"Settlement - {merchant}", "counterparty": merchant,
            })
            ledger_rows.append({
                "ledger_id": lid2, "date": bank_date.isoformat(), "amount": amount,
                "reference": ref, "description": f"Settlement - {merchant} (re-entered)",
                "counterparty": merchant,
            })
            ground_truth[bank_id] = {"ledger_ids": [lid1, lid2], "scenario": scenario,
                                      "note": "same transaction booked twice in the ledger - bookkeeping error"}

        elif scenario == "missing_counterpart":
            ground_truth[bank_id] = {"ledger_ids": [], "scenario": scenario,
                                      "note": "genuine unmatched item - e.g. bank charge / interest / reversal, no ledger entry exists"}

    # ---- Stress-test additions: these are what stop the numbers being a cherry-pick ----

    # 1) Orphan ledger noise: legitimate entries (manual journal adjustments,
    #    accruals, provisions) that were never meant to match any bank txn.
    #    A naive matcher can get fooled into stealing one of these for a
    #    genuine "missing_counterpart" bank transaction.
    for _ in range(8):
        merchant = random.choice(MERCHANTS)
        ledger_id = f"LED{ledger_id_counter:04d}"
        ledger_id_counter += 1
        ledger_rows.append({
            "ledger_id": ledger_id, "date": rand_date().isoformat(),
            "amount": money(random.uniform(3000, 60000)),
            "reference": f"JNL{random.randint(1000,9999)}",
            "description": f"Manual journal adjustment - {merchant}",
            "counterparty": merchant,
        })

    # 2) Same-merchant collisions: two bank transactions to the SAME merchant,
    #    close in date, where the internal reference does NOT line up with
    #    the bank reference (common in practice - internal booking refs
    #    differ from bank UTRs). Exact-match tier is deliberately defeated
    #    here, forcing the fuzzy composite scorer to discriminate purely on
    #    amount + date + counterparty. Half the pairs have well-separated
    #    amounts (should resolve cleanly); half have amounts within ~4% of
    #    each other (a genuinely hard case - honest to expect some misses).
    for i in range(6):
        merchant = random.choice(MERCHANTS)
        base_date = rand_date()
        hard_mode = i % 2 == 0
        base_amount = money(random.uniform(20000, 300000))
        amt_a = base_amount
        amt_b = money(base_amount * (1 + random.uniform(0.01, 0.035))) if hard_mode \
            else money(base_amount * (1 + random.uniform(0.25, 0.6)))
        for amount, offset in ((amt_a, 0), (amt_b, random.randint(0, 2))):
            bank_id = f"BNK{bank_id_counter:04d}"
            bank_id_counter += 1
            d = base_date + timedelta(days=offset)
            bank_ref = make_ref(bank_id_counter)
            bank_rows.append({
                "bank_id": bank_id, "date": d.isoformat(), "amount": amount,
                "reference": bank_ref, "narration": f"{random.choice(NARRATIONS)} {merchant.upper()}",
                "counterparty": merchant,
            })
            ledger_id = f"LED{ledger_id_counter:04d}"
            ledger_id_counter += 1
            internal_ref = f"INV{random.randint(10000, 99999)}"  # deliberately does NOT match bank_ref
            ledger_rows.append({
                "ledger_id": ledger_id, "date": d.isoformat(), "amount": amount,
                "reference": internal_ref, "description": f"Settlement - {merchant}", "counterparty": merchant,
            })
            tag = "same_merchant_collision_hard" if hard_mode else "same_merchant_collision"
            ground_truth[bank_id] = {"ledger_ids": [ledger_id], "scenario": tag,
                                      "note": "same merchant, close dates, references intentionally don't line up - "
                                              + ("amounts within ~3% of each other, genuinely hard" if hard_mode
                                                 else "amounts well separated, should resolve on amount")}

    random.shuffle(bank_rows)
    random.shuffle(ledger_rows)

    with open("data/bank_statement.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["bank_id", "date", "amount", "reference", "narration", "counterparty"])
        w.writeheader()
        w.writerows(bank_rows)

    with open("data/internal_ledger.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["ledger_id", "date", "amount", "reference", "description", "counterparty"])
        w.writeheader()
        w.writerows(ledger_rows)

    with open("data/ground_truth.json", "w") as f:
        json.dump(ground_truth, f, indent=2)

    print(f"Generated {len(bank_rows)} bank transactions, {len(ledger_rows)} ledger entries.")
    print(f"Scenario mix: { {s: scenario_plan.count(s) for s in set(scenario_plan)} }")


if __name__ == "__main__":
    generate()
