---
id: crypto-futures-autonomous-alpha-project-state
type: project-state
status: DEVELOPMENT_ACTIVE_SELECTION_AWAITING_AUTHORIZATION_WIKI_INTEGRATED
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
- **SELECTION 2025:** `SEALED_UNACQUIRED_AWAITING_AUTHORIZATION`. El usuario corrigió que nunca la ejecutó ni cerró: la frase de cierre procedía de un prompt erróneo generado por ChatGPT y no tenía autoridad. La auditoría focal no encontró adquisición, apertura ni consumo. No abrir sin nueva autorización humana explícita. Véase [[Selection 2025]].
- **Continuidad de agentes:** Claude Code no está disponible; Codex asume temporalmente todo DEVELOPMENT reversible. Esto no es bloqueo ni reproducción independiente. Al volver, Claude debe criticar o reproducir desde contratos/fixtures sin heredar el código económico como prueba.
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
- **Fiabilidad operacional `PASS` 8/8:** sin cambiar el candidato, 2022–2024 retuvo +$14,435; excluir los cinco mejores días dejó +$31,713; reconocer solo 50% de receipts positivos dejó +$14,971; el peor outage de receipts de 14 días dejó +$29,670. Bootstrap circular 28d/20k dio 99.835% de años positivos y q05 +$2,561. Fragilidad residual: peor ventana móvil 365d -$573 y solo 84.0% positivas. Resultado SHA `1640eeb4549fa985fee2d1afb35fadf963df6d318048208927fff080f698e96f`.
- **Freeze 2025 vigente:** `M03-LINEAGE-007-SELECTION-2025`, SHA canónico `5d591fa4835bdf944ee495b1fea377c3f928dba167b077bd5c8afc0a10406433`; reconstrucción determinista idéntica. Candidato, código, pesos, costes, floors, seeds y configuración permanecen congelados. La SELECTION no fue autorizada, adquirida, abierta ni consumida.
- **Verificación actual:** 73/73 pruebas engine/data/ResearchOS/economía/wiki PASS; compile, diff y wiki lint PASS. Auditoría de no apertura documentada en [[artifacts/results/m05_selection_2025_provenance_correction|corrección de procedencia]].

## Opinión, críticas y riesgos

- **Opinión propia:** Lineage-007 sigue siendo la evidencia DEVELOPMENT más fuerte: el PnL procede del funding, la neutralidad mark/basis se aproxima a cero, la capacidad Binance es suficiente y la regla sobrevive vecindad, latencia, concentración extrema y fallos severos de receipts. Está correctamente congelada y lista para una única SELECTION limpia si el usuario la autoriza; no está promovida.
- **Crítica:** aunque 2022–2024 agregados son positivos, la peor ventana móvil 2022-06-11→2023-06-10 perdió $573 y 16% de ventanas anuales no fueron positivas. El bootstrap reutiliza regímenes observados y no sustituye un holdout. Tres activos correlacionados y una única familia de carry limitan diversificación; el Sharpe alto refleja también cashflows discretos y suavidad contable.
- **Riesgos ocultos:** tiers históricos exactos, ADL, fallos de transferencia/sweep, interrupciones, custodia/venue default, slippage de salida extrema y cambios de especificación contractual aún no están reproducidos operativamente.
- **Oportunidad:** la acción con mayor información marginal es decidir humanamente si abrir una vez la SELECTION congelada. Mientras permanece sellada, DEVELOPMENT limpio puede buscar un sleeve no-carry; reproducción independiente sigue siendo valiosa antes de cualquier promoción futura.

## LLM Wiki

- **Arquitectura:** raw inmutable en ubicaciones existentes → síntesis compacta en `wiki/` → reglas en [[Schema]]. No se movieron specs/resultados ni se copiaron datasets, JSON o ledgers.
- **Grafo:** hubs enlazan seis páginas de lineage, [[Funding Carry]], [[Liquidation Risk]], [[Capacity and Execution]], [[Binance Public Data]], [[Splits and Gates]] y [[Selection 2025]].
- **Acumulación:** un ingest durable actualiza la página semántica afectada, [[log]] y solo cuando cambie estado/gate este archivo; no se crea una nota por trial.
- **Lint:** `python tools/wiki_lint.py` detecta links rotos, basenames ambiguos, huérfanos wiki, frontmatter/procedencia, estado obsoleto y `.obsidian` versionado.

## Research OS y reanudación

- El loop útil es hipótesis → prueba causal → diagnóstico → cierre/promoción → ingest wiki durable. No crear tooling, skills, hooks o agentes que no reduzcan errores/contexto o aceleren evidencia económica.
- Las pruebas deben proteger rutas canónicas, `.obsidian` fuera de Git, estado sellado y contratos económicos; el agente corrige fallos ordinarios sin pedir ayuda.
- **No repetir:** holdout retuning, cherry-pick post-hoc, rescatar expectativa negativa con leverage, copiar runtimes/datasets/ledgers al repo o a notas, abrir TEST/CONFIRMATION, usar credenciales/entornos/capital.
- **Punto exacto de reanudación:** entrar por [[index]], mantener [[Selection 2025]] sellada/no adquirida y continuar DEVELOPMENT reversible con datos limpios. Si el usuario autoriza la SELECTION, verificar primero el freeze y ejecutar exactamente una vez bajo su contrato. Mantener la wiki incremental, no como proyecto paralelo.
- **Siguiente gate humano estrictamente necesario:** autorización explícita para una única apertura de [[Selection 2025]] si se desea evaluarla. Ninguno para DEVELOPMENT limpio. TEST, CONFIRMATION, credenciales, cuenta/órdenes, Demo, capital, shadow y procesos persistentes siguen requiriendo autorización explícita.
