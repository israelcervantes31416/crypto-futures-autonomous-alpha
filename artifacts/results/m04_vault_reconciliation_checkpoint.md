# M04 canonical-vault reconciliation checkpoint

- Canonical repo/vault: `C:\Users\israe\Desktop\crypto-futures-autonomous-alpha`;
  Obsidian vault id `d9259a688e9cf941` is the locally open registry entry.
- `PROJECT_STATE.md` is the single durable authority. `AGENTS.md` and `CLAUDE.md`
  route directly to it and the active M03/M04 missions.
- The only new-project state found in `C:\Users\israe\Desktop\Trading` was
  `01_KNOWLEDGE/PROJECTS/crypto-futures-autonomous-alpha/PROJECT_STATE.md`, source
  SHA-256 `ef1faf4839e2557c50d5559d860fbdcc41422a8249c8de7e7168fc0787fe25c4`.
  Durable content was merged here; the old ignored local note is now a
  non-authoritative migration pointer, SHA-256
  `83d28db2769054e30d0b07c7c01781fabd292006fc1846a55fecdb804adc87c7`.
- The Trading Git repository remains clean on `main`; the migrated note is local
  and excluded there, so no legacy repository pollution or PR was created.
- `.obsidian/` exists only in the canonical root, is ignored and has no tracked
  files. The superseded M04 is preserved with an invalidation notice rather than
  acting as a second mission.
- No datasets, ledgers, JSON results or code were copied into Obsidian notes.
  External data remains routed by checksummed manifests.

Result: one canonical authority, no ambiguous duplicate state, compact restart
route, and Research OS tests protecting vault id, active missions and Git ignore.
