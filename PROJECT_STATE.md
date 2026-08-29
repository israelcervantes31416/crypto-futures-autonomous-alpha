---
id: crypto-futures-autonomous-alpha-project-state
type: project-state
status: ARCHIVED_ENGINEERING_AND_ECONOMIC_PRECURSOR
updated: 2026-08-20
authority: sole-authority-for-current-state
canonical_vault_root: .
operational_candidate: null
scientific_benchmark: HISTORICAL_LINEAGE_028
orthogonal_mechanism_in_shadow: HISTORICAL_G021B
active_branch: main
archive_work_branch: archive/final-knowledge-canon
profitable_strategy_demonstrated: false
tags: [crypto-futures, archive, precursor, llm-wiki]
sources:
  - artifacts/forward/runtime_ledger.jsonl
  - artifacts/results
  - DECISIONS.md
  - log.md
---

# Estado terminal — Crypto Futures Autonomous Alpha

Única autoridad actual; `index.md` sólo enruta.

## 0. Cierre GLOBAL-01 — autoridad vigente

Archivo sin misión, candidato, runtime u órdenes activos; `profitable_strategy_demonstrated=false`.
Task legado deshabilitado; ledger local de 40 entradas preservado fuera del commit por metadata
exacta Demo. M11 supersede «canary listo»: faltaba recuperar writes ambiguos. Canon:
[[FINAL_OVERVIEW]], [[ENGINEERING_LINEAGE]], [[ECONOMIC_LINEAGE]], [[CAPABILITY_TRANSFER]] y
[[NEGATIVE_KNOWLEDGE]]. Lo siguiente es el snapshot `a955415`, no instrucción vigente.

## 1. Objetivo actual

Llevar el proyecto a un bot de futuros cripto **netamente rentable, robusto y operable**.

**MISSION-09 cambió el centro del proyecto por mandato del usuario** (D-038): deja de ser un fondo
transversal diario que optimiza retorno anual moderado sobre un universo casi fijo, y pasa a ser un
motor oportunista, multidireccional y multihorizonte. La pregunta central es dónde existe **ahora**
una distribución suficientemente asimétrica para asumir riesgo, qué mecanismo la genera y cómo se
explota neta de costes. **Nada de la evidencia previa se invalida:** L035 sigue siendo el candidato
operativo y ahora también el **control económico** contra el que toda arquitectura nueva debe
demostrar valor.

En la familia transversal el cuello no es científico —38 lineages la fijaron en 7–9% anual a riesgo
honesto— sino **evidencia prospectiva** y **tamaño de cuenta**. En la familia **nueva** es estadístico
y cuantificado: 84 operaciones no pagan una búsqueda de 289 estrategias.

**Corrección económica D-073:** 10× es la frontera del sistema completo, no un hurdle local para
cada sleeve o estado. Las señales agresivas aspiran a ≥+10% neto medio realizado sobre toda su
distribución; un componente menor puede conservarse si mejora materialmente la geometría o aporta
independencia. G019/G020 conservan sus resultados contractuales, pero no cierran DEVELOPMENT.

## 1bis. Criterio económico de promoción

**Mandato humano vigente, D-073.** El sistema completo persigue equity ≥10× en ~12 meses sin
leverage. El conjunto de señales agresivas aspira a ≥+10% neto medio realizado sobre winners,
losers, invalidaciones, costes, missed fills y tails; no es target obligatorio por trade. Todo
componente debe tener expectativa neta positiva o utilidad portfolio demostrable, costes y ruina
medidos, y no usar leverage para maquillar una señal débil. Los audits F1/F3 de D-043–D-049 conservan
su resultado histórico bajo aquellos contratos, pero ya no son el gate global de componentes.

## 2. Raíz y bóveda canónicas

- Raíz de repo y bóveda: `C:\Users\israe\Desktop\TradingArchive\repositories\crypto-futures-autonomous-alpha`; vault `d9259a688e9cf941`.
- `C:\Users\israe\Desktop\Trading` es el router global de prior art, no de este archivo.
- `.obsidian/` es local e ignorada por Git. Datasets, credenciales, fills y ledgers grandes quedan
  fuera de Git.
- **D-075:** las descargas reutilizables se resuelven sólo desde
  `$env:TRADING_DATA_ROOT\Downloaded`; `data/` conserva exclusivamente derivados y evidencia
  proyecto-local. Inventario y verificación: `artifacts/data_migration/`.

