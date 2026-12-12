# Scope and features
An incident responder gives a client an exported VPN log. A single edited timestamp could change the incident timeline. How can the recipient check the file and see who handled it without sending its contents to a third-party registry?

EvidenceVault streams up to 10 MiB through FastAPI to compute SHA-256. The responder keeps the file. Compellio Registry v0.0.9 receives canonical JSON containing a UUID, filename, size, digest, timestamp and custodian. Its local Anvil deployment handles the proof operation. SQLite keeps the returned TAR reference, checksum, version and local audit.

In our live test the original matched. Changing 14:32 to 14:33 changed the digest while the Registry record still matched. A transfer created version 2. Historical reads recovered Ana at version 1 and Ben at version 2. The downloadable JSON report separates file comparison from record verification and flags the absence of an independent chain check.

# Market potential
The initial buyer is the incident-response lead at a small managed security provider. Teams can already exchange hashes by email, log handoffs in tickets or purchase a forensic evidence suite. A hash sent alongside an attachment can be replaced with it. Ticket histories may be editable and a full suite may exceed a small team's needs.

Pilot with two analysts and synthetic exports over ten handoffs. First measure the existing ticket workflow. Then register each export, have the recipient verify it and record the transfer. Compare median review time, missing handoff fields, detection of seeded edits and time to reconstruct custody. These are proposed measurements. No customer adoption or savings are claimed.

# Innovation and impact
Separate the changing custody record from the stable file fingerprint. A reviewer can identify a changed file even when Registry metadata is healthy, or see an unavailable Registry even when local bytes match. This distinction helps reviewers decide when to quarantine an export and when to investigate service availability.

This is a local proof of concept. Names are self-asserted, metadata is visible to the Registry and the audit database is mutable. Adoption requires identity controls, privacy review, independent proof validation, resilient storage and recovery after uncertain writes. A valid digest cannot establish that the original collection was truthful.
