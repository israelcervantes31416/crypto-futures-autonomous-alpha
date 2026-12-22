---
id: precursor-provenance
type: provenance
status: archived-canonical
updated: 2026-12-22
sources:
  - ../ARCHIVE_MANIFEST.md
  - artifacts/branch_provenance.json
  - artifacts/preflight/b33_recoverability.json
---

# Provenance

## Git archaeology

At GLOBAL-01 entry, `main` was `9cf763e` and `mission-12/adaptive-challenger` was `a955415`, with
77 commits unique to the latter. Those commits contain G009–G026, the direct forced-flow campaign,
the system-level 10x correction and shared-data migration. No other local branch held unique work.

Material correction commits inspected directly:

- `b17d278`: first G002 run classified broken rather than negative and NaN verdicts refused.
- `9fbc714`: G021B timestamp-unit run voided and corrected, with invalid evidence preserved.
- `c192c65`: local 10x hurdle corrected to a system/portfolio frontier.
- `3fb82ef`: reusable downloads migrated behind `TRADING_DATA_ROOT` without changing science.

The B33 recoverability audit reports all material dependencies resolved: 13/13 bundle files, 7/7
external authorities, 10/10 panels, 12/12 candidate identities and two source hashes matched. Its
legacy replay outputs are identity/provenance evidence, not profitability authority; the independent
causal replay and immutable gates govern the terminal NO_PASS.

## Forward evidence

The working ledger was verified read-only before archive: 40 entries and SHA-256
`8ef6319310710e2d07f29e2a9b40157997314d82bd7b808948f1acd2707b7565`. It was not rewritten or
published because its newer lines contain exact account metadata. The remote archive therefore
contains only the last already-committed compliant prefix.

## External canonical re-audit

The audit files named here belong to the maintainer's private workspace and are not distributed.
Their material findings are recorded in the pages linked below.

`GlobalKnowledge/20_CROSS_REPO_AUDITS/Repo_02_Crypto_Futures_Autonomous_Alpha/AUDITORIA_02_CRYPTO_FUTURES_AUTONOMOUS_ALPHA_CANONICA.md`
(AF-0015, 2026-08-29) independently re-verified the forensic findings referenced in
[[ENGINEERING_LINEAGE]] and [[ECONOMIC_LINEAGE]] and recorded the material data correction now in
[[DATA_ASSETS]]: the G021B 33-market corpus no longer resolves under `TRADING_DATA_ROOT`. It
supersedes `20_CROSS_REPO_AUDITS/Legacy_Versions/AUDITORIA_02_CRYPTO_FUTURES_AUTONOMOUS_ALPHA.md`
(2026-08-27), which remains preserved for provenance.

## Authority order

Archive pages and final `PROJECT_STATE.md` define current interpretation. Contracts, freezes, code,
result artifacts and Git define primary evidence. Historical mission prose and pre-correction
results remain append-only provenance and cannot supersede later adjudication.
