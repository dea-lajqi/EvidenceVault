# BlockJump 2026 · Challenge 3 · ED Team

## Submission links

- [x] [Report](report.pdf) · Two pages of four allowed. Exported from the [official v1.2 template](report.docx) with all three sections, team roles and a submission-form contact reference. The PDF links to the PR branch and recording.
- [x] [Code](https://github.com/dea-lajqi/EvidenceVault/tree/feature/evidencevault-poc) · Use the implementation branch while PR #1 is open. Keep this branch available while the report links to it.
- [x] [Running demo](../demo/walkthrough.mp4) · Captioned Chromium recording, 71.52 seconds of 120 allowed. It shows the live app with synthetic data and a local Compellio deployment.
- [ ] Resolve reviewer access for **oic2026-compellio**. GitHub returned permission **none** on 12 December. See [submission links and manual steps](SUBMISSION.md).
- [ ] Enter the team details and three links in the official submission form by **13 December 2026, 23:59 CET**. This repository update does not submit the form.

## Scope and functionality · 70%

Linux validation used Docker, Compellio Registry v0.0.9 and local Anvil. See the [run instructions](../README.md).

| Recording | What reviewers can check | Evidence |
| --- | --- | --- |
| 0–20 s | Register a VPN log with POST and receive TAR version 1 | [Backend](../backend/app.py) streams SHA-256, serializes writes in one process, sends RFC 8785 metadata and checks the response before local persistence. |
| 20–44 s | Check the original, then the edited copy, and download JSON | [Live API test](../tests/test_api.py) and [Chromium test](../tests/browser.py) passed. Both 46-byte samples matched Registry metadata. Only the original matched the saved file digest. |
| 44–62 s | Transfer custody via PUT and read both versions | The live API test retrieved the original payload at version 1 and Ben at version 2. It also rejected same-owner and stale transfers. |
| 62 s onward | Inspect four local audit entries | Chromium checked the entry count. SQLite history is editable and separate from TAR version history. |

The TypeScript/Vite build passed. All five pytest cases passed with LIVE=1. One exercised the live Registry and simulated an outage using a closed port. The other four covered upload limits and three mocked registration failures. The separate live Chromium run passed, including the JSON download and mobile viewport width check. Regression checks initially exposed stale results after transfer and an undetected local checksum change. After fixes, Chromium confirmed pending checks on version 2 with the version 1 report still available. The live API test confirmed that altering the temporary SQLite checksum prevents a Registry match and blocks transfer.

**Independent on-chain verification and Windows execution remain unverified.** The Getting Started guide describes comparing the canonical payload digest with the contract’s getChecksum(version). EvidenceVault checks the Registry response only. It does not authenticate custodians. Use synthetic files only.

## Plan to adoption · 30%

Report sections 2 and 3 identify the analyst, buyer, alternatives, outreach channel and proposed pilot. The comparison uses seeded edits, false alarms, missing custody fields and review time. These are proposed measures. No pilot results, customer commitments or commercial savings are claimed.
