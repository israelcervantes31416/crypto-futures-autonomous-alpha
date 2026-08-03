---
id: wiki-index
type: hub
status: active
updated: 2026-08-02
sources:
  - PROJECT_STATE.md
  - AGENTS.md
---

# LLM Wiki — Crypto Futures Autonomous Alpha

Ruta focal: [[PROJECT_STATE]] → esta página → hub o página específica → fuente raw
o artefacto autoritativo → código estrictamente necesario.

## Estado y gobierno

- [[PROJECT_STATE]] — estado durable, gates y punto de reanudación.
- [[Missions]] — mandato económico y misiones activas.
- [[Decisions]] — decisiones vigentes y sustituidas.
- [[Splits and Gates]] — holdouts, freezes y fronteras humanas.
- [[Schema]] — cómo mantener esta wiki.
- [[log]] — registro cronológico append-only.

## Investigación

- [[Lineages]] — mapa de hipótesis, resultados y cierres.
- [[Mechanisms]] — mecanismos económicos identificados.
- [[Datasets]] y [[Sources]] — procedencia y contratos de datos.
- [[Risks]] — capacidad, liquidación y operación.
- [[Open Questions]] — incertidumbres que justifican trabajo futuro.

## Foco actual

[[Lineage 021 - Volatility Managed Momentum]] pasó 20/20 floors DEVELOPMENT y fue
**reproducida de forma independiente** por un segundo motor escrito desde el
contrato (+2.24% baseline, +0.21% adverse, mismo veredicto). El alpha es real y
no depende de una implementación.

Su problema es consistencia. La mediana de ventana 154d anualiza 3.47%, el 30.1%
de las ventanas de cinco meses son negativas y sin 2023 rinde 4.34% con Sharpe
0.868 — bajo su propio floor de 5%. Por eso el freeze `cb5fe635…` tiene **poder
13.7%** medido: devolvería `NO_PASS` el 86% de las veces aunque nada esté mal.

[[Lineage 022 - Maximum Breadth Momentum]] probó la reparación predicha por la
ley fundamental y quedó `NO_PASS`: mejoró Sharpe, DD, costes y capacidad, pero la
cuota de 2023 apenas se movió de 53.1% a 54.3%. La debilidad de la familia
018–022 es dependencia **temporal** de régimen, y breadth no puede repararla.

Estado: `AWAITING_LINEAGE_021_SELECTION_2026H1_AUTHORIZATION`. La SELECTION
pública 2026H1 permanece no adquirida bajo freeze `cb5fe635…`; no abrir sin
autorización. [[Selection 2025]] está consumida/prohibida y TEST, CONFIRMATION y
toda superficie productiva siguen sellados.
