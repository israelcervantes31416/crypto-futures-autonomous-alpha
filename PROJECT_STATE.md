---
id: crypto-futures-autonomous-alpha-project-state
type: project-state
status: DEVELOPMENT_ACTIVE_SELECTION_CLOSED_WIKI_INTEGRATED
updated: 2026-08-01
authority: canonical-router
canonical_vault_root: C:\Users\israe\Desktop\crypto-futures-autonomous-alpha
canonical_vault_id: d9259a688e9cf941
migrated_source: C:\Users\israe\Desktop\Trading\01_KNOWLEDGE\PROJECTS\crypto-futures-autonomous-alpha\PROJECT_STATE.md
migrated_source_sha256: ef1faf4839e2557c50d5559d860fbdcc41422a8249c8de7e7168fc0787fe25c4
related: ["C:\\Users\\israe\\Desktop\\Trading\\01_KNOWLEDGE\\PROJECTS\\crypto-futures-quant-lab\\LEGACY_FINAL_STATE.md"]
tags: [crypto-futures, mission-03, mission-04, mission-05, development, operation, llm-wiki]
---

# Crypto Futures Autonomous Alpha — estado durable canónico

## Router y autoridad

- **Raíz repo/bóveda:** `C:\Users\israe\Desktop\crypto-futures-autonomous-alpha`; Obsidian vault id `d9259a688e9cf941`.
- **Entrada Codex:** `AGENTS.md` → este archivo → `[[index]]` → página/manifests/artefactos focales → código necesario.
- **Entrada Claude:** `CLAUDE.md` → este archivo → `[[index]]` → página/manifests/artefactos focales → código necesario.
- **Bóveda anterior:** `C:\Users\israe\Desktop\Trading` conserva el laboratorio `crypto-futures-quant-lab`; no es autoridad del proyecto nuevo. El estado que vivía allí fue migrado desde SHA-256 `ef1faf...` y sustituido por un puntero.
- **Obsidian local:** `.obsidian/` existe en esta raíz, está ignorada y no versionada. Nunca guardar datasets, logs, ledgers, fills, JSON o Parquet como memoria.
- **Misiones activas:** `docs/missions/MISSION_03_AUTONOMOUS_ALPHA_TO_PROFITABLE_BINANCE_FUTURES_OPERATION.md`, `docs/missions/MISSION_04_AUTONOMOUS_RESEARCH_OS_AND_CANONICAL_VAULT_RECONCILIATION.md` y `docs/missions/MISSION_05_AUTONOMOUS_LLM_WIKI_IMPLEMENTATION_AND_REPAIR.md`; router humano: [[Missions]].
- **LLM Wiki:** [[index]] es catálogo; [[log]] es append-only; [[Lineages]], [[Mechanisms]], [[Risks]], [[Datasets]], [[Sources]], [[Decisions]] y [[Open Questions]] son hubs semánticos. [[Schema]] define ingest y lint.

## Git y gates

