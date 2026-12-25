# Aseri Global — shared Control OS foundation

Review-only research prototype for Agent Economy OS 2047 and Aseri Systems. Not a third commercial project, not a deployed operating system, and not a new payment service.

- `systems.json`: 48-system architecture inventory. One offline prototype; the other 47 are concepts, not implementations.
- `control.mjs`: deterministic, read-only report builder with a strict two-project input schema.
- `control.test.mjs`: 18 synthetic checks; run `node control.test.mjs` from this directory.

## Input contract

`buildControlReport(input)` accepts schema `aseri-control-input/1`, a date `asOf` (YYYY-MM-DD), `dataMode` (synthetic or operator_reported), and exactly two keys in `projects`: agent-economy-os and aseri-systems. Each project contains indexedPages, discoveredNotIndexedPages, savedKeywordCandidates, search (start, end, impressions, clicks, queryTop10Count), commerce (verifiedPaidOrders, receivedRevenueCents), and releaseGate. Counts are nonnegative safe integers or null (unknown). Dates are ISO calendar dates; gate is open, closed, unknown or not_applicable (only for Aseri Systems when applicable). No arbitrary fields. Use aggregate, nonconfidential data only. No credentials, personal records or customer artifacts.

Use a single Search Console property, time window, search type and filter set for each project's search metrics. Count a distinct query once only if it has at least one impression and its query-level average position is in the top 10. Use null for withheld or unavailable query data. Keep external tracker counts separate. Missing query rows are insufficient to establish zero qualifying queries. Neither a page's average position nor a rank for a single day establishes a top-10 query for a period.

Output preserves separate project metrics and proposes review priorities. It does not fetch or independently validate source data. Candidate words are not measured rankings; free trials are not paid orders. A closed gate is not permission. All external-action, spend, deployment and payment permissions remain false.

## Build order

Reuse existing components and workflows first. Growth/SEO and Revenue reporting follow when measured inputs are available. Trust, testing and automation components should integrate with existing Buyer Gate and repository checks, not duplicate them. Finance, payment and production capabilities stay conceptual until legal and release clearance. Any new system needs a validated use case, tests, owner and evidence before being called implemented.

No automatic scheduling, network, external outreach, infrastructure change, deployment or spending. #98 remains authoritative for the existing release process. No merging this review branch without authorization.
