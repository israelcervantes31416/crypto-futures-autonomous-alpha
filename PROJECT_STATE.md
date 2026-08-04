---
id: crypto-futures-autonomous-alpha-project-state
type: project-state
status: LINEAGE_035_OPERATIONAL_CANDIDATE_AWAITING_FORWARD_WARMUP
updated: 2026-08-04
authority: sole-authority-for-current-state
canonical_vault_root: C:\Users\israe\Desktop\crypto-futures-autonomous-alpha
canonical_vault_id: d9259a688e9cf941
operational_candidate: LINEAGE_035_LEG_CONCENTRATION
scientific_benchmark: LINEAGE_028_STATE_DEPENDENT_HOLD
active_branch: mission-09/crypto-opportunity-engine
active_pr: none-yet-branch-is-level-with-main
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
| Rama activa | `mission-09/crypto-opportunity-engine` |
| PR activo | ninguno todavía — la rama está **a nivel de `main`**, 0 commits de diferencia |
| `main` | **contiene íntegramente** MISSION-01…MISSION-08. Es la base correcta desde ahora |
| PR [#4](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/4) | `MERGED` 2026-08-04 (`codex/mission-03-profitable-operation` → `mission/m02-…`) |
| PR [#3](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/3) | `MERGED` 2026-08-04 (`mission/m02-…` → `main`) |

**Cierre canónico hecho: `main` ya es la autoridad.** Los dos PR apilados se fusionaron en orden
—#4 y después #3— con commits de merge para preservar la procedencia granular; `main` contiene la
rama previa por completo (0 commits ausentes) y las ramas antiguas se conservan como punteros de
procedencia, sin borrar. **Empieza desde `main`.** Las ramas nombradas por agente o por
MISSION-03 quedan retiradas de uso.

Rama y PR se declaran aquí; el commit **no se fija en este archivo** a propósito, porque un hash
escrito a mano es exactamente la clase de dato que se queda obsoleto al siguiente commit. Se
obtiene con `git rev-parse --short HEAD`.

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

**Universo forward y delistings (MISSION-08 Fase B).** **7 de los 40 nombres congelados ya no
cotizan** post-sello (EOS, FTM, LUNA, MKR, SRM, WAVES, XEM). Tres cosas medidas, en orden de
importancia:

1. **El margen de diseño forward IGUALA al del régimen que importa** — `CORREGIDO`, antes dije
   que «mejora». El pool congelado imprimió 22.37 nombres/día en 2020 pero **39.76 en 2021** y
   37–40 después, y el universo efectivo fue **exactamente 20.00 todos los años desde 2021**
   porque el cap de top-20 muerde. El 18.17 promedio lo arrastra 2020 solo. Post-2020 el ratio de
   demanda de 8 legs ya era **16/20 = 0.800**, idéntico a forward. Lo que sí protege forward es el
   **pool**: 33 imprimiendo contra un cap de 20, así que caben 13 delistings más antes de que el
   cap deje de morder.
2. **La continuidad con el backtest es fuerte.** El top-20 forward acumula 1,258 de 1,827 días de
   membresía TRAIN (69%) contra 358 de los 13 restantes; sólo ZECUSDT tiene historia fina.
3. **El optimismo de costes se va con los delistings.** Los dos nombres donde el modelo subcobra
   contra libros reales son FTMUSDT y TRBUSDT; el primero no cotiza y el segundo queda en el
   puesto 26, bajo el corte de top-20. **Ninguno entra en el libro forward.**

**`RETRACTADO` — dos afirmaciones propias de esta misma ronda.** (a) Dije que los siete nombres
eran «picks desproporcionadamente buenos»: la curva de atrición aleatoria lo **refuta**, la
pérdida observada cae en el **percentil 38** y es *mejor* que la media aleatoria. (b) Dije que la
economía forward estaría «más cerca de 5–6% que de 7.49%»: ese número salió de una configuración
**más fina que TRAIN y que forward**, y la retención correlaciona **+0.919** con nombres
elegibles/día, así que la medida no es un estimador válido de forward. **Lo que sí sobrevive:**
`FTMUSDT` aportaba +$7,986, **24.6% del PnL total**, y ya no es operable — una pérdida concreta,
sin cifra agregada detrás. Ver
[[artifacts/results/m08_universe_composition_explained_and_a_retraction|composición explicada y retractación]].

**Riesgo estructural nuevo, de primer orden:** los nombres elegibles/día gobiernan la economía de
este libro (**r = +0.919**) con un piso mecánico en 2 × legs. Bajo el piso la retención cae a
0.323 contra 0.898 por encima. El runtime ahora registra la holgura en cada intent y en cada
`HEALTH`.

**`DEFECTO OPERATIVO MATERIAL ENCONTRADO Y CORREGIDO`.** La regla de universo que el runtime
ejecutaba reproducía el array congelado en 93.6% de celdas — y **93.6% de acuerdo no es
equivalencia económica**: a igual cap e igual número de legs daba **5.78% contra 7.49%** y Sharpe
1.187 contra 1.367. La regla congelada llevaba dos condiciones que faltaban: **≥90 días de
historia de listado** y haber impreso todos los días de la ventana de ranking. Recuperadas por
ingeniería inversa contra el array como ground truth (**sin consultar PnL nunca**), el acuerdo
sube a **0.978/0.953** y la economía a **7.45% — 98.1% del hueco cerrado**. La edad de listado se
toma del `onboardDate` del venue, no contando días en el panel, porque un conteo relativo al panel
**nunca** alcanza 90 en 32 días y vaciaría el universo (medido: 0.00 nombres/día). **Valor
honesto:** forward es **no-op** hoy (edad mediana 2,504 días, el gate no muerde a nadie) — lo que
arregla es la **fidelidad del backtest** y por tanto la futura medición modelo-contra-shadow, que
iba a estar sesgada 23% por una razón ajena al alpha y al venue. Detalle en
[[artifacts/results/m08_universe_cap_and_the_recovered_rule|el cap y la regla recuperada]].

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
4. **Proteger `main` — bloqueado por el PLAN del repositorio, no por permisos.** Fusionar ya está
   hecho (PR #4 y #3 `MERGED`). La protección **no** es un gate de permisos: el token tiene
   `admin: true`. Es un límite de facturación — el repo es **privado** y tanto
   `branches/main/protection` como la API de `rulesets` devuelven **HTTP 403: «Upgrade to GitHub
   Pro or make this repository public»**. Probadas ambas vías, las dos rechazadas.

   Requiere decisión humana entre dos opciones, y el agente **no toma ninguna**: hacer público el
   repositorio publicaría todo el registro de investigación, que es una acción externa e
   irreversible en la práctica y no le corresponde al agente.

   - **Opción A — plan de pago.** Subir el repo a GitHub Pro y luego ejecutar:
     ```bash
     gh api -X PUT repos/israelcervantes31416/crypto-futures-autonomous-alpha/branches/main/protection --input .github/main-protection.json
     ```
   - **Opción B — hacer público el repositorio.** Decisión del usuario, no del agente.

   Nota sobre «exigir checks»: **no hay CI configurada** (`gh pr checks` reportó *no checks* en
   ambas ramas y no existe `.github/workflows/`). Exigir un check inexistente dejaría `main`
   permanentemente no fusionable, así que la carga de verificación la llevan hoy los chequeos
   focales locales. Añadir un workflow es trabajo propuesto, no aplicado: consumiría minutos de
   Actions en un repo privado, y además la suite completa necesita `data/`, que está fuera de Git,
   de modo que sólo el subconjunto sin datos (`wiki_lint`, `test_wiki_lint`,
   `test_research_os_contract`) es ejecutable en CI.

Mainnet, capital real y cualquier acción irreversible siguen requiriendo autorización humana
explícita.

## 11. Riesgos y limitaciones vigentes

- **Ventaja de composición del universo: explicada en gran parte como efecto de TAMAÑO, y aún
  abierta en la configuración operativa** (riesgo durable). Lineage-039 encontró que una regla
  causal —rank promedio de *ticket medio* (volumen/número de operaciones) e *inverso de Amihud*
  (volumen por unidad de movimiento de precio), con 200 días de historia exigidos— **reproduce y
  supera ligeramente** al panel congelado a igual número de legs: Sharpe **1.05×** a N=20 con
  **78.4%** de tenencias dentro de los 40, y 1.10× a N=30. Eso es lo contrario de hindsight: es
  una propiedad medible en el momento. **`SUPERSEDIDO`:** el «78% del Sharpe del control» de L038
  comparaba una regla de **4 legs** contra un control de **8 legs**; como-por-como es **89.2%**.
  **Lo que queda abierto:** a **8 legs** —la configuración que opera— toda regla pierde (mejor
  0.83×), y la dirección se invierte: en el panel congelado más legs ayudan, en toda regla más
  legs dañan. **La ganancia de +22% por legs parece propiedad de la composición congelada, no del
  mecanismo**, lo que concentra la dependencia en dos sitios en vez de uno. El sesgo de
  composición, selección y survivorship parcial queda **reducido y acotado, no eliminado**: la
  lista sigue habiendo sido fijada con conocimiento del período. Ver [[Universe Composition]].
  **Segunda mitad de la explicación, hallada por otra vía:** la regla congelada **contenía** un
  requisito de **≥90 días de historia de listado**, recuperado por ingeniería inversa. L038 había
  medido de forma independiente que exigir historia de listado sube el Sharpe de 0.706 a 0.998.
  Dos rutas llegando al mismo factor: el panel congelado es **majors de alta capitalización con
  listado establecido**, y ambas mitades están ahora medidas.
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
3. **Vigilar la holgura de elegibilidad** en cada `HEALTH` del ledger. Es la variable dominante
   (r = +0.919) y ahora está instrumentada; forward hay ~4 nombres de margen y 13 delistings de
   colchón antes de que el cap de top-20 muerda.
4. Trabajo reversible bajo MISSION-08 Fase B; cada ronda se registra en [[log]]. **Vías abiertas
   con prior real y sin gate humano, en orden de valor esperado:**
   - **El ratio de demanda como invariante, no el entero.** L040 mostró que 10 legs es el mejor
     conteo a todo cap dentro de la familia por regla, y que L035 lo descartó por ratio 1.10 y no
     por el conteo. Explotarlo exige un comparador apples-to-apples: L040 corrió sobre un sustrato
     por regla que estaba 23% por debajo del array congelado, defecto ya corregido, así que **la
     superficie cap × legs merece rehacerse sobre la regla recuperada**. Contrato nuevo obligatorio.
   - **Por qué el panel congelado tolera ocho legs y ningún universo por regla lo hace.** Queda como
     la pregunta abierta de mecanismo tras L039/L040.
   - Ningún backtest adicional cambia la decisión de operar; eso lo decide el registro forward.

Reanudación en tres comandos:

```bash
python tools/claude_runtime_tick.py --status
```

## 13. Páginas focales y evidencia primaria

- Router: [[index]] · [[log]] · [[Decisions]] · [[Missions]] · [[Schema]]
- Operación: [[Prospective Runtime]] · [[Forward Universe Operability]] ·
  [[Capacity and Execution]] · [[Splits and Gates]]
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