## 3. Misiones vigentes

Activa: **`docs/missions/MISSION_12_GREENFIELD_PROFITABLE_CRYPTO_FUTURES_BOT.md`** — mandato directo
del usuario, `mode: GREENFIELD_ECONOMIC_RESET`. Construcción económica desde primeros principios: sin
quedar atada a L035, cascadas, reversión ni ranking transversal; reutilización **sólo** tras un REUSE
GATE explícito; evidencia y negativos **preservados** como memoria adversarial. **No se declara
completa mientras `profitable_strategy_demonstrated=false`.** MISSION-09 pasa a antecedente: su floor
(§1bis) **sigue vigente** como gate. MISSION-10 y MISSION-11 `PASS`, fusionadas, no se reabren.
Complementarias: MISSION-08 (cerrada), MISSION-07, MISSION-06 (§7 Demo/shadow), MISSION-03…05.
Router: [[Missions]].

**Lo que MISSION-12 hereda como memoria adversarial**, no como arquitectura:

- **No hay leakage, comprobado empíricamente** (D-050…D-053, [[Execution Stack Sources]]): invarianza
  por truncamiento **bit-exacta** sobre 4.6M valores; la de longitud de historia falla bitwise y es
  **decision-invariante** por punto flotante. **Precondición del canary** (D-052): separar «respondió»
  de «resultado desconocido» y persistir los IDs de órdenes hijas **antes** de enviarlas. TradingAgents
  **rechazado** como señal (D-053).
- **El apalancamiento multiplica `(bruto − coste)`, no el edge** (D-047,
  [[Leverage Cannot Buy The Floor]]): el floor exige **m\*(L) = 0.10/L + c**, que tiende al **coste**.
  **0 de 32 celdas positivas.** Ninguna estrategia se rescata subiendo `L`.

## 4. Rama, commit y PR autoritativos

