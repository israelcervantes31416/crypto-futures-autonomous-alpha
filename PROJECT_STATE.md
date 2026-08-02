---
id: crypto-futures-autonomous-alpha-project-state
type: project-state
status: BLOCKED_BY_DATA_BINANCE_CM_FUNDING
updated: 2026-08-01
authority: canonical-router
canonical_vault_root: C:\Users\israe\Desktop\crypto-futures-autonomous-alpha
canonical_vault_id: d9259a688e9cf941
migrated_source: C:\Users\israe\Desktop\Trading\01_KNOWLEDGE\PROJECTS\crypto-futures-autonomous-alpha\PROJECT_STATE.md
migrated_source_sha256: ef1faf4839e2557c50d5559d860fbdcc41422a8249c8de7e7168fc0787fe25c4
related: ["C:\\Users\\israe\\Desktop\\Trading\\01_KNOWLEDGE\\PROJECTS\\crypto-futures-quant-lab\\LEGACY_FINAL_STATE.md"]
tags: [crypto-futures, mission-03, mission-04, development, operation]
---

# Crypto Futures Autonomous Alpha — estado durable canónico

## Router y autoridad

- **Raíz repo/bóveda:** `C:\Users\israe\Desktop\crypto-futures-autonomous-alpha`; Obsidian vault id `d9259a688e9cf941`.
- **Entrada Codex:** `AGENTS.md` → este archivo → MISSION-03 + MISSION-04 → manifests/artefactos focales → código necesario.
- **Entrada Claude:** `CLAUDE.md` → este archivo → MISSION-03 + MISSION-04 → manifests/artefactos focales → código necesario.
- **Bóveda anterior:** `C:\Users\israe\Desktop\Trading` conserva el laboratorio `crypto-futures-quant-lab`; no es autoridad del proyecto nuevo. El estado que vivía allí fue migrado desde SHA-256 `ef1faf...` y sustituido por un puntero.
- **Obsidian local:** `.obsidian/` existe en esta raíz, está ignorada y no versionada. Nunca guardar datasets, logs, ledgers, fills, JSON o Parquet como memoria.
- **Misiones activas:** `docs/missions/MISSION_03_AUTONOMOUS_ALPHA_TO_PROFITABLE_BINANCE_FUTURES_OPERATION.md` y `docs/missions/MISSION_04_AUTONOMOUS_RESEARCH_OS_AND_CANONICAL_VAULT_RECONCILIATION.md`.

## Git y gates

