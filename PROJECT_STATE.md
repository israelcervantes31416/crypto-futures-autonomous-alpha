---
id: crypto-futures-autonomous-alpha-project-state
type: project-state
status: PARADIGM_RESET_APPLIED_CASCADE_MECHANISM_IN_PROSPECTIVE_SHADOW
updated: 2026-08-04
authority: sole-authority-for-current-state
canonical_vault_root: C:\Users\israe\Desktop\crypto-futures-autonomous-alpha
canonical_vault_id: d9259a688e9cf941
operational_candidate: LINEAGE_035_LEG_CONCENTRATION
scientific_benchmark: LINEAGE_028_STATE_DEPENDENT_HOLD
orthogonal_mechanism_in_shadow: LINEAGE_042_MAGNITUDE_GATED_CASCADE
active_branch: mission-09/crypto-opportunity-engine
active_pr: see-section-4
history_archive: docs/archive/PROJECT_STATE.20260803.superseded.md
tags: [crypto-futures, mission-09, development, operation, llm-wiki]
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

Llevar el proyecto a un bot de futuros cripto **netamente rentable, robusto y operable**.

**MISSION-09 cambió el centro del proyecto por mandato del usuario** (D-038): deja de ser un
fondo transversal diario que optimiza retorno anual moderado sobre un universo casi fijo, y pasa
a ser un motor oportunista, multidireccional y multihorizonte. La pregunta central es dónde existe
**ahora** una distribución suficientemente asimétrica para asumir riesgo, qué mecanismo la genera
y cómo se explota neta de costes. **Nada de la evidencia previa se invalida:** L035 sigue siendo el
candidato operativo y ahora también el **control económico** contra el que toda arquitectura nueva
debe demostrar valor.

Sobre la familia transversal el cuello de botella sigue sin ser científico —38 lineages la fijaron
en 7–9% anual a riesgo honesto, con ejecución, filtros, fee y lag medidos contra la realidad— y lo
que falta es **evidencia prospectiva** y **tamaño de cuenta**.

Sobre la familia **nueva** el cuello de botella sí es estadístico y está cuantificado: el mecanismo
de agotamiento de cascadas produce 84 operaciones en cinco años, y eso no paga una búsqueda de 289
estrategias. Sólo evidencia forward lo resuelve, y ya se está acumulando.

## 2. Raíz y bóveda canónicas

- Repo y bóveda Obsidian comparten raíz: `C:\Users\israe\Desktop\crypto-futures-autonomous-alpha`; vault id `d9259a688e9cf941`.
- `C:\Users\israe\Desktop\Trading` es laboratorio legado, nunca router de este proyecto.
- `.obsidian/` es local e ignorada por Git. Datasets, credenciales, fills y ledgers grandes
  permanecen fuera de Git.

## 3. Misiones vigentes

Activa: `docs/missions/MISSION_09_CRYPTO_OPPORTUNITY_ENGINE_PARADIGM_RESET.md`.
Complementarias y no derogadas: MISSION-08 (**cerrada, fusionada y verificada en `main`**;
no se reabre), MISSION-07 (aceleración operativa), MISSION-06 (postura de laboratorio y §7 de
autoridad Demo/shadow), MISSION-03 (objetivo económico), MISSION-04 (Research OS),
`docs/missions/MISSION_05_AUTONOMOUS_LLM_WIKI_IMPLEMENTATION_AND_REPAIR.md` (wiki incremental).
Router: [[Missions]].

## 4. Rama, commit y PR autoritativos

