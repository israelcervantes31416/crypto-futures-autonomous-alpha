---
id: evaluation-selection-2025
type: evaluation
status: consumed-no-pass-lineage-closed
updated: 2026-08-01
sources:
  - user-authority-correction-2026-08-01
  - artifacts/freezes/m03_lineage_007_selection_2025_freeze.json
  - artifacts/results/m05_selection_2025_provenance_correction.md
  - artifacts/authorizations/m03_lineage_007_selection_2025_authorization.md
  - artifacts/results/m03_lineage_007_selection_2025.json
  - artifacts/freezes/m03_lineage_007_selection_2025_consumed.json
---

# Selection 2025

## Estado autoritativo

`CONSUMED_NO_PASS_LINEAGE_CLOSED`. Después de la corrección histórica descrita
abajo, el usuario emitió una autorización nueva e inequívoca para una única
apertura exacta. Codex la ejecutó una sola vez bajo el freeze `5d591fa4…`, sin
cambiar candidato, código, pesos, costes, floors, seeds o configuración. Véase
D-017 en [[Decisions]].

## Auditoría de procedencia

La revisión focal previa de Git, filenames, manifests, índices y hashes encontró:

- ningún runner de apertura Lineage-007, resultado o manifest de consumo;
- ningún archivo 2025 del scope congelado COIN-M/spot/funding en el almacén del
  proyecto;
- manifests DEVELOPMENT con límite superior `2025-01-01` exclusivo y
  `sealed_holdout_acquired=false`;
- solo datos USDM 2025 presentes en un almacén legado, ajenos a símbolos,
  fuentes y contrato del freeze;
- freeze reconstruido sin cambios, SHA-256
  `5d591fa4835bdf944ee495b1fea377c3f928dba167b077bd5c8afc0a10406433`.

No se abrieron arrays durante aquella auditoría. Ese hecho sigue siendo cierto y
explica la secuencia de autoridad; no contradice la autorización posterior.

## Apertura y resultado real

- opening commit `1696c097…`; autorización `5501acbc…`;
- manifest del scope adquirido `78ce7b42…`, con 3,213 coincidencias exactas
  archive/API en funding;
- resultado `230ee092…`: baseline +$1,170, adverse +$930;
- floors fallidos: 2/4 trimestres positivos, ETH 42/90 días activos y XRP
  71.07%/60% de concentración;
- registro de consumo `5e7a44ec…`; TEST/CONFIRMATION `SEALED_UNOPENED`.

[[Lineage 007 - Funding Hysteresis]] no está promovida y quedó cerrada. No
reabrir ni retunear contra 2025. Síntesis: [[artifacts/results/m03_lineage_007_selection_2025_checkpoint|selection checkpoint]].
Relacionados: [[Splits and Gates]], [[Open Questions]], [[Decisions]].
