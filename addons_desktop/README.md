3EN ADDONS TEAM — Windows Manager

A Windows desktop companion for the 3EN ADDONS Studio.

What it does:
- Opens the existing 3EN ADDONS Studio in the default browser. Discord login and the server-side ADDONS role check remain authoritative.
- Validates a FiveM resource ZIP before installation.
- Requires a fxmanifest.lua and rejects unsafe archive paths, symbolic links, encrypted ZIPs, and oversized packages.
- Installs into a folder the user explicitly selects.
- Creates a ZIP backup before replacing an existing resource.

Important:
The current website Studio exports configuration/source packs, not ready-to-install FiveM resources (resource_ready: false). The desktop installer intentionally rejects those packs until a compatible FiveM resource with fxmanifest.lua is created. It does not patch GTA V binaries, inject into the game, alter process memory, or bypass anti-cheat.

Build: GitHub Actions workflow .github/workflows/build-addons-desktop.yml