| Campo | Valor |
| --- | --- |
| Rama activa | `mission-09/crypto-opportunity-engine` |
| PR activo | [#7](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/7) — MISSION-09 hacia `main`, `OPEN` |
| `main` | **contiene íntegramente** MISSION-01…MISSION-08. Es la base correcta desde ahora |
| PR [#4](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/4) | `MERGED` 2026-08-04 (`codex/mission-03-profitable-operation` → `mission/m02-…`) |
| PR [#3](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/3) | `MERGED` 2026-08-04 (`mission/m02-…` → `main`) |

**Cierre canónico hecho: `main` ya es la autoridad.** `main` contiene la rama previa por completo
(0 commits ausentes) y las ramas antiguas se conservan como punteros de procedencia, sin borrar.
**Empieza desde `main`.** Verificado una sola vez en MISSION-09 Track A: la rama activa es idéntica
a `origin/main`; el `main` **local** puede estar obsoleto, así que el remoto es la autoridad.

El commit **no se fija aquí** a propósito: un hash escrito a mano es la clase de dato que caduca al
siguiente commit. Se obtiene con `git rev-parse --short HEAD`.

## 5. Candidato operativo actual

**Lineage-035 — concentración de legs.** Un solo entero cambiado sobre L024
(`legs_per_side` 4→8) más el gross que ese cambio permite (0.30→0.50).

- **7.49% anual a riesgo honesto**, Sharpe **1.367**, p95 DD de bootstrap **8.64%**; 20/20
  floors. Contra L024: +22.1% de retorno con *menos* riesgo.
- Bate al incumbente en **4/4 orígenes rodantes** y en tres lecturas, dos de ellas libres de
  escala; el Sharpe walk-forward mejora en **ambas** mitades (1.231 / 1.544).
- Warmup **49 días** post-sello → primer día liquidable **~2026-08-21**.
- Estado en el runtime: `OPERATING`, gross 0.50. Detalle en [[Lineage 035 - Leg Concentration]].

Estado epistémico: **TRAIN-informed**, como todo candidato aquí. La regla honesta de riesgo es
«mayor gross cuyo p95 bootstrap de DD ≤ 10%»; sin esa corrección los titulares sobreestiman 30–37%.

**Universo forward y delistings (MISSION-08, cerrada).** **7 de los 40 nombres congelados ya no
cotizan** post-sello (EOS, FTM, LUNA, MKR, SRM, WAVES, XEM). El margen de diseño forward **iguala**
al del régimen que importa —post-2020 el ratio de demanda de 8 legs ya era 16/20 = 0.800, idéntico
a forward— y lo que protege es el **pool**: 33 imprimiendo contra un cap de 20, así que caben **13
delistings más** antes de que el cap deje de morder. Continuidad fuerte con el backtest (69% de los
días de membresía TRAIN). Los dos nombres donde el modelo de costes subcobra, FTMUSDT y TRBUSDT,
**no entran en el libro forward**. Detalle, correcciones y las dos retractaciones asociadas en
[[Forward Universe Operability]], [[Universe Composition]], D-035, D-036 y [[log]]. Lo que sobrevive
de la retractación, sin cifra agregada detrás: `FTMUSDT` aportaba **24.6% del PnL total** y ya no es
operable.

**Riesgo estructural de primer orden:** los nombres elegibles/día gobiernan la economía de este
libro (**r = +0.919**) con un piso mecánico en 2 × legs. Bajo el piso la retención cae a 0.323
contra 0.898 por encima. El runtime registra la holgura en cada intent y en cada `HEALTH`.

**Regla de universo del runtime: defecto material corregido** (D-036). El 93.6% de acuerdo con el
array congelado **no era equivalencia económica** —5.78% contra 7.49%—; faltaban ≥90 días de historia
de listado y haber impreso toda la ventana de ranking, recuperadas contra el array como ground truth
**sin consultar PnL**. Forward el gate es **no-op**; lo que arregla es la **fidelidad del backtest**.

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

- **Lineage-041 `NO_PASS`**: siete de ocho cláusulas de C1 fallan, alpha t **−2.98**, p 0.9935
  contra `FLAT`. **La causa fue el sizing, no el mercado** (D-039).
- **Lineage-042** corrige gate y sizing: **+9.41% anual**, Sharpe **1.119**, p95 bootstrap DD
  **9.27%** dentro del presupuesto, racha perdedora más larga **2 días**, **1.574×** compuesto,
  **alpha +10.42%/año con t +2.78** contra el panel y contra BTC, `beta_panel −0.0115`. Positivo en
  ambas mitades y en los cinco años. Controles: `UNGATED` +0.25% (el gate es **37×** el resultado),
  `RISK_PARITY_GATED` +1.45%, `SIGN_FLIPPED` **−12.14%**, y el evento bate los **200** sorteos de
  barra aleatoria. **Casi insensible al coste:** +5.6% todavía a **160bp**.
- **`NO PROMOCIONA`**, y no se buscó un criterio más débil después de verlo. Falla la cláusula (h):
  **84 operaciones en cinco años no pagan una búsqueda de 289 estrategias.** p = 0.985 en medias
  crudas, 0.598 studentizado, y Bonferroni exige t ≈ 3.8 contra 2.31 observada. Veredicto
  predeclarado `ECONOMICALLY_PROMISING_STATISTICALLY_UNDERPOWERED`.
- **`ATENUACIÓN OBLIGATORIA DEL TITULAR` — el edge decae de forma monótona** (D-042). El +9.41% es
  un promedio de cinco años que **no** describe el régimen reciente: **2021 +26.9% (Sharpe 1.93),
  2022 +12.8%, 2023 +2.2%, 2024 +1.8% (0.40)**; por mitades **+14.35%/1.387 contra +1.99%/0.498**.
  En los dos últimos años vale ~2% anual, aproximadamente nada frente a fricción no modelada. Es lo
  que una **prima por liquidez** debe hacer al mejorar el market making, así que la lectura honesta
  es **mecanismo real y probablemente en vías de arbitraje**. **Refuerza** el no-promocionar.
- El **espejo SQUEEZE es negativo** en las doce combinaciones. Predicho en el contrato y cerrado.

**Riesgo abierto propio de esta familia:** es una **segunda pasada sobre TRAIN gastado** —el gate y
la regla de tamaño se informaron con la misma ventana— y el panel de 40 **excluye** los nombres
delgados donde las cascadas son mayores, lo que probablemente **subestima la magnitud** y
**sobrestima la operabilidad**.

## 7. Evidencia prospectiva disponible

- Ledger encadenado `artifacts/forward/runtime_ledger.jsonl`: **15 entradas** (6
  `RECONCILIATION`, 6 `HEALTH`, **3 `CASCADE_DECISION`**), cadena **verificada**. El head no se
  fija aquí a propósito: se obtiene con `python tools/claude_runtime_tick.py --verify`.
- Store post-sello: **148 objetos 1d + 148 15m**, verificados por checksum, sello mínimo
  `2026-07-01`.
- **Sleeve prospectivo de cascadas activo** (`runtime/cascade_sleeve.py`), en el **mismo** tick
  programado y el **mismo** ledger. Cada decisión —tomada o `FLAT`— se compromete **antes de que el
  resultado sea conocible**; las liquidaciones llegan en entradas posteriores, así que la cadena
  hace **detectable** el back-dating. Umbral del gate **congelado** en el valor terminal de TRAIN
  (percentil 80 = 10.8142%). Warmup 30 días: primer día decidible **2026-07-31**. Primeras 3
  decisiones registradas, las tres por debajo del gate — una decisión `FLAT` declarada de antemano
  también es evidencia. **Sin ruta de órdenes**, fijado por test.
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
4. **Proteger `main` — bloqueado por el PLAN del repositorio, no por permisos.** Fusionar ya está
   hecho (PR #4 y #3 `MERGED`). La protección **no** es un gate de permisos: el token tiene
   `admin: true`. Es un límite de facturación — el repo es **privado** y tanto
   `branches/main/protection` como la API de `rulesets` devuelven **HTTP 403: «Upgrade to GitHub
   Pro or make this repository public»**. Probadas ambas vías, las dos rechazadas.

   Requiere decisión humana entre dos opciones, y el agente **no toma ninguna**: hacer público el
   repositorio publicaría todo el registro de investigación, que es irreversible en la práctica.
   **Opción A** — subir a GitHub Pro y ejecutar `gh api -X PUT
   repos/israelcervantes31416/crypto-futures-autonomous-alpha/branches/main/protection --input
   .github/main-protection.json`. **Opción B** — hacer público el repositorio.

   **No hay CI** y exigir un check inexistente dejaría `main` permanentemente no fusionable, así que
   la verificación la llevan los chequeos focales locales. Detalle y lo probado en [[log]].

Mainnet, capital real y cualquier acción irreversible siguen requiriendo autorización humana
explícita.

## 11. Riesgos y limitaciones vigentes

- **Ventaja de composición del universo: explicada en gran parte como efecto de TAMAÑO, y aún
  abierta en la configuración operativa** (riesgo durable). Lineage-039 encontró que una regla
  causal —rank promedio de *ticket medio* (volumen/número de operaciones) e *inverso de Amihud*
  (volumen por unidad de movimiento de precio), con 200 días de historia exigidos— **reproduce y
  supera ligeramente** al panel congelado a igual número de legs: Sharpe **1.05×** a N=20 con
  **78.4%** de tenencias dentro de los 40, y 1.10× a N=30 — lo contrario de hindsight, porque es
  una propiedad medible en el momento. **Lo que queda abierto:** a **8 legs** —la configuración que
  opera— toda regla pierde (mejor 0.83×) y la dirección se invierte, así que **la ganancia de +22%
  por legs parece propiedad de la composición congelada, no del mecanismo**. El sesgo queda
  **reducido y acotado, no eliminado**: la lista sigue habiendo sido fijada con conocimiento del
  período. La otra mitad de la explicación es el requisito de **≥90 días de historia de listado**
  que la regla congelada contenía — el panel es **majors de alta capitalización con listado
  establecido**. Detalle, la corrección del «78%» a 89.2% y ambas rutas en
  [[Universe Composition]] y D-034.
- **El cap de universo (top-20) y el número de legs quedan VALIDADOS** por L040, un test que podía
  tumbarlos: 9 celdas de cap × legs, ninguna pasa el criterio predeclarado. Diagnóstico que no
  promueve nada: dentro de la familia por regla **10 legs es lo mejor a todo cap**, lo que no
  contradice el acantilado de L035 sino que lo explica — **el invariante es el ratio de demanda,
  no el entero**. Ver [[artifacts/results/m08_universe_cap_and_the_recovered_rule|L040]].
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
  principales contribuyentes de PnL. Un cargo plano no aplica ese haircut. **Matizado por D-040,
  no derogado:** medido contra libros reales, la media-horquilla *cotizada* es mucho más estrecha
  de lo que el proyecto asume (0.02bp en BTCUSDT contra 1.0bp asumidos) y se ensancha sólo ×1.01
  a ×1.34 en el 1% de barras más movidas. Lo que sigue sin medir, y lo que el fallback de 42bp
  suple, es el **impacto** de una orden taker recorriendo un libro que una cascada está consumiendo.
- **Nada de la familia de cascadas es evidencia fuera de muestra en sentido de split.** L042 es una
  segunda pasada sobre TRAIN gastado y su gate y su regla de tamaño se informaron con esa misma
  ventana. Está registrado en su contrato y no se presenta de otra manera.
- **Alcanzar significancia estadística convencional exige ~6 años de datos limpios.** Shadow
  no resolverá la pregunta estadística en ningún plazo útil; sí resuelve ruta de datos,
  fills, participación, funding, reconciliación, outages y pertenencia distribucional.
- **Riesgos operativos no demostrados**: cola de libro, ADL, outages y reconciliación real no
  los prueba un backtest de barras.
- Riesgos de venue, custodia, liquidación y capacidad: [[Risks]], [[Liquidation Risk]],
  [[Capacity and Execution]].

## 12. Siguiente prioridad exacta

1. **Acumular evidencia prospectiva de cascadas.** Corre solo en el tick programado y no requiere
   intervención. Es lo único que puede resolver la cláusula que L042 falló, porque el problema es de
   potencia y TRAIN está gastado. Lo primero que responde —antes de cualquier PnL— es si los eventos
   **disparan al ritmo** que el backtest implica y si la **distribución de dislocaciones** coincide.
   Ritmo forward hasta ahora: 3 eventos en 4 días decidibles (0.75/día) contra 1.38/día en TRAIN;
   muestra demasiado corta para leer nada, y se lee cuando haya ~30 días decidibles.
2. **Dejar que el runtime diario alcance el warmup el ~2026-08-21**, cuando L035 y L024 empiezan a
   liquidar en paralelo y producen la primera comparación forward entre candidatos.
3. Después, **medir la divergencia acumulada modelo-contra-shadow** conforme crezca el
   ledger. A 60–90 días responde si el PnL shadow pertenece a la distribución del backtest.
4. **Vigilar la holgura de elegibilidad** en cada `HEALTH` del ledger. Es la variable dominante
   (r = +0.919) y ahora está instrumentada; forward hay ~4 nombres de margen y 13 delistings de
   colchón antes de que el cap de top-20 muerda.
5. Trabajo reversible bajo MISSION-09 Track D; cada ronda se registra en [[log]]. **Vías abiertas
   con prior real y sin gate humano, en orden de valor esperado:**
   - **Continuación, squeeze y expansión de volatilidad sobre la misma maquinaria de eventos.** El
     universo point-in-time, la detección, las etiquetas de primer paso, el replay de portafolio y
     el objeto de oportunidad ya existen, así que cada mecanismo nuevo cuesta un contrato y una
     corrida. Es la vía de mayor valor esperado por unidad de esfuerzo que queda.
   - **Cascadas en nombres delgados.** El panel de 40 excluye precisamente donde el mecanismo debería
     ser mayor. `usdm_daily_full_universe_396` ya existe a diario; haría falta adquirir 15m para un
     subconjunto. Datos públicos, read-only, sin gate humano.
   - **Aplicar D-039 a los libros existentes.** Si la paridad de riesgo invierte el alpha en un
     mecanismo convexo, conviene comprobar si alguna decisión de tamaño de la familia transversal
     sufre una versión más leve del mismo defecto. Contrato nuevo obligatorio.
   - **El ratio de demanda como invariante, no el entero** (herencia de MISSION-08). L040 mostró que
     10 legs es el mejor conteo a todo cap dentro de la familia por regla, y que L035 lo descartó por
     ratio 1.10 y no por el conteo. Exige un comparador apples-to-apples sobre la regla recuperada.
   - Ningún backtest adicional cambia la decisión de operar; eso lo decide el registro forward.

Reanudación en dos comandos:

```bash
python tools/claude_runtime_tick.py --status
```

```bash
python tools/claude_cascade_shadow_tick.py --status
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
  predicción), `data/` (raw, fuera de Git).
- Prueba de reanudación limpia:
  [[artifacts/results/m08_cold_start_resumption_test|cold start MISSION-08]].
