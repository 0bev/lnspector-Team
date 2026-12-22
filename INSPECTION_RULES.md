# 3EN INSPECT — Inspection & Privacy Rules

## Authorization and consent
- Run an inspection only on the device owner's own device or with the device owner's explicit authorization.
- The client displays the inspection scope and privacy terms before scanning. The person must actively accept and then explicitly start the scan.
- The client displays progress and does not hide its operation.
- No screenshot, webcam, microphone, keylogging, remote-control, or background capture is performed.

## FiveM / GTA V inspection scope
- Inspect metadata for running processes, then report only processes related to FiveM/GTA V or processes with a maintained indicator match.
- Inspect bounded, known FiveM / CitizenFX / GTA V installation and configuration locations.
- Analyze selected CitizenFX logs and resource/configuration text locally. Retain only matching indicator labels, file metadata, and line numbers; never upload source text or complete log contents.
- Inspect selected executable/plugin files locally for SHA-256 hashes, Authenticode signature status, and known static indicators. Binary strings and API names are heuristic signals only and can occur in legitimate software.
- Never inspect game memory, protected anti-cheat memory, browser history, chats, photos, passwords, personal documents, Windows Prefetch, Defender history, USB history, Recycle Bin contents, or unrelated personal folders.
- Do not collect network destinations or traffic, and do not execute, modify, quarantine, or delete inspected files.
- Keep scan budgets bounded by file count, file size, total bytes, and elapsed time.

## Evidence and review
- Every match is a lead for human review, not proof of cheating.
- Reports should distinguish process-name matches, file/path matches, log/resource matches, signature status, and binary string matches.
- Explain evidence source, confidence, and limitations. A high triage score is not a final accusation.
- Unknown, renamed, encrypted, memory-only, newly released, or otherwise unobservable tools may not be detected. False positives are possible.
- A reviewer must make the final classification after examining context and corroborating evidence.

## Security
- Inspection session codes are one-time, time-limited, and reserved before local scanning begins.
- Only authorized Inspect staff may view reports; permissions are enforced server-side.
- Never expose session codes, OAuth secrets, passwords, or webhook secrets in logs or reports.
- Keep HTTPS enabled and store the database on persistent storage configured by the service owner.
