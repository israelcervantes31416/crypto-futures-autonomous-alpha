---
id: crypto-futures-autonomous-alpha-project-state
type: project-state
status: AWAITING_LINEAGE_021_SELECTION_2026H1_AUTHORIZATION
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
- **Sellado:** B24/B10 TEST y CONFIRMATION `SEALED_UNOPENED`. Producción USER_DATA, mainnet, capital, endpoints de órdenes, shadow y procesos persistentes siguen sin autorización. La única excepción es el archivo externo de credenciales autorizado exclusivamente para Binance Demo/Testnet reversible; sus valores nunca se muestran, copian, imprimen, registran, versionan ni escriben en terminal, prompts, artefactos o wiki.
- **SELECTION 2025:** `CONSUMED_NO_PASS_LINEAGE_CLOSED`. Tras la corrección histórica de procedencia, el usuario autorizó inequívocamente una única apertura exacta. Codex la ejecutó una vez bajo el freeze vigente, sin cambiar candidato, código, pesos, costes, floors ni seeds. No reabrir ni retunear contra 2025. Véase [[Selection 2025]].
- **SELECTION 2026H1 Lineage-021:** `SEALED_UNACQUIRED_AWAITING_HUMAN_AUTHORIZATION`. Freeze exacto `cb5fe635a970ffcc237a6b64637e1f607d4c947c95f88baee2c34b6ff0081899`; scope público 2026-01-01..2026-07-01 exclusivo, 40 símbolos, una evaluación, sin 2025 ni arrays sellados existentes. No adquirir, abrir ni inferir resultados sin autorización humana explícita. Véase [[Lineage 021 - Volatility Managed Momentum]].
- **Continuidad de agentes:** Claude Code no está disponible; Codex asume temporalmente todo DEVELOPMENT reversible. Esto no es bloqueo ni reproducción independiente. Al volver, Claude debe criticar o reproducir desde contratos/fixtures sin heredar el código económico como prueba.
- `independent_cross_agent_reproduction = PENDING`.

## Estado científico