| Campo | Valor |
| --- | --- |
| Rama activa | `mission-12/adaptive-challenger` — MISSION-12 continúa; migración de descargas reutilizables integrada sin alterar su estado científico |
| PRs abiertos | [#13](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/13) — MISSION-12 |
| PR `MERGED` 2026-08-09 | [#14](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/14) — almacén compartido de datos descargados |
| PRs `MERGED` 2026-08-05 | [#7](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/7) paradigma, floor, L041–L043 y sleeve · [#8](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/8) L044/L045 · [#9](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/9) MISSION-10 y L046 · [#10](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/10) MISSION-11 · [#11](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/11) coste medido, D-054/D-055 |
| `main` | **contiene íntegramente** MISSION-01…MISSION-11: floor, L041–L046, sleeve, invariantes de leakage y el coste medido. Base correcta y única |

**Autoría Git (D-057, mandato del usuario).** Todo commit, merge, PR, rama, título, cuerpo, log y
metadato se atribuye **exclusivamente al usuario**, con su identidad configurada. El #11 se fusionó
**en local** con `--no-ff` para que autor y committer fueran esa identidad, no la del servidor.

El commit **no se fija aquí** a propósito: un hash a mano caduca al siguiente commit. Se lee con
`git rev-parse --short HEAD`.

## 5. Candidato operativo actual

**Lineage-035 — concentración de legs.** Un solo entero cambiado sobre L024
(`legs_per_side` 4→8) más el gross que ese cambio permite (0.30→0.50).

- **7.49% anual a riesgo honesto**, Sharpe **1.367**, p95 DD de bootstrap **8.64%**; 20/20 floors.
  Contra L024: +22.1% de retorno con *menos* riesgo; bate al incumbente en **4/4 orígenes rodantes** y
  mejora el Sharpe walk-forward en **ambas** mitades (1.231 / 1.544).
- Warmup **49 días** post-sello → primer día liquidable **~2026-08-21**. Runtime: `OPERATING`, gross
  0.50. Detalle en [[Lineage 035 - Leg Concentration]].

**TRAIN-informed**, como todo candidato aquí. La regla honesta de riesgo es «mayor gross cuyo p95
bootstrap de DD ≤ 10%»; sin ella los titulares sobreestiman 30–37%.

**Universo forward y delistings (MISSION-08, cerrada).** **7 de los 40 congelados ya no cotizan**; 33
imprimiendo contra un cap de 20, así que caben **13 delistings más**. FTMUSDT y TRBUSDT quedan **fuera
del libro forward**. **Riesgo de primer orden:** los nombres elegibles/día gobiernan esta economía
(**r = +0.919**) con piso en 2 × legs, registrado en cada intent y `HEALTH`. La regla de universo tuvo
un **defecto material ya corregido** (D-036). Detalle y las dos retractaciones en
[[Forward Universe Operability]], [[Universe Composition]], D-035 y D-036.

## 6. Benchmark científico actual

**Lineage-028 — hold dependiente del estado**: 9.24% a riesgo igualado, Sharpe 1.534,
walk-forward 1.419/1.720. Es el mejor libro medido y **no es live-eligible**: exige 281 días
de historia post-sello (elegible ~2027-04), y ese warmup quedó **refutado como reducible por
cuatro vías independientes**. `L026 + 8 legs` (9.20%, Sharpe 1.451) queda casi empatado con
un mecanismo más simple; tampoco es live-eligible. Ver [[Lineage 028 - State Dependent Hold]].

L035 **no** bate a L028. Lo que entrega es el mejor libro que **sí puede operarse hoy**.

## 6bis. Mecanismo ortogonal nuevo — agotamiento de cascadas (MISSION-09)

**Primer mecanismo del proyecto que no decide una vez al día y no es transversal.** Decide sobre un
**evento** a 15 minutos, por símbolo, por primer paso. Detalle en [[Cascade Exhaustion]]; decisiones
durables D-038…D-042.

- **L041 `NO_PASS`** (7 de 8 cláusulas, alpha t −2.98); **la causa fue el sizing** (D-039). **L042**,
  con gate y sizing corregidos: **+9.41% anual**, Sharpe 1.119, p95 DD 9.27%, **alpha +10.42%/año t
  +2.78** contra panel y BTC; `UNGATED` +0.25%, `SIGN_FLIPPED` −12.14%; casi insensible al coste
  (+5.6% a 160bp). El espejo SQUEEZE es negativo y queda cerrado.
- **L044/L045: REPLICA** en 166 símbolos nunca vistos y en el universo causal de 206 (D-045, D-046,
  [[Thin Stratum Replication]]): selección point-in-time por volumen rezagado, 20 deslistados
  conservados, **sin filtro de supervivencia**, regla congelada. **Pero la economía empeora al
  ampliar**: +2.29% anual, **mitades +5.21% / −2.08%**, endureciendo la decadencia de D-042.
- **`NO PROMOCIONA`, por tres razones independientes:** (a) 84 operaciones no pagan una búsqueda de
  289 estrategias; (b) **F3 del floor** (§1bis); (c) **el edge decae** (2021 +26.9% → 2024 +1.8%), así
  que la lectura honesta es **mecanismo real y probablemente en vías de arbitraje** (D-042).
  **Riesgo abierto:** quinta pasada sobre TRAIN gastado.

## 6ter. Componente nuevo — transmisión de liquidación directa COIN-M → USD-M

**G021B es componente material, no promoción:** en 127 días pseudo-OOS, 45 trades, equity 1.03945×,
+0.922% medio (+0.415% a 84bp), DD 1.60% y ES95 −0.958%. Añadió +11.12pp/año de log-growth a L035
con correlación −0.033. Falla estabilidad, ES combinado y muestra agresiva; no se extrapola.

G022–G024/G026 ubican el valor **post-evento**, sin hedge. G025A `OPERATING`: evento UM/CM
capturado; sin órdenes ni PnL. D-074.

## 7. Evidencia prospectiva disponible

- Ledger `artifacts/forward/runtime_ledger.jsonl`: **20 entradas** (8 `RECONCILIATION`, 8 `HEALTH`,
  **4 `CASCADE_DECISION`**), cadena **verificada**. El head no se fija aquí: se lee con
  `python tools/claude_runtime_tick.py --verify`.
- Store post-sello verificado, sello mínimo `2026-07-01`.
- **Sleeve prospectivo de cascadas activo** (`runtime/cascade_sleeve.py`), en el **mismo** tick
  programado y el **mismo** ledger. Cada decisión —tomada o `FLAT`— se compromete **antes de que el
  resultado sea conocible**, así que la cadena hace **detectable** el back-dating. Umbral **congelado**
  en el terminal de TRAIN (percentil 80 = 10.8142%). Warmup 30 días, primer día decidible
  **2026-07-31**; 4 decisiones, las cuatro bajo el gate — un `FLAT` predeclarado también es evidencia.
  **Sin ruta de órdenes**, con test.
- `artifacts/forward/prediction_log.jsonl` intacto como evidencia previa; el ledger lo sustituye.
- **PnL prospectivo liquidado: ninguno todavía.** Ningún candidato ha alcanzado warmup. Los
  **−$180.17** de dos días que este archivo reportó una vez están **RETRACTADOS**: regla de universo
  permisiva y volatilidad calculada sobre el universo equivocado.
- **Forced flow directo G025A:** stream público read-only `CONNECTED`, primer snapshot in-universe
  persistido; resultado económico `PENDING` porque todavía no existe warmup/resolución G021B. Estado
  vivo: `data/forward/g025_force_orders/state.json`; raw append-only fuera de Git.

## 8. Runtime y canary

- `runtime/` opera contra datos públicos post-sello y comparte el motor del backtest
  (`tools/claude_l021_independent_replay.py`) en vez de reimplementarlo. Tarea programada
  `CryptoFuturesShadowRuntime`, diaria 07:00; se retira con
  `Unregister-ScheduledTask -TaskName CryptoFuturesShadowRuntime`.
- Invariantes en código: guard del sello levanta `SealViolation` antes de `2026-07-01`;
  `ORDER_SUBMISSION_ENABLED = False` y `submit_order` levanta siempre; sólo GET de una allowlist
  explícita; mainnet ausente por construcción; secretos nunca salen a log, artefacto, ledger,
  excepción ni stdout. Kill switch disponible y hoy en `false`.
- Ruta verificada: a **$100,000 son 128/128 órdenes hijas enviables**; al saldo real de Demo
  (**$4,996.30**) son **0/128**. **`canTrade: true`**, `feeTier 0`, one-way; la afirmación de que el
  venue rehusaba operar quedó **retirada** (D-029).
- **$80,000 es el requisito del routing de 16 slices, no un piso de validación.** El canary mínimo
  —un símbolo, ~$100, cap duro de $200, allowlist de tres, cierre `reduceOnly`— pasa los filtros al
  saldo actual y está listo. El agente **no lo ejecuta**: enviar órdenes es acción humana. Comando:
  `python tools/claude_canary_execute.py --i-authorize-demo-orders`.
- **Demo valida plumbing y ejecución, no rentabilidad.** Su PnL no es evidencia económica. Detalle
  en [[Prospective Runtime]].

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

El freeze `cb5fe635…` nombra los parámetros de **L021** y **no** se redirige a ningún candidato
posterior. Gastarlo sigue **desaconsejado**: su poder medido es 13.6–13.7%, así que devolvería
`NO_PASS` el ~86% de las veces aunque nada esté mal. Ver [[Splits and Gates]].

## 10. Gates humanos abiertos

1. **G014 — abrir B33 SELECTION 2024.** Contrato congelado; consumiría sensores OI/posicionamiento
   para una prueba incremental, no confirmación económica. Sin autorización permanece cerrado.
2. **Fills reales en Demo.** Requiere que una persona ejecute el canary, o bien
   fondear a ≥$80k para el routing completo de 16 slices y abrir `ORDER_SUBMISSION_ENABLED`.
   El agente no envía órdenes en ningún caso.
3. **Sello 2026H1 y excepción TradFi.** Cerrados por el usuario el 2026-08-02, no se re-preguntan.
   Los 151 `TRADIFI_PERPETUAL` del mismo venue quedan documentados y bloqueados hasta ~2027.
4. **Reformular cualquier floor congelado** o redirigir un freeze.
5. **Proteger `main` — bloqueado por el PLAN del repositorio, no por permisos.** El token tiene
   `admin: true`; es un límite de facturación. El repo es **privado** y tanto
   `branches/main/protection` como `rulesets` devuelven **HTTP 403: «Upgrade to GitHub Pro or make
   this repository public»**. Probadas ambas vías, ambas rechazadas.

   Requiere decisión humana y el agente **no toma ninguna**: hacer público el repositorio publicaría
   todo el registro de investigación, irreversible en la práctica. **Opción A** — GitHub Pro y
   `gh api -X PUT repos/israelcervantes31416/crypto-futures-autonomous-alpha/branches/main/protection
   --input .github/main-protection.json`. **Opción B** — hacerlo público.

   **No hay CI**, y exigir un check inexistente dejaría `main` no fusionable, así que la verificación
   la llevan los chequeos focales locales. Detalle en [[log]].

Mainnet, capital real y cualquier acción irreversible siguen requiriendo autorización humana
explícita.

## 11. Riesgos y limitaciones vigentes

- **Ventaja de composición del universo: en gran parte efecto de TAMAÑO, y aún abierta en la
  configuración operativa** (riesgo durable). L039 halló que una regla causal —rank promedio de
  *ticket medio* e *inverso de Amihud*, con 200 días exigidos— **reproduce y supera ligeramente** al
  panel congelado a igual número de legs: Sharpe **1.05×** a N=20 con **78.4%** de tenencias dentro de
  los 40, y 1.10× a N=30; lo contrario de hindsight, porque es medible en el momento. **Abierto:** a
  **8 legs** —la configuración que opera— toda regla pierde (mejor 0.83×) y la dirección se invierte,
  así que **el +22% por legs parece propiedad de la composición congelada, no del mecanismo**. El sesgo
  queda **reducido y acotado, no eliminado**. La otra mitad es el requisito de **≥90 días de listado**
  que la regla contenía: el panel es **majors establecidos**. Detalle y la corrección del «78%» a
  89.2% en [[Universe Composition]] y D-034.
- **El cap de universo (top-20) y el número de legs quedan VALIDADOS** por L040, un test que podía
  tumbarlos: 9 celdas de cap × legs, ninguna pasa el criterio predeclarado. Diagnóstico que no
  promueve nada: dentro de la familia por regla **10 legs es lo mejor a todo cap**, lo que no
  contradice el acantilado de L035 sino que lo explica — **el invariante es el ratio de demanda,
  no el entero**. Ver [[artifacts/results/m08_universe_cap_and_the_recovered_rule|L040]].
- **Dos de los veinte floors congelados no prueban lo que dicen**:
  `one_million_zero_capacity_breaches` es tautológico bajo el modelo de ejecución correcto, y
  `maximum_drawdown_fraction` prueba una trayectoria, no una distribución. No se modifican:
  reformularlos es gobernanza humana. **Ninguno mide sensibilidad a especificación**: L028 recorre
  Sharpe 0.980–1.532 sobre la ventana de percentil de su propio estado.
- **Todos los candidatos son TRAIN-informed**, ninguno con validación fuera de muestra limpia. El
  reality check honesto sobre horizontes da p=0.030, y 0.083 cargando el mapa de scouting.
- **El coste estaba sobreestimado ×1.6–2.7, y aun así la familia de cascadas pierde** (D-054,
  [[Execution Cost At Size]]). Impacto **medido**: a $500 el round trip conservador de los 10 operables
  es **26bp** contra 42bp heredados, con suelo de **13.0bp casi todo fees**, y los libros **no se
  evaporan** (elasticidad **−0.02…−0.07**). Contra **+13.2bp** de bruto sigue siendo pérdida.
- **`REGLA VINCULANTE` — los 26bp son evidencia condicionada, no una constante universal** (D-056,
  mandato del usuario). Se usan **sólo** para los símbolos, tamaños y condiciones de profundidad que la
  medición respalda; **no se extrapolan** a los 206. Donde haya datos se usa **coste por símbolo y por
  tamaño**; donde falten, **supuesto conservador** (42bp). Y se conserva la conclusión: **bajar el
  hurdle no rescató ninguna estrategia anterior**.
- **`RIESGO` — la capacidad es un muro y va contra la intuición** (D-055). Bajo 26bp el máximo operable
  es BTC $3.39M, ETH $1.06M, XRP $28.3k, DOGE $11.4k, ADA/LINK/SOL $7.8k, KAVA $1.9k, WAVES $861,
  SNX $756. A $500 no muerde en 8 de 10; a **$10,000** sólo lo soportan **4 nombres**. Multiplicar la
  cuenta ×20 **divide el universo operable por 2.5**. §1 asumía que más capital ayuda; aquí encarece.
- **Nada de la familia de cascadas es evidencia fuera de muestra en sentido de split**: cuatro pasadas
  sobre el mismo TRAIN gastado, registrado en cada contrato.
- **Significancia convencional exige ~6 años limpios.** Shadow no resuelve la pregunta estadística en
  plazo útil; sí resuelve ruta de datos, fills, participación, funding, reconciliación y outages.
- **Riesgos operativos no demostrados**: cola de libro, ADL, outages y reconciliación real no los
  prueba un backtest de barras. Ver [[Risks]], [[Liquidation Risk]], [[Capacity and Execution]].

## 12. Siguiente prioridad exacta

1. **Frontera humana activa: equity final ≥10× en ~12 meses, neta y sin leverage.** L035 conserva
   su runtime prospectivo inmutable como benchmark, pero su 7.49% anual modelado está dos órdenes de
   magnitud por debajo de la economía buscada y deja de gobernar la prioridad de investigación.
2. **G020 cerrado sólo en su especificación congelada.** El HMM quedó `FLAT` en 973 días porque
   aplicó un hurdle local 10×; sus resultados permanecen válidos, pero no prueban que esos dominios
   o componentes carezcan de valor. Evidencia: D-072/D-073.
3. **G014 permanece cerrado.** Abrir B33 SELECTION sólo probaría un overlay incremental sobre una
   economía de un dígito; ningún survivor reciente justifica gastar el split.
4. **Memoria adversarial vigente:** coste/magnitud y turnover cierran G001–G007; F3 está cerrada dos
   veces. No reabrir sin información genuinamente nueva. Detalle: [[Alpha Memory]], D-049/D-061.
5. **G021B se preserva, no se promociona ni se retunea.** Su +11.12pp marginal y correlación −0.033
   son materialmente útiles; su inestabilidad, ES combinado y media agresiva impiden llamarlo
   challenger. La prioridad exacta es acumular forced orders G025A y resolver la política 2023 sin
   backfill, annualization ni cambios. G022–G024/G026 no se reabren sobre estos mismos 127 días.
6. **DEVELOPMENT continúa en paralelo.** La siguiente fuente debe observar un participante o
   mecanismo ausente —L2/queue, agresión cross-venue o posicionamiento opcional— y superar screening
   de magnitud antes de backtest. No más features/modelos sobre el hazard G026 ni subsets G021B.
7. **Warmup del runtime diario el ~2026-08-21**: L035 y L024 liquidan en paralelo y dan la primera
   comparación forward entre candidatos. Después, **medir la divergencia acumulada
   modelo-contra-shadow**; a 60–90 días responde si el PnL shadow pertenece a la distribución.
8. **Vigilar la holgura de elegibilidad** en cada `HEALTH`: variable dominante (r = +0.919), ya
   instrumentada; forward hay ~4 nombres de margen y 13 delistings de colchón.

Reanudación focal:

```bash
python tools/claude_runtime_tick.py --status
```

```bash
python tools/claude_cascade_shadow_tick.py --status
```

```powershell
Get-Content data/forward/g025_force_orders/state.json -Raw
```

## 13. Páginas focales y evidencia primaria

- Router: [[index]] · [[log]] · [[Decisions]] · [[Missions]] · [[Schema]]
- Operación: [[Prospective Runtime]] · [[Forward Universe Operability]] ·
  [[Capacity and Execution]] · [[Splits and Gates]]
- Candidatos: [[Lineage 035 - Leg Concentration]] · [[Lineage 028 - State Dependent Hold]] ·
  [[Lineage 024 - Horizon Ridge]] · [[Lineages]]
- Mecanismo y riesgo: [[Mechanisms]] · [[Cascade Exhaustion]] · [[Universe Composition]] ·
  [[Risks]] · [[Open Questions]]
- Datos: `DATA_CATALOG.json` (catálogo maestro) · [[Datasets]] · [[Sources]]
- Evidencia primaria: `artifacts/freezes/` (contratos predeclarados),
  `artifacts/results/` (resultados con hash), `artifacts/forward/` (ledger y log de
  predicción), `data/` (derivados y evidencia prospectiva fuera de Git) y
  `$env:TRADING_DATA_ROOT\Downloaded` (fuente de mercado compartida).
- Prueba de reanudación limpia:
  [[artifacts/results/m08_cold_start_resumption_test|cold start MISSION-08]].
