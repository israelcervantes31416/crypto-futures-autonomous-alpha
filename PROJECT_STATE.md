---
id: crypto-futures-autonomous-alpha-project-state
type: project-state
status: LINEAGE_035_OPERATIONAL_CANDIDATE_AWAITING_FORWARD_WARMUP
updated: 2026-08-03
authority: sole-authority-for-current-state
canonical_vault_root: C:\Users\israe\Desktop\crypto-futures-autonomous-alpha
canonical_vault_id: d9259a688e9cf941
operational_candidate: LINEAGE_035_LEG_CONCENTRATION
scientific_benchmark: LINEAGE_028_STATE_DEPENDENT_HOLD
active_branch: codex/mission-03-profitable-operation
active_pr: 4
history_archive: docs/archive/PROJECT_STATE.20260803.superseded.md
tags: [crypto-futures, mission-08, development, operation, llm-wiki]
sources:
  - artifacts/forward/runtime_ledger.jsonl
  - artifacts/results
  - DECISIONS.md
  - log.md
---

# Estado vigente — Crypto Futures Autonomous Alpha

**Esta es la única autoridad del estado actual.** Los contratos (`CLAUDE.md`, `AGENTS.md`)
son permanentes y no contienen estado. `index.md` sólo enruta. La historia detallada vive en
[[log]], en las páginas de `wiki/` y en los artefactos; la versión previa de este archivo
—293 líneas, 123 KB— se conserva verbatim en
`docs/archive/PROJECT_STATE.20260803.superseded.md`, marcada no canónica.

## 1. Objetivo actual

Llevar el proyecto a un bot de futuros cripto **netamente rentable, robusto y operable**. El
cuello de botella hoy **no es científico**: 38 lineages establecieron que el momentum
transversal sobre el panel congelado vale del orden de 7–9% anual a riesgo honestamente
controlado, y el modelo de ejecución, los filtros del venue, la fee y el lag ya están
medidos contra la realidad. Lo que falta es **evidencia prospectiva** y **tamaño de cuenta**.

## 2. Raíz y bóveda canónicas

- Repo y bóveda Obsidian comparten raíz: `C:\Users\israe\Desktop\crypto-futures-autonomous-alpha`; vault id `d9259a688e9cf941`.
- `C:\Users\israe\Desktop\Trading` es laboratorio legado, nunca router de este proyecto.
- `.obsidian/` es local e ignorada por Git. Datasets, credenciales, fills y ledgers grandes
  permanecen fuera de Git.

## 3. Misiones vigentes

Activa: `docs/missions/MISSION_08_CANONICAL_WIKI_RECONCILIATION_AND_PROFIT_ACCELERATION.md`.
Complementarias y no derogadas: MISSION-07 (aceleración operativa), MISSION-06 (postura de
laboratorio y §7 de autoridad Demo/shadow), MISSION-03 (objetivo económico), MISSION-04
(Research OS), `docs/missions/MISSION_05_AUTONOMOUS_LLM_WIKI_IMPLEMENTATION_AND_REPAIR.md`
(wiki incremental). Router: [[Missions]].

## 4. Rama, commit y PR autoritativos

