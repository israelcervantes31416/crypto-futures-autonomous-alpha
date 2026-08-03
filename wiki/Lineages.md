---
id: wiki-lineages
type: hub
status: active
updated: 2026-08-02
sources:
  - PROJECT_STATE.md
  - artifacts/results
---

# Lineages

| Lineage | Mecanismo | Estado durable | Motivo principal |
|---|---|---|---|
| [[Lineage 002 - Idio Trend]] | trend idiosincrático | cerrada `NO_PASS` | expectativa neta negativa en B10 |
| [[Lineage 003 - Cross Venue Funding]] | funding entre venues | cerrada | concentración y costes adversos |
| [[Lineage 004 - Funding Persistence]] | timing de funding | cerrada | placebo temporal explicó 89.1% |
| [[Lineage 005 - Linear Carry]] | spot long / linear perp short | cerrada | margen no operable |
| [[Lineage 006 - Inverse Carry]] | coin collateral / inverse short | cerrada `NO_PASS` | floor de años positivos |
| [[Lineage 007 - Funding Hysteresis]] | inverse carry condicionado | cerrada `NO_PASS` | selección falló actividad/consistencia/concentración |
| [[Lineage 008 - Diversified Trend]] | trend temporal diversificado | cerrada `NO_PASS` | primera mitad negativa y DD 52.77% |
| [[Lineage 009 - OI Liquidation Reversal]] | reversión tras caída de OI | cerrada `NO_PASS` | reversión y continuación negativas |
| 015–017 | carry parcial, relative trend, basis factor | cerradas `NO_PASS` | calidad/costes/capacidad |
| 018–020 | broad momentum y ejecución | cerradas por floors | capacidad y luego PF/DD |
| [[Lineage 021 - Volatility Managed Momentum]] | momentum cross-sectional + risk-off causal | DEVELOPMENT `PASS` reproducida; gate humano | SELECTION 2026H1 no adquirida |
| [[Lineage 022 - Maximum Breadth Momentum]] | mismo momentum con `legs_per_side` eliminado | cerrada `NO_PASS` | breadth mejoró riesgo y capacidad pero no la dependencia de 2023 |
| [[Lineage 023 - Multi Mechanism Book]] | mezcla equirriesgo de cuatro mecanismos | cerrada `NO_PASS` | error de especificación: 1/vol dio 50.7% del riesgo al único leg perdedor |
| [[Lineage 024 - Horizon Ridge]] | mismo sistema con lookback 14 y hold 5 | DEVELOPMENT `PASS` 20/20 | mejora modesta, no material: empata en Sharpe walk-forward |
| [[Lineage 025 - Conviction Sizing]] | overlay binario sustituido por score continuo | cerrada `NO_PASS` | apalancó donde la varianza también sube; perdió a exposición y riesgo igualados |
| [[Lineage 026 - Idiosyncratic Gate]] | L024 en flat donde el edge ajustado por riesgo es 0.002 | DEVELOPMENT `PASS` 20/20 | Sharpe 1.222, 7.08% a riesgo igualado |
| [[Lineage 027 - State Hold Fast Arm]] | hold dependiente del estado, brazo alto = 1 | cerrada `NO_PASS` | Sharpe 1.430 a $100k pero **perdio dinero a $1m adverse**; la rotacion diaria a escala, como advirtio su contrato |
| [[Lineage 028 - State Dependent Hold]] | hold por estado 3/10/flat | DEVELOPMENT `PASS` 20/20; **candidato vigente** | **Sharpe 1.532**, **9.24% a riesgo igualado** (+30.5% sobre L026, +80% sobre L021); mejora escala y concentracion temporal |
| [[Lineage 029 - Dispersion Conditional Overlay]] | el overlay de volatilidad condicionado a dispersion | cerrada `NO_PASS` | **S1 mejoro la metrica primaria** (10.25% contra 9.24% a riesgo igualado, 2023 de 44.8% a 27.5%, $1m adverse de 5.24%/10.94% a 7.13%/8.35%) pero su Sharpe walk-forward temprano cayo 1.414->1.103 y la mejora parcial estaba predeclarada como fallo. **S2 cierra una pregunta abierta: el overlay es load-bearing** — borrarlo deja ningun gross dentro del presupuesto de DD. El placebo S3 pierde, asi que el mecanismo es real |

Los mecanismos compartidos viven en [[Funding Carry]]. Los gates y splits viven
en [[Splits and Gates]]. La secuencia 015–021 y sus hashes está sintetizada en
[[artifacts/results/m03_lineages_015_021_checkpoint|checkpoint 015–021]].

La familia 018–022 arregló individualmente replicación de venue, economía en el
venue objetivo, capacidad, ejecución neteada, drawdown y breadth. La dependencia
de un solo año sobrevivió a todas: es dependencia **temporal** de régimen, no
fallo de diversificación cross-sectional. Sin 2023 la familia rinde ~4% con
Sharpe bajo 0.9.
