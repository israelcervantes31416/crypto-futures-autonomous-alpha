---
id: wiki-index
type: router
status: active
updated: 2026-08-03
sources:
  - PROJECT_STATE.md
---

# LLM Wiki — router

**Esta página sólo enruta. No es estado.** El estado vigente —candidato, benchmark, runtime,
splits, gates, riesgos, siguiente prioridad, rama y PR— vive **únicamente** en
[[PROJECT_STATE]]. Si esta página y `PROJECT_STATE.md` se contradicen, gana
`PROJECT_STATE.md` y esta página está desactualizada.

Ruta focal: contrato (`CLAUDE.md` / `AGENTS.md`) → [[PROJECT_STATE]] → esta página → misión
activa → hasta dos páginas focales → artefacto o código estrictamente necesario.

## Estado y gobierno

- [[PROJECT_STATE]] — única autoridad del estado actual y punto de reanudación.
- [[Missions]] — misión activa y complementarias.
- [[Decisions]] — decisiones durables, con las sustituidas marcadas.
- [[Splits and Gates]] — holdouts, freezes, poder de gate y fronteras humanas.
- [[log]] — historia append-only, incluidas correcciones y retractaciones.
- [[Schema]] — reglas de la wiki y del ingest.

## Operación

- [[Prospective Runtime]] — el bot shadow persistente, sus invariantes, el canary y lo medido contra el venue real.
- [[Forward Universe Operability]] — supervivencia post-sello del universo, delistings y el driver de primer orden: nombres elegibles/día.
- [[Capacity and Execution]] — participación, slicing, filtros del venue y capacidad.
- [[Execution Cost At Size]] — el 42bp era un placeholder de ×1.6–2.7, y por qué crecer la cuenta encarece en vez de ayudar.
- [[Liquidation Risk]] — margen, mantenimiento, tiers y funding debitado.

## Candidatos vigentes y antecedentes

- [[Lineage 035 - Leg Concentration]] — concentración de legs; candidato operativo.
- [[Lineage 028 - State Dependent Hold]] — hold por estado; benchmark científico, no live-eligible.
- [[Lineage 026 - Idiosyncratic Gate]] — gate idiosincrático; antecedente de L028.
- [[Lineage 024 - Horizon Ridge]] — el horizonte que ancló la familia; retenido como referencia forward.
- [[Lineage 021 - Volatility Managed Momentum]] — overlay de volatilidad; el único con reproducción cruzada independiente.
- [[Lineages]] — mapa completo de hipótesis, cierres y `NO_PASS`.

## Investigación y mecanismos

- [[Mechanisms]] — mecanismos económicos identificados y su estado.
- [[Passive Execution Does Not Pay]] — la pasiva baja el coste y aun asi pierde: la seleccion adversa vale ~17bp por fill y es plana en la distancia.
- [[Order Flow Has No Tradeable Drift]] — la primera lineage greenfield: el flujo agresivo no deja deriva operable, y la pared es cruzar la horquilla.
- [[Cascade Exhaustion]] — agotamiento de cascadas de liquidación: el primer mecanismo no diario y no transversal del proyecto, y por qué la paridad de riesgo invertía su alpha.
- [[Execution Stack Sources]] — Freqtrade, CCXT, Hummingbot y TradingAgents: qué hacen de verdad, el gate GPL, y las dos invariantes que nunca habíamos probado.
- [[External Quant Sources]] — las cuatro fuentes externas de MISSION-10: commits, licencias, P contra Q, y qué se adoptó, difirió o rechazó.
- [[Leverage Cannot Buy The Floor]] — el apalancamiento multiplica (bruto − coste); si el bruto no cubre el coste, ningún multiplicador ayuda.
- [[Thin Stratum Replication]] — la regla de cascadas en 166 símbolos nunca vistos: replica, y por qué el estrato que elegí no era el delgado que creía.
- [[Calibrated Event Probability]] — la cláusula F3 del floor económico, el estimador que estaba mal en L041, y por qué el cuello de botella es el número de positivos.
- [[Universe Composition]] — por qué más legs ayuda, por qué más símbolos no, y el riesgo de composición abierto.
- [[Intraday Panel and Expectancy]] — panel de 15m, modelo de expectativa, hora de ejecución y frecuencia refutada.
- [[BTC Execution Universe]] — pivote a un solo instrumento con sensores nuevos; cerrado `NO_PASS`.
- [[Barrier Events and Regime Diagnosis]] — eventos de primer paso, stops y la retractación del colapso 2023-24.
- [[Lineage 029 - Dispersion Conditional Overlay]] — el overlay es load-bearing; warmup irreducible.
- [[Open Questions]] — incertidumbres que justifican trabajo futuro.
- [[Risks]] — riesgos científicos, operativos y de composición vigentes.

## Datos

- `DATA_CATALOG.json` — catálogo maestro: punteros, ventanas, splits, checksums y limitaciones.
- [[Datasets]] — estado de consumo y procedencia por dataset.
- [[Sources]] — fuentes, allowlists y contratos de adquisición.
- [[Binance Public Data]] — archivos públicos estáticos y funding.

## Lineages cerradas de referencia

[[Lineage 002 - Idio Trend]] · [[Lineage 003 - Cross Venue Funding]] ·
[[Lineage 004 - Funding Persistence]] · [[Lineage 005 - Linear Carry]] ·
[[Lineage 006 - Inverse Carry]] · [[Lineage 007 - Funding Hysteresis]] ·
[[Lineage 008 - Diversified Trend]] · [[Lineage 009 - OI Liquidation Reversal]] ·
[[Lineage 022 - Maximum Breadth Momentum]] · [[Lineage 023 - Multi Mechanism Book]] ·
[[Lineage 025 - Conviction Sizing]] · [[Lineage 027 - State Hold Fast Arm]] ·
[[Selection 2025]] · [[Funding Carry]]
