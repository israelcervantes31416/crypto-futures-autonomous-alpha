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
