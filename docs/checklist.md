# Submission evidence

| Criterion | Evidence | Status |
| --- | --- | --- |
| Scope and functionality (70%) | Compellio v0.0.9 POST, latest GET, PUT and historical GET against Docker Anvil | Passed on Linux in tests/test_api.py with LIVE=1 |
| Integrity and custody | SHA-256, changed timestamp, rejected duplicate and stale transfers, history, audit, report and unavailable endpoint | Passed in live workflow, outage simulated via closed port |
| Defensive handling | Empty and oversize uploads, connection error and two malformed responses | Passed offline, Registry failures mocked |
| Dashboard | Chromium registration, comparisons, download, transfer, both historical reads, audit and mobile width | Passed in tests/browser.py against live backend |
| Adoption potential (30%) | Buyer, ticket comparison, pilot measures, barriers and risks in report.md | Proposal only, no customer validation |
| Submission | One-page PDF draft and captioned 70-second MP4 using synthetic test screenshots | Official template, guide and competition brief unavailable for compliance review |

Independent on-chain confirmation, production controls and cross-platform execution remain unverified. No competition score is assumed. The official repository README, Compose, controller, model and running Swagger were used for the API contract.