- **Git:** `codex/mission-03-profitable-operation`, PR [#4](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/4). La reconciliación M04 y este checkpoint científico se versionan juntos.
- **Consumido:** B24 VALIDATION freeze `25e854bb35a12d6ad0aad4e8f2b638eee55ce8c1d664a1b449ee64694705d687`; B10 VALIDATION freeze `87622f1331eba9b174a60185d7eefe4f309a81bc671ad1783ca038ab62fcbd52`. No reabrir ni usar para DEVELOPMENT/retuning.
- **Sellado:** B24/B10 TEST y CONFIRMATION `SEALED_UNOPENED`. No credenciales, Demo, mainnet, capital, endpoints de órdenes ni procesos persistentes sin autorización humana explícita.
- `independent_cross_agent_reproduction = PENDING`.

## Estado científico

- **Lineage-002 cerrada:** idio quality-trend falló B10 SELECTION: -$777.79, -3.16% anualizado, Sharpe -0.238, PF 0.963; nueve floors. Resultado Git LF SHA `619a90ed6305855d18e53eb64361dd545ad327aacad57ceb5f157d83e180f652`.
- **Lineage-003 cerrada:** diferencial funding Binance–Bybit; solo 3/27 configuraciones positivas, costes adversos negativos y 81.4% de concentración. Resultado SHA `ff8b0e4ddac7a987964fc894cbec6ee8b65a11ef0bd2aabc9172f82831ed9864`.
- **Lineage-004 cerrada:** el placebo temporal retuvo 89.1% del supuesto edge de timing; gate omitido detectado y corregido antes de promoción. Resultado SHA `3553176f013696d4fd4c0f61c3250a2c3cd69d729ffe83a3767d1b83d0977acd`.
- **Lineage-005 cerrada:** carry lineal equal-base fue positivo (+$17,257; 3.50% anual; 5/5 años), pero ninguna arquitectura ejecutable sobrevivió el riesgo. Resultado replay SHA `ba655c0d...`; ledger externo SHA `6d3e97...`.
- **Hardening isolated-margin `NO_PASS`:** ningún rebalanceo 7/28/90/365d limitó el short a ≤50% del margen; incluso 7d alcanzó 155% en DOGE. Resultado SHA `988f1a18420d81893fe4fe690bf9ba0d6386bbfcc1a2bd6126caee93fa6e3aa4`. Arquitectura aislada rechazada; la implementación lineal quedó cerrada tras el posterior `NO_PASS` cross-collateral.
- **Cross-collateral `NO_PASS`:** screen predeclarado con spot-low/perp-high, funding positivo excluido y haircuts/maintenance adversos. La cuenta agregada mantuvo 24.86× en el peor core, pero XRP cayó a -$6,847 de equity por sleeve; no se permite subsidio sin límite. Resultado SHA `f0c4f754cebb3c88e6c81a1513e06e163b92c4dae4f6d7db903239a271e7bad2`.
- **Lineage-006 abierta, inverse coin-collateral:** universo BTC/ETH/XRP fijado por disponibilidad, sin selección de PnL. V1 se invalidó por beta accidental de monedas de funding y se preservó (`d77bc4...`). V2 puro con sweep 25/50 bps pasó DEVELOPMENT: +$34,154, 6.92% anualizado, Sharpe 5.874, DD 1.80%, 4/5 años (2022 -$18.80), ambas mitades, adverse +$33,885, inversión -$35,071, basis-only -$329; margen mínimo 10.32× a maintenance 2%. Resultado SHA `4cdefffdf480f4a0c1e6c6ed36e8daa7274090633eee83d77e2e65e5077816ff`; ledger externo SHA `87d3532cde22da3f213514d7e84c71743c23ef08845082be2b0acdc2dc27d01a`.
- **Capacidad Bybit `NO_PASS` incondicional:** p95 de entrada 0.22–0.67% y capacidad normal conservadora ~$150k, pero peores días exigieron 25–93% de volumen. Resultado SHA `bd609c6cc18fb08bc4ddcee379a446495e4b0f21cdb84ee24d24b82be5c4bf51`; hace falta guard de liquidez y capacidad del venue objetivo.
- **Binance DEVELOPMENT `BLOCKED_BY_DATA`:** 378 archivos públicos estáticos con checksum, 2021–2024, sin API/credenciales. Velas reparadas con archivos diarios; manifest v2 SHA `e1c278a559dfbe9769af988dcec20ebaebbcbfd90927ad35439ddb315760345f`. El archive mensual funding omite 18 cierres completos en 2022–2023 y dos eventos en cada cierre mensual de 2024; no se imputó ni se ejecutó replay. 2025 no fue adquirido.
- **Verificación actual:** 30/30 fixtures económicos dentro de 49/49 pruebas engine/data/ResearchOS PASS; compile y diff PASS.

## Opinión, críticas y riesgos

- **Opinión propia:** inverse coin-collateral es la primera arquitectura del proyecto que combina edge de funding, hedge algebraicamente correcto y margen robusto sin leverage. Es prometedora, no congelable: el archive Binance incompleto y la cola de liquidez impiden afirmar operabilidad.
- **Crítica:** Bybit sigue siendo la única evaluación económica completa; tres activos y 2022 casi plano limitan generalidad. El screen diario no prueba slippage/order book, delisting, ADL ni reglas exactas Binance.
- **Riesgos ocultos:** funding cross-venue no portable, barridos/transferencias de settlement coin, contract size/tier changes, salidas en días ilíquidos, stablecoin basis del mark spot, custodia/venue default y concentración XRP.
- **Oportunidad:** completar funding Binance 2021–2024 sin imputación, ejecutar réplica target-venue inalterada y, sólo si pasa, construir guard causal de liquidez y preparar freeze/SELECTION 2025.

## Research OS y reanudación

- El loop útil es hipótesis → prueba causal → diagnóstico → cierre/promoción. No crear tooling, skills, hooks o agentes que no reduzcan errores/contexto o aceleren evidencia económica.
- Las pruebas deben proteger rutas canónicas, `.obsidian` fuera de Git, estado sellado y contratos económicos; el agente corrige fallos ordinarios sin pedir ayuda.
- **No repetir:** holdout retuning, cherry-pick post-hoc, rescatar expectativa negativa con leverage, copiar runtimes/datasets/ledgers al repo o a notas, abrir TEST/CONFIRMATION, usar credenciales/entornos/capital.
- **Punto exacto de reanudación:** con autorización expresa, adquirir sólo funding público read-only `GET /dapi/v1/fundingRate` para `BTCUSD_PERP`, `ETHUSD_PERP`, `XRPUSD_PERP` en `[2021-01-01, 2025-01-01)`, checksummarlo y completar la réplica Binance DEVELOPMENT con el contrato Lineage006 v2 sin cambios. No adquirir/abrir 2025, SELECTION, TEST o CONFIRMATION.
- **Siguiente gate humano estrictamente necesario:** autorizar o rechazar ese único endpoint público histórico de COIN-M. No requiere credenciales y no incluye órdenes, cuenta, 2025 ni capital, pero toca el entorno Binance y por ello no se presume autorizado.