- **Lineage-002 cerrada:** idio quality-trend falló B10 SELECTION: -$777.79, -3.16% anualizado, Sharpe -0.238, PF 0.963; nueve floors. Resultado Git LF SHA `619a90ed6305855d18e53eb64361dd545ad327aacad57ceb5f157d83e180f652`.
- **Lineage-003 cerrada:** diferencial funding Binance–Bybit; solo 3/27 configuraciones positivas, costes adversos negativos y 81.4% de concentración. Resultado SHA `ff8b0e4ddac7a987964fc894cbec6ee8b65a11ef0bd2aabc9172f82831ed9864`.
- **Lineage-004 cerrada:** el placebo temporal retuvo 89.1% del supuesto edge de timing; gate omitido detectado y corregido antes de promoción. Resultado SHA `3553176f013696d4fd4c0f61c3250a2c3cd69d729ffe83a3767d1b83d0977acd`.
- **Lineage-005 cerrada:** carry lineal equal-base fue positivo (+$17,257; 3.50% anual; 5/5 años), pero ninguna arquitectura ejecutable sobrevivió el riesgo. Resultado replay SHA `ba655c0d...`; ledger externo SHA `6d3e97...`.
- **Hardening isolated-margin `NO_PASS`:** ningún rebalanceo 7/28/90/365d limitó el short a ≤50% del margen; incluso 7d alcanzó 155% en DOGE. Resultado SHA `988f1a18420d81893fe4fe690bf9ba0d6386bbfcc1a2bd6126caee93fa6e3aa4`. Arquitectura aislada rechazada; la implementación lineal quedó cerrada tras el posterior `NO_PASS` cross-collateral.
- **Cross-collateral `NO_PASS`:** screen predeclarado con spot-low/perp-high, funding positivo excluido y haircuts/maintenance adversos. La cuenta agregada mantuvo 24.86× en el peor core, pero XRP cayó a -$6,847 de equity por sleeve; no se permite subsidio sin límite. Resultado SHA `f0c4f754cebb3c88e6c81a1513e06e163b92c4dae4f6d7db903239a271e7bad2`.
- **Binance Demo preflight completo:** un cliente GET-only con hosts/endpoints allowlisted confirmó HMAC, reloj y parsers USD-M. Demo reportó tier 0, BTCUSDT maker 2 bps/taker 4 bps y Multi-Assets false. Cuatro rutas `/papi` devolvieron el mismo `ok` no JSON que una ruta negativa imposible; collateral `/sapi` devolvió 404. Portfolio Margin, netting, haircuts y fee tier productivos no son transferibles desde Demo. Artefacto redactado SHA `2e1404c6fccb70925d5c19283a240b8ec8b4e3ce594a1038317aac2e063acaee`; secretos, firmas, payloads raw, órdenes, cambios y producción usados: cero.
- **Lineage-006 cerrada `NO_PASS`:** la réplica Binance inalterada produjo +$21,168, 8.45% anualizado, Sharpe 8.23, DD 1.01%, ambas mitades y adverse +$20,959, pero 2022 parcial fue -$369 y falló el floor 3/3 años positivos. Resultado SHA `1ca77f0bc19ab8ebc5aac120c20236283a85cacaddba869abd1e8b688606a095`; no se relajó el contrato.
- **Capacidad Bybit `NO_PASS` incondicional:** p95 de entrada 0.22–0.67% y capacidad normal conservadora ~$150k, pero peores días exigieron 25–93% de volumen. Resultado SHA `bd609c6cc18fb08bc4ddcee379a446495e4b0f21cdb84ee24d24b82be5c4bf51`; hace falta guard de liquidez y capacidad del venue objetivo.
- **Binance DEVELOPMENT completo:** el funding público 2021–2024 se adquirió con 18 GET read-only, 4,383 eventos/símbolo y sin credenciales; manifest SHA `d598009aa0a060865be7d0b9a31b01a9e1888ab87051dc9ae0cdf25a75b83a6b`. Los 8,001 eventos compartidos con el archive estático coincidieron exactamente; no hubo imputación. El scope 2025 separado fue consumido una vez como SELECTION y no pertenece a DEVELOPMENT.
- **Operabilidad Binance `PASS`:** capacidad conservadora ~$564k al p95 1%, peor entrada XRP 0.49%; barrera mínima de liquidación 5.30× sobre el high observado usando maintenance 5%. Resultado SHA `d012b442a960a7dba724f9c14f16ae11752518eeb8afba86f9b8bcc836d5d1f2`.
- **Lineage-007 cerrada `NO_PASS`:** histéresis causal 28d/72bp/36bp, sleeves fijos. Aunque DEVELOPMENT fue +$33,888, la SELECTION 2025 congelada dio +$1,170, 1.17% anualizado, Sharpe 2.47 y DD 0.269%, pero falló 3 floors: 2/4 trimestres positivos, ETH 42/90 días activos y XRP 71.07%/60% de concentración. Adverse retuvo +$930. Resultado SHA `230ee092da8b72ec31b81e9126ce1f954856594cca87fb2274873779bfabc1ff`.
- **Lineage-008 cerrada `NO_PASS`:** trend semanal 20/60/120d, 10 perps, 2022–2024. Baseline +$10,552 y adverse +$4,325, pero primera mitad -$11,482, Sharpe 0.137, PF 1.023, DD 52.77%, 4/12 trimestres y leave-best-year negativo. Resultado SHA `e4fd6b4d9658e58f2fe7f9275d305fd46523d12d0949c5182d055693ee83a342`.
- **Lineage-009 cerrada `NO_PASS`:** reversión tras shock de OI/liquidación en B33 DEVELOPMENT 5m. 1,536 campañas perdieron $6,907 baseline y $13,828 adverse; ambas mitades negativas y 65 breaches de capacidad. La continuación invertida también perdió $6,167 antes de costes. Resultado SHA `12d94724f69eff5cb7c67efc8443284b524dc28f25cbe687c3e7f8dfdf661ff0`.
- **Lineages-011–017 cerradas:** basis trimestral BTC, reversión lenta, spread USDT/USDC, BTC long/flat, carry BTC parcial, BTC/ETH relative trend y factor basis Bybit no superaron economía/robustez/capacidad. Lineage-015 fue positiva (+$39,062; 9.77%) pero falló Sharpe/PF/trimestres/capacidad/margen; Lineage-016 ganó sólo $5,549 con primera mitad negativa; Lineage-017 perdió $138.7k después de costes. Véase [[artifacts/results/m03_lineages_015_021_checkpoint|checkpoint 015–021]].
- **Lineage-018 cerrada por capacidad:** el broad momentum 7d/14d/4+4 replicado en Bybit pasó todos los demás floors (+$33,879; 8.61%; Sharpe 1.27; PF 1.73; DD 5.29%; 4/4 años), pero sólo escaló a ~$139k. Resultado `2d1db85f…`.
- **Lineage-019 cerrada:** la réplica Binance inalterada confirmó edge (+$41,314; 8.85%; 5/5 años), pero falló 11/12 trimestres, DD 17.64% y capacidad single-bar $100k. Resultado `1fa9837d…`.
- **Lineage-020 cerrada:** account netting y 16 slices resolvieron capacidad directa a $1m y amplitud trimestral; aun así el freeze falló PF diario 1.185 y DD 16.97%. Su primer intento abortó sin métricas/output por un gap live; el contrato sustituto `9c713254…` congeló antes del replay una salida adversa 10%. Resultado `ee663de6…`.
- **Lineage-021 DEVELOPMENT `PASS` 20/20:** overlay causal de volatilidad de mercado 28d; sobre 60% anual reduce el target account-wide a 25%. Baseline +$33,252.52, 7.12% anual, Sharpe 1.131, PF 1.234, DD 8.32%, ambas mitades, 5/5 años, 15 trimestres, share máximo 19.79%. Adverse +$31,350.68, 6.72%, DD 8.39%, margen mínimo 44.86x. Replays $1m retuvieron 6.35%/5.97% anual y DD 4.46%/4.81% sin breaches. Zero funding, inversión, delay y half-volume pasaron. Contrato `2abc5d76…`; resultado `311d1f51…`; ledger `60abf806…`.
- **Falsificación `PASS`:** 14/56d, umbrales ±25%, delay +1d y fricción 50/100 bps conservaron PnL y ambas mitades positivas; no se seleccionó la mejor variante. Resultado SHA `7794ad281534de15a2b1e58c0fc60ff80093a66d3e86cc96817570f7034efba1`.
- **Fiabilidad operacional `PASS` 8/8:** sin cambiar el candidato, 2022–2024 retuvo +$14,435; excluir los cinco mejores días dejó +$31,713; reconocer solo 50% de receipts positivos dejó +$14,971; el peor outage de receipts de 14 días dejó +$29,670. Bootstrap circular 28d/20k dio 99.835% de años positivos y q05 +$2,561. Fragilidad residual: peor ventana móvil 365d -$573 y solo 84.0% positivas. Resultado SHA `1640eeb4549fa985fee2d1afb35fadf963df6d318048208927fff080f698e96f`.
- **Freeze 2025 histórico consumido:** `M03-LINEAGE-007-SELECTION-2025`, SHA canónico `5d591fa4835bdf944ee495b1fea377c3f928dba167b077bd5c8afc0a10406433`; quedó inmutable. Manifest de datos `78ce7b42…`; resultado `230ee092…`; registro de consumo `5e7a44ec…`. `test_confirmation=SEALED_UNOPENED`.
- **Verificación actual:** 146/146 tests PASS; compileall y `git diff --check` PASS; wiki lint 25 páginas/256 links sin error ni warning; scan focal de patrones secretos cero hits; `.obsidian` tiene cero archivos tracked. Hashes de freezes 021 revalidados `2abc5d76…` y `cb5fe635…`. Ningún dato 2026, TEST o CONFIRMATION fue adquirido/abierto; ledgers/resultados extensos permanecen externos.

