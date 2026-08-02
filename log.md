---
id: wiki-log
type: append-only-log
status: active
updated: 2026-08-01
sources:
  - PROJECT_STATE.md
  - artifacts/results
---

# Wiki log

No reescribir entradas históricas; añadir correcciones como nuevas entradas.

## 2026-08-01 — bootstrap retrospectivo

- B24 y B10 VALIDATION quedaron consumidas; sus candidatos cerraron `NO_PASS`.
- [[Lineage 003 - Cross Venue Funding]], [[Lineage 004 - Funding Persistence]] y
  [[Lineage 005 - Linear Carry]] fueron cerradas por falta de robustez u
  operabilidad.
- La bóveda canónica fue reconciliada en esta raíz, ID `d9259a688e9cf941`;
  `Trading` quedó como legado. Véase [[Missions]].

## 2026-08-01 — inverse carry y freeze

- [[Binance Public Data]] completó funding DEVELOPMENT 2021–2024 sin imputación.
- [[Lineage 006 - Inverse Carry]] falló su floor de años positivos, aunque su
  screen de [[Capacity and Execution]] y [[Liquidation Risk]] pasó.
- [[Lineage 007 - Funding Hysteresis]] pasó DEVELOPMENT y falsificación; se creó
  el freeze histórico `5d591fa4…` para una evaluación 2025.

## 2026-08-01 — MISSION-05 activada

- El usuario declaró [[Selection 2025]] cerrada. No existe artefacto local del
  resultado; se registró la brecha sin inferir PASS/NO_PASS.
- Se creó la LLM Wiki mínima: índice, hubs, lineages, mecanismos, riesgos,
  procedencia, preguntas abiertas y schema.
- Se añadió lint determinista para wikilinks, huérfanos, duplicados, frontmatter,
  estado canónico y `.obsidian` fuera de Git.
- Checkpoint autoritativo: [[artifacts/results/m05_llm_wiki_checkpoint|M05 wiki checkpoint]].

## 2026-08-01 — corrección de autoridad de SELECTION 2025

- El usuario aclaró que no ejecutó ni cerró [[Selection 2025]]; la frase usada al
  activar MISSION-05 provenía de un prompt incorrecto generado por ChatGPT, no de
  una acción o decisión humana real. La entrada anterior se conserva como
  historial del error y queda sustituida por esta corrección.
- Una auditoría limitada a Git, nombres de archivos, manifests, índices y hashes
  no encontró adquisición, apertura, resultado ni manifest de consumo del scope
  congelado. Los manifests DEVELOPMENT terminan en `2025-01-01` exclusivo y
  declaran `sealed_holdout_acquired=false`.
- La SELECTION vuelve a su estado correcto:
  `SEALED_UNACQUIRED_AWAITING_AUTHORIZATION`. El freeze `5d591fa4…` permanece
  vigente e idéntico. Evidencia: [[artifacts/results/m05_selection_2025_provenance_correction|corrección de procedencia]].

## 2026-08-01 — stress de fiabilidad Lineage-007

- Codex continuó DEVELOPMENT sin Claude Code; esto no cambia
  `independent_cross_agent_reproduction = PENDING`.
- Se predeclaró y ejecutó sobre el ledger 2021–2024 un stress de concentración,
  receipts, ventanas móviles y bootstrap circular. [[Lineage 007 - Funding Hysteresis]]
  pasó 8/8 sin cambiar parámetros ni freeze.
- La evidencia fuerte fue supervivencia sin 2021 (+$14,435), con 50% de receipts
  positivos (+$14,971) y bajo el peor outage de 14 días (+$29,670). La evidencia
  adversa fue una peor ventana anual de -$573 y 84.0% de ventanas positivas.
- Checkpoint: [[artifacts/results/m03_lineage_007_reliability_checkpoint|Lineage-007 reliability checkpoint]].
