# Buyer Gate: accepted-delivery evidence rehearsal

Review-only fictional local harness. A matching final order store cannot establish whether a customer-facing effect was accepted once. Run with Python 3, standard library only, no credentials, network access, actual messages, payment, or live integrations:

```sh
python3 -I examples/cutover-delivery-evidence/run.py
python3 -m unittest discover -s tests -p test_cutover_delivery_evidence.py -v
```

The harness creates separate temporary SQLite ledgers for job attempts and simulated accepted effects. It models an acknowledgement lost after a committed accepted effect, then reopens the same local storage for retries and a logically delayed replay. It compares observed accepted counts against explicitly declared expected (order ID, message type) keys, independently of the attempt status. A controlled duplicate/missing pair can preserve the aggregate acceptance count and still fail. The test suite also drives 24 concurrent fictional attempts from two workflows into the same local database.

Expected outcomes: normal, lost acknowledgment/replay, and failure-before-accept followed by retry pass this fixture check; accepted duplicate, missing confirmation, unexpected message type, and balanced duplicate/missing hold. Review all keys, including the distinct order and distinct message type. All final order rows are intentionally identical.

This is a single-host SQLite simulation, not an implementation or proof of remote endpoint idempotency, a real delayed scheduler, actual email/message delivery, independent provenance, or a production cutover recommendation. In a real environment, an accepted-side-effect ledger must come from the authorized destination; confirm stable business keys, transaction boundaries, independent collection, retention windows, and unresolved unknown outcomes. Do not supply customer records or credentials to this example. A pass proves only the behavior of the local fixture, not release approval, payment, SLA, or revenue.