## Opinión, críticas y riesgos

- **Opinión propia:** Lineage-021 es el candidato no-carry más sólido del proyecto: el alpha replica entre Bybit/Binance, la inversión pierde, funding no explica el retorno, la ejecución neta funciona a $1m y el overlay reduce drawdown sin borrar expectativa. Aún no es un bot rentable demostrado porque la regla 28d/60%/0.25 fue seleccionada tras cinco diagnósticos TRAIN.
- **Crítica:** la secuencia 018–021 reutilizó TRAIN para diagnosticar capacidad y riesgo; eso es desarrollo legítimo, pero aumenta el riesgo de sobreajuste de arquitectura. El umbral 60% no merece otra ronda de ajuste. La SELECTION limpia debe decidir.
- **Riesgos ocultos:** el sample 2026H1 será corto y sólo cubrirá dos trimestres; 2023 concentra parte importante del PnL TRAIN. El backtest modela bars, no order book/ADL/outages reales. Hubo 43 partial slices, cuatro rebalances incompletos y 12 emergency exits baseline; están contabilizados pero necesitan shadow posterior si el holdout pasa. `independent_cross_agent_reproduction` sigue pendiente.
- **Oportunidad:** una evaluación 2026H1 pública y exacta reduce más incertidumbre que otra modificación TRAIN. Si pasa, congelar evidencia y buscar reproducción independiente antes de cualquier siguiente gate operativo; si falla, consumir el split sin retuning y reevaluar la familia.

