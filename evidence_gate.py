"""Deterministic point-in-time selector for read-only market evidence."""
import argparse
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path


def utc(value):
    if not isinstance(value, str) or not value.endswith("Z"):
        raise ValueError("timestamps must be UTC strings ending with Z")
    return datetime.fromisoformat(value)


def evaluate(case):
    cutoff, delivery = utc(case["as_of"]), utc(case["delivery"])
    age = case["max_age_minutes"]
    if type(age) is not int or not 0 <= age <= 1440:
        raise ValueError("max_age_minutes must be an integer from 0 to 1440")
    expected_node = case["node"]
    reasons, usable, ids, vintages = {}, [], set(), set()
    for row in case["evidence"]:
        ident = row["id"]
        if not isinstance(ident, str) or not ident or ident in ids:
            raise ValueError("evidence IDs must be unique nonempty strings")
        ids.add(ident)
        published, received = utc(row["published_at"]), utc(row["received_at"])
        if received < published:
            raise ValueError("received_at cannot precede published_at")
        row_delivery = utc(row["delivery"])
        raw_price = row["price_usd_per_mwh"]
        if isinstance(raw_price, bool):
            raise ValueError("price cannot be a boolean")
        value = Decimal(raw_price)
        if not value.is_finite():
            raise ValueError("price must be finite")
        if row["node"] != expected_node or row_delivery != delivery:
            reasons[ident] = "wrong_target"
        elif received > cutoff:
            reasons[ident] = "not_yet_available"
        elif cutoff - published > timedelta(minutes=age):
            reasons[ident] = "stale"
        else:
            if published in vintages:
                raise ValueError("ambiguous eligible publication timestamps")
            vintages.add(published)
            usable.append((published, ident, value))
    if not usable:
        return {"status": "abstain", "rejected": reasons}
    _, chosen, value = max(usable)
    for _, ident, _ in usable:
        if ident != chosen:
            reasons[ident] = "superseded"
    return {
        "status": "selected",
        "evidence_id": chosen,
        "price_usd_per_mwh": str(value),
        "rejected": reasons,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    args = parser.parse_args()
    try:
        result = evaluate(json.loads(args.case.read_text(encoding="utf-8"), parse_float=Decimal))
    except (OSError, ValueError, TypeError, KeyError, InvalidOperation) as exc:
        parser.exit(2, f"invalid input: {exc}\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
