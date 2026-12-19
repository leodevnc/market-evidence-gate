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

## Limits

This is a deterministic tool contract with synthetic evidence, not a live market feed, model evaluation, or trading system. It trusts the supplied UTC publication and receipt timestamps, selects for one node and delivery at a time, and does not verify upstream records or choose between multiple authoritative sources. A single freshness limit is a policy choice, not proof that a value is accurate.