| Campo | Valor |
| --- | --- |
| Rama activa | `codex/mission-03-profitable-operation` |
| PR activo | [#4](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/4) → base `mission/m02-autonomous-multi-horizon-alpha` (OPEN) |
| PR intermedio | [#3](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/3) `mission/m02-autonomous-multi-horizon-alpha` → `main` (OPEN) |
| `main` | **~86 commits por detrás** de la rama activa, 0 por delante |

Rama y PR son estables y se declaran aquí; el commit **no se fija en este archivo** a
propósito, porque un hash escrito a mano es exactamente la clase de dato que se queda obsoleto
al siguiente commit. Se obtiene con `git rev-parse --short HEAD`.

**No empieces desde `main`.** Todo el trabajo de MISSION-03 en adelante vive en la rama activa
detrás de dos PR encadenados sin fusionar.

## 5. Candidato operativo actual

**Lineage-035 — concentración de legs.** Un solo entero cambiado sobre L024
(`legs_per_side` 4→8) más el gross que ese cambio permite (0.30→0.50).

- **7.49% anual a riesgo honesto**, Sharpe **1.367**, p95 DD de bootstrap **8.64%**; 20/20
  floors. Contra L024: +22.1% de retorno con *menos* riesgo.
- Bate al incumbente en **4/4 orígenes rodantes** y en tres lecturas, dos de ellas libres de
  escala; el Sharpe walk-forward mejora en **ambas** mitades (1.231 / 1.544).
- Warmup **49 días** post-sello → primer día liquidable **~2026-08-21**.
- Estado en el runtime: `OPERATING`, gross 0.50. Detalle en [[Lineage 035 - Leg Concentration]].

Estado epistémico, sin adornos: **TRAIN-informed**, como todo candidato de este proyecto. La
regla honesta de riesgo es «mayor gross cuyo p95 bootstrap de DD ≤ 10%»; los titulares sin
esa corrección sobreestiman 30–37%.

**Haircut de expectativa forward, medido (MISSION-08 Fase B):** **7 de los 40 nombres
congelados ya no cotizan** post-sello. Re-rankeando el libro sólo sobre los 33 supervivientes,
la retención cruda es 77.3% y la **retención a riesgo honesto 62.1% — 4.65% contra 7.49%**. El
mecanismo **no** es amplitud (las campañas caen 1.9%) sino **calidad de selección: −22.6% de PnL
por campaña**. `FTMUSDT` solo aportaba **24.6% del PnL total** y es uno de los dos nombres donde
el modelo de costes **subcobra**. Si los nombres de reemplazo se comportan como los
supervivientes, la economía forward está más cerca de **5–6%** que de 7.49%. La medida está
sesgada en ambas direcciones y así se declara; ver
[[artifacts/results/m08_forward_universe_survival_and_delisting_exposure|supervivencia y exposición a delistings]].
**Lo que no cambia:** nada mejor es live-eligible, y restringir el universo o subir legs sería
ajustar a una propiedad de la ventana viva. El margen de diseño de hecho **mejora** forward: 33
nombres vivos simultáneos dan 20 efectivos/día, así que 8 legs demandan 16 de 20 (ratio 0.800
contra 0.881 en TRAIN). **Dos hallazgos compensan en parte:** la continuidad es fuerte —el top-20
forward acumula 1,258 de 1,827 días de membresía TRAIN (69%) contra 358 de los 13 restantes, y
sólo ZECUSDT tiene historia fina— y **los dos nombres donde el modelo de costes subcobra
(FTMUSDT, TRBUSDT) quedan fuera del libro forward**, así que esa optimismo concreto no está vivo
hacia adelante. El haircut de delisting y el optimismo de costes caen sobre **los mismos
nombres**.

## 6. Benchmark científico actual

**Lineage-028 — hold dependiente del estado**: 9.24% a riesgo igualado, Sharpe 1.534,
walk-forward 1.419/1.720. Es el mejor libro medido y **no es live-eligible**: exige 281 días
de historia post-sello (elegible ~2027-04), y ese warmup quedó **refutado como reducible por
cuatro vías independientes**. `L026 + 8 legs` (9.20%, Sharpe 1.451) queda casi empatado con
un mecanismo más simple; tampoco es live-eligible. Ver [[Lineage 028 - State Dependent Hold]].

L035 **no** bate a L028. Lo que entrega es el mejor libro que **sí puede operarse hoy**.

## 7. Evidencia prospectiva disponible

- Ledger encadenado `artifacts/forward/runtime_ledger.jsonl`: **4 entradas** (2
  `RECONCILIATION`, 2 `HEALTH`), cadena **verificada**, head `c206ba13…`.
- Store post-sello: **111 objetos 1d + 111 15m**, verificados por checksum, sello mínimo
  `2026-07-01`.
- `artifacts/forward/prediction_log.jsonl` intacto como evidencia previa; el ledger lo
  sustituye hacia adelante.
- **PnL prospectivo liquidado: ninguno todavía.** Ningún candidato ha alcanzado warmup. Los
  **−$180.17** de dos días que este archivo reportó una vez están **RETRACTADOS**: se
  produjeron con la regla de universo permisiva y una serie de volatilidad calculada sobre
  el universo equivocado.

## 8. Runtime y canary

- `runtime/` opera contra datos públicos post-sello. Comparte el motor del backtest
  (`tools/claude_l021_independent_replay.py`) en vez de reimplementarlo.
- Tarea programada `CryptoFuturesShadowRuntime`, diaria 07:00, ya corrió con resultado 0. Se
  retira con `Unregister-ScheduledTask -TaskName CryptoFuturesShadowRuntime`.
- Invariantes en código: guard del sello levanta `SealViolation` antes de `2026-07-01`;
  `ORDER_SUBMISSION_ENABLED = False` y `submit_order` levanta siempre; sólo GET de una
  allowlist explícita; mainnet ausente por construcción; secretos nunca salen a log,
  artefacto, ledger, excepción ni stdout. Kill switch disponible y hoy en `false`.
- Ruta de órdenes completa y verificada: a **$100,000 son 128/128 órdenes hijas enviables**;
  al saldo real de Demo (**$4,996.30**) son **0/128**.
- **Permisos de la cuenta Demo: `canTrade: true`**, confirmado por `/fapi/v2/account` y
  `/fapi/v1/accountConfig`, `feeTier 0`, modo one-way. `/fapi/v3/account` **omite el campo** y
  leerlo con default negativo fue un bug propio ya corregido; la afirmación histórica de que
  el venue rehusaba operar queda **retirada** (D-029).
- **$80,000 es el requisito del routing completo de 16 slices, no un piso de cualquier
  validación.** El canary mínimo —un símbolo, una orden consolidada de ~$100, cap duro de
  $200, allowlist de tres símbolos, cierre `reduceOnly`— pasa los filtros al saldo actual y
  está listo. El agente **no lo ejecuta**: enviar órdenes es acción humana.
  Comando exacto: `python tools/claude_canary_execute.py --i-authorize-demo-orders`.
- **Demo valida plumbing y ejecución, no rentabilidad.** Su PnL no es evidencia económica.

Detalle en [[Prospective Runtime]].

## 9. Splits consumidos y sellados

| Split | Estado |
| --- | --- |
| B24 VALIDATION | `CONSUMED_NO_PASS` — prohibido para retuning |
| B10 VALIDATION | `CONSUMED_NO_PASS` — prohibido para retuning |
| SELECTION 2025 (L007) | `CONSUMED_NO_PASS_LINEAGE_CLOSED` bajo freeze `5d591fa4…`; resultado `230ee092da8b72ec31b81e9126ce1f954856594cca87fb2274873779bfabc1ff` |
| B24/B10 TEST y CONFIRMATION | `SEALED_UNOPENED` |
| SELECTION 2026H1 (freeze `cb5fe635…`) | `SEALED_UNACQUIRED_AWAITING_HUMAN_AUTHORIZATION` |
| 2026-07-03 en adelante | **Adquirido legítimamente**: el sello termina en `2026-07-01` exclusivo |
| 2026-01-01 .. 2026-07-01 | **No tocado. No tocar.** |

El freeze `cb5fe635…` nombra los parámetros de **L021** y **no** se redirige a ningún
candidato posterior; redirigirlo sería cambiar el candidato dentro de un freeze. Gastarlo
sigue **desaconsejado**: su poder medido es 13.6–13.7%, así que devolvería `NO_PASS` el ~86%
de las veces aunque nada esté mal. Ver [[Splits and Gates]].

## 10. Gates humanos abiertos

1. **Fills reales en Demo.** Requiere que una persona ejecute el canary, o bien
   fondear a ≥$80k para el routing completo de 16 slices y abrir `ORDER_SUBMISSION_ENABLED`.
   El agente no envía órdenes en ningún caso.
2. **Sello 2026H1 y excepción TradFi.** El usuario los mantuvo cerrados el 2026-08-02 y no se
   re-preguntan. Los 151 instrumentos `TRADIFI_PERPETUAL` del mismo venue quedan como
   oportunidad documentada, bloqueada por falta de historia fuera del sello hasta ~2027.
3. **Reformular cualquier floor congelado** o redirigir un freeze.
4. **Fusionar y proteger `main`.** Fusionar exige decidir sobre PR #3 y #4. Proteger la rama
   es una acción de configuración del repositorio y la deja el agente como gate exacto en vez
   de aplicarla:

   ```bash
   gh api -X PUT repos/israelcervantes31416/crypto-futures-autonomous-alpha/branches/main/protection -f required_pull_request_reviews.required_approving_review_count=0 -F enforce_admins=false -F required_status_checks=null -F restrictions=null
   ```

Mainnet, capital real y cualquier acción irreversible siguen requiriendo autorización humana
explícita.

## 11. Riesgos y limitaciones vigentes

- **Ventaja de composición del universo, sin regla causal que la explique** (riesgo durable,
  material). Ninguna regla de edad + liquidez reproduce el panel congelado de 40 símbolos: la
  mejor llega al 78% del Sharpe del control y 24–38% de las tenencias de cualquier universo
  por regla caen fuera del panel. Que el panel **operase LUNAUSDT durante el colapso de
  Terra** (273 días, último 2022-05-31) y SRMUSDT hasta 2021-10-31 reduce la hipótesis de
  cherry-picking directo por rendimiento realizado, pero **no elimina** sesgos de
  composición, de selección ni survivorship parcial: la lista sigue habiendo sido fijada con
  conocimiento del período y el proyecto no tiene los datos de capitalización que
  probablemente la expliquen. Trátese como sesgo abierto, no como sospecha resuelta. Ver
  [[Universe Composition]] y [[Risks]].
- **Dos de los veinte floors no prueban lo que dicen**: `one_million_zero_capacity_breaches`
  es tautológico bajo el modelo de ejecución físicamente correcto, y
  `maximum_drawdown_fraction` prueba una trayectoria realizada, no una distribución. No se
  modifican: reformular un floor congelado es acto de gobernanza humana.
- **Ningún floor mide sensibilidad a especificación.** L028 recorre Sharpe 0.980–1.532 sobre
  la ventana de percentil de su propio estado.
- **Todos los candidatos son TRAIN-informed.** Ninguno tiene validación fuera de muestra
  limpia. El reality check honesto sobre la búsqueda de horizontes da p=0.030, y 0.083
  cargando también el mapa de scouting.
- **El modelo de costes subcobra en dos nombres** —FTMUSDT y TRBUSDT— que además han sido
  principales contribuyentes de PnL. Un cargo plano no aplica ese haircut.
- **Alcanzar significancia estadística convencional exige ~6 años de datos limpios.** Shadow
  no resolverá la pregunta estadística en ningún plazo útil; sí resuelve ruta de datos,
  fills, participación, funding, reconciliación, outages y pertenencia distribucional.
- **Riesgos operativos no demostrados**: cola de libro, ADL, outages y reconciliación real no
  los prueba un backtest de barras.
- Riesgos de venue, custodia, liquidación y capacidad: [[Risks]], [[Liquidation Risk]],
  [[Capacity and Execution]].

## 12. Siguiente prioridad exacta

1. **Dejar que el runtime alcance el warmup el ~2026-08-21**, cuando L035 y L024 empiezan a
   liquidar en paralelo y producen la primera comparación forward entre candidatos. Corre
   solo por tarea programada; no requiere intervención ni decisión humana.
2. Después, **medir la divergencia acumulada modelo-contra-shadow** conforme crezca el
   ledger. A 60–90 días responde si el PnL shadow pertenece a la distribución del backtest.
3. Trabajo reversible en curso bajo MISSION-08 Fase B; la línea elegida y su estado se
   registran en [[log]] al cierre de cada ronda.

Reanudación en tres comandos:

```bash
python tools/claude_runtime_tick.py --status
```

## 13. Páginas focales y evidencia primaria

- Router: [[index]] · [[log]] · [[Decisions]] · [[Missions]] · [[Schema]]
- Operación: [[Prospective Runtime]] · [[Capacity and Execution]] · [[Splits and Gates]]
- Candidatos: [[Lineage 035 - Leg Concentration]] · [[Lineage 028 - State Dependent Hold]] ·
  [[Lineage 024 - Horizon Ridge]] · [[Lineages]]
- Mecanismo y riesgo: [[Mechanisms]] · [[Universe Composition]] · [[Risks]] ·
  [[Open Questions]]
- Datos: `DATA_CATALOG.json` (catálogo maestro) · [[Datasets]] · [[Sources]]
- Evidencia primaria: `artifacts/freezes/` (contratos predeclarados),
  `artifacts/results/` (resultados con hash), `artifacts/forward/` (ledger y log de
  predicción), `data/` (raw, fuera de Git).
- Prueba de reanudación limpia:
  [[artifacts/results/m08_cold_start_resumption_test|cold start MISSION-08]].