## LLM Wiki

- **Arquitectura:** raw inmutable en ubicaciones existentes → síntesis compacta en `wiki/` → reglas en [[Schema]]. No se movieron specs/resultados ni se copiaron datasets, JSON o ledgers.
- **Grafo:** hubs enlazan seis páginas de lineage, [[Funding Carry]], [[Liquidation Risk]], [[Capacity and Execution]], [[Binance Public Data]], [[Splits and Gates]] y [[Selection 2025]].
- **Acumulación:** un ingest durable actualiza la página semántica afectada, [[log]] y solo cuando cambie estado/gate este archivo; no se crea una nota por trial.
- **Lint:** `python tools/wiki_lint.py` detecta links rotos, basenames ambiguos, huérfanos wiki, frontmatter/procedencia, estado obsoleto y `.obsidian` versionado.

## Research OS y reanudación

- El loop útil es hipótesis → prueba causal → diagnóstico → cierre/promoción → ingest wiki durable. No crear tooling, skills, hooks o agentes que no reduzcan errores/contexto o aceleren evidencia económica.
- Las pruebas deben proteger rutas canónicas, `.obsidian` fuera de Git, estado sellado y contratos económicos; el agente corrige fallos ordinarios sin pedir ayuda.
- **No repetir:** holdout retuning, cherry-pick post-hoc, rescatar expectativa negativa con leverage, copiar runtimes/datasets/ledgers al repo o a notas, abrir TEST/CONFIRMATION, usar credenciales/entornos/capital.
- **Punto exacto de reanudación:** entrar por [[index]] → [[Lineage 021 - Volatility Managed Momentum]] → [[docs/research/M03_LINEAGE_021_SELECTION_2026H1_FREEZE_SPEC|freeze spec]] → freeze `cb5fe635…`. Esperar autorización; no adquirir 2026 ni continuar tuning TRAIN.
- **Siguiente gate humano estrictamente necesario:** autorización explícita para adquirir y consumir una sola SELECTION pública 2026H1 bajo `cb5fe635a970ffcc237a6b64637e1f607d4c947c95f88baee2c34b6ff0081899`. No incluye TEST, CONFIRMATION, credenciales, Demo, mainnet, órdenes, shadow, capital o procesos persistentes.
