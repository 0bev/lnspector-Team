# 3EN INSPECT — Inspection & Privacy Rules

## Authorization and consent
- Run an inspection only on your own device or when the device owner has authorized it.
- Show the inspection scope before scanning. The person being inspected must actively accept before the scan starts.
- Do not capture or transmit desktop screenshots in this version. A future screenshot feature must use a separate, explicit opt-in, show a visible capture notice, provide a preview, and require confirmation before transmission.
- Never capture or transmit screenshots in the background or without the device owner's knowledge.

## FiveM / GTA V inspection scope
- Limit checks to running process metadata and targeted FiveM / GTA V installation files, selected CitizenFX logs, and game resource/configuration files.
- Check recognized cheat-menu identifiers and behavior-related indicators, including Salient and Tayaran, alongside other maintained indicators.
- Analyze selected text locally. Retain only the minimum matching evidence needed for review, such as the file name, matched indicator, and relevant line number.
- Do not inspect unrelated personal folders, browser history, chats, photos, passwords, personal documents, USB history, Windows Defender history, Prefetch, or general personal activity history.
- Do not modify, delete, or execute inspected files. Do not upload full file contents.

## Reporting and evidence
- Send only the limited inspection report to the configured inspection service.
- Treat names, strings, and behavioral markers as leads for human review, not automatic proof of cheating.
- Show the evidence source and confidence/limitations where available. Avoid claiming that every cheat can be detected.
- Renamed, memory-only, encrypted, newly released, or otherwise unobservable tools may not be detected. False positives are possible.

## Security and transparency
- Do not hide the inspection process, disguise data collection, or bypass consent.
- Do not collect credentials, private communications, or unrelated personal data.
- Keep report access restricted to authorized reviewers and follow the service's retention policy.
