# EvidenceVault
This is a cybersecurity proof of concept using the Compellio Registry API to verify digital evidence integrity, detect tampering, and maintain a traceable chain of custody.

ED Team · BlockJump Kosovo 2026 · Challenge 3

[72-second captioned demo](demo/walkthrough.mp4) · [BlockJump report](docs/report.pdf) · [Validation checklist](docs/checklist.md) · [Final submission links](docs/SUBMISSION.md)

## Run locally

Use synthetic files only. Install Git, Python 3.12, Node 24 with npm and Docker with Compose 2.24.4 or newer. Start Docker Desktop in Linux container mode on Windows. Run from the checkout root on the implementation branch or after merge. Internet access is needed for first install. No live wallet or API token is required.

Linux or macOS with Bash

```bash
bash infra/install.sh
python3 infra/start.py
LIVE=1 .venv/bin/python -m pytest -q
.venv/bin/python -m uvicorn backend.app:app
```

Windows PowerShell (execution unverified)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe infra/start.py
$env:LIVE = "1"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn backend.app:app
```

Open http://127.0.0.1:8000 for the dashboard or /docs for FastAPI. For frontend development run `npm --prefix frontend run dev` separately. Vite proxies /api to FastAPI. Rebuild and restart FastAPI to serve changes on port 8000. Use a single worker. Set REGISTRY_URL or VAULT_DB in the process environment to override defaults shown in .env.example.

With the app running, execute `.venv/bin/python tests/browser.py` on Linux with /usr/bin/chromium. Else set CHROMIUM to the installed Chrome or Chromium executable. For example in PowerShell use `$env:CHROMIUM = "C:\Program Files\Google\Chrome\Application\chrome.exe"` then `.\.venv\Scripts\python.exe tests/browser.py`. The browser test adds a visible synthetic record. LIVE=1 pytest uses temporary SQLite storage and leaves a test TAR in Compellio. Omit LIVE for offline tests.

Stop FastAPI with Ctrl+C. Stop Docker with `docker compose -f infra/upstream/docker-compose.yml -f infra/compose.yaml stop`. Preserve both Docker volumes and vault.sqlite together. Run infra/start.py again before restarting FastAPI.

## Suggested two-minute live presentation

1. 0–25s. Show the timestamp in demo/original.txt. Register it under Ana. Point out the returned TAR and pending file check.
2. 25–50s. Verify original.txt. Compare file and Registry outcomes. Independent chain validation remains unchecked.
3. 50–75s. Verify demo/modified.txt. The timestamp differs by one minute. Download the report and compare both SHA-256 values.
4. 75–105s. Under Custody transfer the original to Ben for independent review. Retrieve v1 and v2 to compare owners.
5. 105–120s. Open Local audit. Explain that attempts stay local and custody updates create TAR versions. Verify again after transfer to check the new version.

## Trust and implementation

[Compellio v0.0.9](https://github.com/compellio/DCAP.Web/tree/v0.0.9) supplies the Compose project, public test account and Anvil. The override hides RPC, keeps the Registry on loopback and excludes internal Docker traffic from HTTP proxies. Never fund the test account or use it on a public chain. Swagger is at http://127.0.0.1:8080/swagger. No optional explorer is needed.

The API streams binary uploads, rejects empty or oversized files, sanitizes names and discards content after hashing. It sends RFC 8785 bytes because upstream hashes the supplied JSON representation. POST /api/v1/TAR and PUT /api/v1/TAR/{id} must return 201, matching metadata, checksum and expected version. GET /api/v1/TAR/{id} reads latest. GET /api/v1/TAR/version/{id}:{number} uses a colon confirmed against the controller and live service despite the Swagger description. Historical payloads are compared against the local transfer sequence. Registry success does not independently establish on-chain confirmation.

Local demo only. No authentication, authorization or independent time source. Anyone with access can act under another name. Filenames and names may appear in logs and Registry storage. The local SQLite audit is editable. The verification endpoint records completed comparisons including Registry errors, excluding rejected uploads. The report reflects the last comparison at its stated version. After transfer, the current version shows pending checks until verified again. A stored checksum mismatch prevents a Registry match and blocks transfer. No signed export or independent blockchain reader. The chain is a resettable test network. Keep all services private.

Use one app instance as sole writer. An in-process lock and latest-record check guard custody transitions. External writes and failures between remote write and local commit are not atomic. After uncertain writes inspect Swagger and Registry data before retrying. A timeout can leave an orphan record. Keep original evidence elsewhere. This prototype neither stores it nor establishes its provenance.
