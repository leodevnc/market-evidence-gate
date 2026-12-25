# Market Evidence Gate

A dependency-free Python CLI for deciding whether a read-only market-data tool has usable evidence for a node and delivery time as of a specified cutoff. The newest row in a database is not necessarily what an operator could have seen at the time: a revision can be published before a cutoff but arrive afterward.

## Run

Requires Python 3.11 or newer. From the repository root:

```sh
python3 evidence_gate.py example.json
python3 -m unittest -v
```

Expected CLI output:

```json
{"evidence_id": "eligible", "price_usd_per_mwh": "42.50", "rejected": {"late": "not_yet_available", "old": "stale"}, "status": "selected"}
```

The gate matches the node and delivery, excludes evidence received after the cutoff, rejects evidence older than the freshness limit measured from publication, then chooses the newest eligible publication. Both cutoffs are inclusive. It returns explicit rejection reasons, abstains when nothing qualifies, and rejects ambiguous eligible publication times rather than selecting by input order. The example's USD 90.00 revision was published in time but arrived one minute too late.

## CLI result contract

Exit 0 emits one JSON object. A `selected` result includes an evidence ID and a
decimal price string; an `abstain` result omits both. Invalid input exits 2 with
a diagnostic on stderr and no result on stdout. JSON booleans are not prices;
numeric zero and decimal strings are valid.

Using the supplied synthetic rows and changing only `as_of`:

| UTC cutoff on 2027-01-01 | Result |
| --- | --- |
| 18:00:59 | Select `eligible`, `42.50` |
| 18:01:00 | Select `late`, `90.00` (received exactly at cutoff) |
| 18:29:00 | Select `late`, `90.00` (exactly 30 minutes old) |
| 18:29:01 | Abstain (all evidence stale) |

Run those boundary cases end to end with `python3 -m unittest -v test_cli`.

## Limits

This is a deterministic tool contract with synthetic evidence, not a live market feed, model evaluation, or trading system. It trusts the supplied UTC publication and receipt timestamps, selects for one node and delivery at a time, and does not verify upstream records or choose between multiple authoritative sources. A single freshness limit is a policy choice, not proof that a value is accurate.

## License

The original project code is licensed under the [MIT License](LICENSE). The included fixtures are synthetic; third-party market data is not licensed by this project.