- **Git:** `codex/mission-03-profitable-operation`, PR [#4](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/4). La reconciliación M04 y este checkpoint científico se versionan juntos.
- **Consumido:** B24 VALIDATION freeze `25e854bb35a12d6ad0aad4e8f2b638eee55ce8c1d664a1b449ee64694705d687`; B10 VALIDATION freeze `87622f1331eba9b174a60185d7eefe4f309a81bc671ad1783ca038ab62fcbd52`. No reabrir ni usar para DEVELOPMENT/retuning.
- **Sellado:** B24/B10 TEST y CONFIRMATION `SEALED_UNOPENED`. No credenciales, Demo, mainnet, capital, endpoints de órdenes ni procesos persistentes sin autorización humana explícita.
- **SELECTION 2025:** `CLOSED_BY_USER_RESULT_UNINGESTED`. La declaración humana retira el gate y prohíbe ejecutar/reabrir el freeze `5d591fa4…`; no existe resultado o manifest local posterior, por lo que no se infiere PASS, NO_PASS ni apertura. Véase [[Selection 2025]].
- `independent_cross_agent_reproduction = PENDING`.

## Estado científico

- **Lineage-002 cerrada:** idio quality-trend falló B10 SELECTION: -$777.79, -3.16% anualizado, Sharpe -0.238, PF 0.963; nueve floors. Resultado Git LF SHA `619a90ed6305855d18e53eb64361dd545ad327aacad57ceb5f157d83e180f652`.
- **Lineage-003 cerrada:** diferencial funding Binance–Bybit; solo 3/27 configuraciones positivas, costes adversos negativos y 81.4% de concentración. Resultado SHA `ff8b0e4ddac7a987964fc894cbec6ee8b65a11ef0bd2aabc9172f82831ed9864`.
- **Lineage-004 cerrada:** el placebo temporal retuvo 89.1% del supuesto edge de timing; gate omitido detectado y corregido antes de promoción. Resultado SHA `3553176f013696d4fd4c0f61c3250a2c3cd69d729ffe83a3767d1b83d0977acd`.
- **Lineage-005 cerrada:** carry lineal equal-base fue positivo (+$17,257; 3.50% anual; 5/5 años), pero ninguna arquitectura ejecutable sobrevivió el riesgo. Resultado replay SHA `ba655c0d...`; ledger externo SHA `6d3e97...`.
- **Hardening isolated-margin `NO_PASS`:** ningún rebalanceo 7/28/90/365d limitó el short a ≤50% del margen; incluso 7d alcanzó 155% en DOGE. Resultado SHA `988f1a18420d81893fe4fe690bf9ba0d6386bbfcc1a2bd6126caee93fa6e3aa4`. Arquitectura aislada rechazada; la implementación lineal quedó cerrada tras el posterior `NO_PASS` cross-collateral.
- **Cross-collateral `NO_PASS`:** screen predeclarado con spot-low/perp-high, funding positivo excluido y haircuts/maintenance adversos. La cuenta agregada mantuvo 24.86× en el peor core, pero XRP cayó a -$6,847 de equity por sleeve; no se permite subsidio sin límite. Resultado SHA `f0c4f754cebb3c88e6c81a1513e06e163b92c4dae4f6d7db903239a271e7bad2`.
- **Lineage-006 cerrada `NO_PASS`:** la réplica Binance inalterada produjo +$21,168, 8.45% anualizado, Sharpe 8.23, DD 1.01%, ambas mitades y adverse +$20,959, pero 2022 parcial fue -$369 y falló el floor 3/3 años positivos. Resultado SHA `1ca77f0bc19ab8ebc5aac120c20236283a85cacaddba869abd1e8b688606a095`; no se relajó el contrato.
- **Capacidad Bybit `NO_PASS` incondicional:** p95 de entrada 0.22–0.67% y capacidad normal conservadora ~$150k, pero peores días exigieron 25–93% de volumen. Resultado SHA `bd609c6cc18fb08bc4ddcee379a446495e4b0f21cdb84ee24d24b82be5c4bf51`; hace falta guard de liquidez y capacidad del venue objetivo.
- **Binance DEVELOPMENT completo:** el funding público 2021–2024 se adquirió con 18 GET read-only, 4,383 eventos/símbolo y sin credenciales; manifest SHA `d598009aa0a060865be7d0b9a31b01a9e1888ab87051dc9ae0cdf25a75b83a6b`. Los 8,001 eventos compartidos con el archive estático coincidieron exactamente; no hubo imputación. 2025 permanece `SEALED_UNACQUIRED`.
- **Operabilidad Binance `PASS`:** capacidad conservadora ~$564k al p95 1%, peor entrada XRP 0.49%; barrera mínima de liquidación 5.30× sobre el high observado usando maintenance 5%. Resultado SHA `d012b442a960a7dba724f9c14f16ae11752518eeb8afba86f9b8bcc836d5d1f2`.
- **Lineage-007 candidato único:** histéresis causal 28d/72bp/36bp, sleeves fijos. DEVELOPMENT +$33,888, 8.47% anualizado, Sharpe 6.72, DD 1.19%, 3/4 años, ambas mitades, adverse +$32,903, inversión -$38,630, basis-only -$2,272. Resultado SHA `7310617854ffd01e2ca91ae7ab6d417544ac7d317a5eb9f90f4e670dba86bcaf`.
- **Falsificación `PASS`:** 14/56d, umbrales ±25%, delay +1d y fricción 50/100 bps conservaron PnL y ambas mitades positivas; no se seleccionó la mejor variante. Resultado SHA `7794ad281534de15a2b1e58c0fc60ff80093a66d3e86cc96817570f7034efba1`.
- **Freeze 2025 histórico:** `M03-LINEAGE-007-SELECTION-2025`, SHA canónico `5d591fa4835bdf944ee495b1fea377c3f928dba167b077bd5c8afc0a10406433`; se preserva para trazabilidad, pero su SELECTION fue cerrada por el usuario y no puede ejecutarse ni reabrirse.
- **Verificación actual:** 68/68 pruebas engine/data/ResearchOS/economía/wiki PASS; compile, diff y wiki lint PASS.

## Opinión, críticas y riesgos

- **Opinión propia:** Lineage-007 sigue siendo la evidencia DEVELOPMENT más fuerte: el PnL procede del funding, la neutralidad mark/basis se aproxima a cero, la capacidad Binance es suficiente y la regla sobrevive vecindad/latencia. No puede promoverse porque el cierre de su SELECTION carece de resultado ingerido; tampoco debe bloquear nuevas lineages limpias.
- **Crítica:** 2021 genera una parte grande del PnL y 2022 sigue ligeramente negativo. Tres activos correlacionados y una única familia de carry limitan diversificación; el Sharpe alto refleja también cashflows discretos y suavidad contable.
- **Riesgos ocultos:** tiers históricos exactos, ADL, fallos de transferencia/sweep, interrupciones, custodia/venue default, slippage de salida extrema y cambios de especificación contractual aún no están reproducidos operativamente.
- **Oportunidad:** conservar el mecanismo como conocimiento en [[Funding Carry]], ingerir evidencia verificable del cierre si aparece y continuar DEVELOPMENT con información limpia sin usar el outcome desconocido. Reproducción independiente sigue siendo valiosa antes de cualquier promoción futura.

## LLM Wiki

- **Arquitectura:** raw inmutable en ubicaciones existentes → síntesis compacta en `wiki/` → reglas en [[Schema]]. No se movieron specs/resultados ni se copiaron datasets, JSON o ledgers.
- **Grafo:** hubs enlazan seis páginas de lineage, [[Funding Carry]], [[Liquidation Risk]], [[Capacity and Execution]], [[Binance Public Data]], [[Splits and Gates]] y [[Selection 2025]].
- **Acumulación:** un ingest durable actualiza la página semántica afectada, [[log]] y solo cuando cambie estado/gate este archivo; no se crea una nota por trial.
- **Lint:** `python tools/wiki_lint.py` detecta links rotos, basenames ambiguos, huérfanos wiki, frontmatter/procedencia, estado obsoleto y `.obsidian` versionado.

## Research OS y reanudación

- El loop útil es hipótesis → prueba causal → diagnóstico → cierre/promoción → ingest wiki durable. No crear tooling, skills, hooks o agentes que no reduzcan errores/contexto o aceleren evidencia económica.
- Las pruebas deben proteger rutas canónicas, `.obsidian` fuera de Git, estado sellado y contratos económicos; el agente corrige fallos ordinarios sin pedir ayuda.
- **No repetir:** holdout retuning, cherry-pick post-hoc, rescatar expectativa negativa con leverage, copiar runtimes/datasets/ledgers al repo o a notas, abrir TEST/CONFIRMATION, usar credenciales/entornos/capital.
- **Punto exacto de reanudación:** entrar por [[index]], tratar [[Selection 2025]] como cerrada/no promovible y continuar DEVELOPMENT reversible con datos limpios; si aparece evidencia del cierre, ingerirla sin reabrir ni retunear. Mantener la wiki incremental, no como proyecto paralelo.
- **Siguiente gate humano estrictamente necesario:** ninguno para DEVELOPMENT. TEST, CONFIRMATION, credenciales, cuenta/órdenes, Demo, capital, shadow y procesos persistentes siguen requiriendo autorización explícita.
