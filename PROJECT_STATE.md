---
id: crypto-futures-autonomous-alpha-project-state
type: project-state
status: CASCADE_MECHANISM_REPLICATED_BUT_PROMOTION_ROUTE_CLOSED_BY_F3
updated: 2026-08-05
authority: sole-authority-for-current-state
canonical_vault_root: C:\Users\israe\Desktop\crypto-futures-autonomous-alpha
canonical_vault_id: d9259a688e9cf941
operational_candidate: LINEAGE_035_LEG_CONCENTRATION
scientific_benchmark: LINEAGE_028_STATE_DEPENDENT_HOLD
orthogonal_mechanism_in_shadow: LINEAGE_042_MAGNITUDE_GATED_CASCADE
active_branch: main
active_pr: none-see-section-4
history_archive: docs/archive/PROJECT_STATE.20260803.superseded.md
tags: [crypto-futures, mission-09, development, operation, llm-wiki]
sources:
  - artifacts/forward/runtime_ledger.jsonl
  - artifacts/results
  - DECISIONS.md
  - log.md
---

# Estado vigente — Crypto Futures Autonomous Alpha

**Esta es la única autoridad del estado actual.** Los contratos (`CLAUDE.md`, `AGENTS.md`) son
permanentes y no contienen estado. `index.md` sólo enruta. La historia detallada vive en [[log]], en
`wiki/` y en los artefactos; la versión previa de este archivo se conserva verbatim en
`docs/archive/PROJECT_STATE.20260803.superseded.md`, marcada no canónica.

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

## 1bis. Floor económico vinculante (gate de promoción)

**Mandato del usuario, MISSION-09 §2.3 rev 3, D-043. Vigente desde 2026-08-04.** Toda oportunidad
**agresiva** propuesta para promoción debe cumplir a la vez: **F1** target base ≥ **+10% neto sobre
margen** (`sobre margen = sobre notional × apalancamiento`; a 1× coinciden y 1× es lo que se opera);
**F2** expectativa neta positiva; **F3** **probabilidad calibrada** de target antes de stop —una regla
sin modelo de probabilidad falla por definición—; **F4** pérdidas y ruina medidos; **F5** sin
apalancamiento que maquille una señal débil, comprobado también a 1×.

**Exentos:** L035, L024, L026, L028, coberturas, cierres y sleeves defensivos — **la exención no es
cumplimiento**. **1,000% anual** es stretch aspiracional, **nunca** floor ni criterio.

Ejecutable: `python tools/claude_economic_floor_audit.py`. **Auditoría vigente de L042:** F1 `PASS` al
**100%** (mediana 14.91%, mínimo 10.22%), F2 `PASS`, **F3 `FAIL`**, F4 y F5 `PASS` →
**`FLOOR_NOT_MET`**. Con la cláusula (h) y la decadencia de D-042 son **tres** razones, no una.

**`F3 CERRADA` dos veces.** L045 la falló **con potencia suficiente** (positivos con gate 12 → 1 →
**99** contra 40 declarados) con P1 `PASS`, **P2 `FAIL` (ECE 0.0516)**, P3 `PASS`. Consecuencia
predeclarada sin suavizar (D-046): **F3 fuera de alcance con esta clase de estimador y, siendo gate
duro, cierra la promoción de la familia de cascadas.** MISSION-10 §6.1 reabrió el asunto y el intento
honró el mandato estrechamente; el diagnóstico **acertó** (infraconfianza 2.78× → 1.72×) y **no
bastó** (AUC 0.5698, D-049). **No habrá cuarto intento.** Ver [[Calibrated Event Probability]].

## 2. Raíz y bóveda canónicas

- Repo y bóveda Obsidian comparten raíz: `C:\Users\israe\Desktop\crypto-futures-autonomous-alpha`; vault id `d9259a688e9cf941`.
- `C:\Users\israe\Desktop\Trading` es laboratorio legado, nunca router de este proyecto.
- `.obsidian/` es local e ignorada por Git. Datasets, credenciales, fills y ledgers grandes quedan
  fuera de Git.

## 3. Misiones vigentes

Activa: `docs/missions/MISSION_09_CRYPTO_OPPORTUNITY_ENGINE_PARADIGM_RESET.md` — el motor
oportunista y el floor económico siguen siendo el marco vigente, y §12.1 es su delta abierto.
**MISSION-10 y MISSION-11: `PASS`, ejecutadas, fusionadas y verificadas en `main`**; no se reabren y
ninguna sustituyó a la otra. Complementarias: MISSION-08 (**cerrada y en `main`**), MISSION-07,
MISSION-06 (§7 Demo/shadow), MISSION-03, MISSION-04, MISSION-05. Router: [[Missions]].

**MISSION-11, resultado material** (D-050…D-053, [[Execution Stack Sources]]): nuestra disciplina
anti-leakage era **por construcción** más razonamiento, nunca un test empírico del pipeline completo.
El test de **invarianza por truncamiento** —de freqtrade, GPL, sólo conceptos— pasa **bit-exacto**:
4.6M valores con `max|diff| = 0` y conjunto de eventos idéntico. **No hay leakage.** El de
**longitud de historia** falla bitwise y es **decision-invariante** (cero de 3,558 eventos cambian),
por acumulación en punto flotante, no por información. **Precondición del canary** (D-052): dividir
errores de venue en «respondió» contra «desconocido» y escribir los IDs de órdenes hijas a la cadena
**antes** de enviarlas. TradingAgents **rechazado** como señal (D-053).

**MISSION-10, resultado material** (D-047, [[Leverage Cannot Buy The Floor]]): el floor exige
**m\*(L) = 0.10/L + c**, que tiende al **coste**, no a cero. La **frecuencia es real** (**14.1×** los
eventos del padre) pero el **apalancamiento es falso**: multiplica `(bruto − coste)`, y el bruto es
**+13.2bp** contra **44.3bp** de coste, así que la pérdida escala en `L` (−0.9% a 3×, **−14.5% a
20×**). **0 de 32 celdas positivas.** Fuentes y P-contra-Q en [[External Quant Sources]].

## 4. Rama, commit y PR autoritativos

| Campo | Valor |
| --- | --- |
| Rama activa | `mission-09/impact-at-size` — D-054/D-055, coste medido en vez de asumido |
| PR activo | [#11](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/11) hacia `main`, `OPEN` |
| PRs `MERGED` 2026-08-05 | [#7](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/7) paradigma, floor, L041–L043 y sleeve · [#8](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/8) L044/L045 · [#9](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/9) MISSION-10 y L046 · [#10](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/10) MISSION-11 |
| `main` | **contiene íntegramente** MISSION-01…MISSION-11: floor, L041–L046, sleeve e invariantes de leakage. Base correcta, disponible para Codex |

**`main` es la autoridad y está al día.** Fusionado en orden **#8 → #9 → #10** con autorización del
usuario, revalidando contra `main` entre uno y otro y sin que ninguna actualización intermedia
cambiara contenido. **Empieza desde `main`**, y del remoto: el local se queda obsoleto.

**Ramas: sólo quedan dos.** Por mandato del usuario (2026-08-05) las **seis** fusionadas se borraron
en local y en `origin`; **la política previa de conservarlas como punteros queda SUSTITUIDA**. Se
retienen `main` y `mission-09/impact-at-size` (PR #11 abierto, 2 commits fuera de `main`, worktree).
**Cero commits perdidos**: los 7 tips siguen alcanzables desde `main`, con SHA y restauración en
`artifacts/branch_provenance.json`.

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

## 7. Evidencia prospectiva disponible

- Ledger `artifacts/forward/runtime_ledger.jsonl`: **15 entradas** (6 `RECONCILIATION`, 6 `HEALTH`,
  **3 `CASCADE_DECISION`**), cadena **verificada**. El head no se fija aquí: se lee con
  `python tools/claude_runtime_tick.py --verify`.
- Store post-sello verificado, sello mínimo `2026-07-01`.
- **Sleeve prospectivo de cascadas activo** (`runtime/cascade_sleeve.py`), en el **mismo** tick
  programado y el **mismo** ledger. Cada decisión —tomada o `FLAT`— se compromete **antes de que el
  resultado sea conocible**, así que la cadena hace **detectable** el back-dating. Umbral **congelado**
  en el terminal de TRAIN (percentil 80 = 10.8142%). Warmup 30 días, primer día decidible
  **2026-07-31**; 3 decisiones, las tres bajo el gate — un `FLAT` predeclarado también es evidencia.
  **Sin ruta de órdenes**, con test.
- `artifacts/forward/prediction_log.jsonl` intacto como evidencia previa; el ledger lo sustituye.
- **PnL prospectivo liquidado: ninguno todavía.** Ningún candidato ha alcanzado warmup. Los
  **−$180.17** de dos días que este archivo reportó una vez están **RETRACTADOS**: regla de universo
  permisiva y volatilidad calculada sobre el universo equivocado.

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

1. **Fills reales en Demo.** Requiere que una persona ejecute el canary, o bien
   fondear a ≥$80k para el routing completo de 16 slices y abrir `ORDER_SUBMISSION_ENABLED`.
   El agente no envía órdenes en ningún caso.
2. **Sello 2026H1 y excepción TradFi.** Cerrados por el usuario el 2026-08-02, no se re-preguntan.
   Los 151 `TRADIFI_PERPETUAL` del mismo venue quedan documentados y bloqueados hasta ~2027.
3. **Reformular cualquier floor congelado** o redirigir un freeze.
4. **Proteger `main` — bloqueado por el PLAN del repositorio, no por permisos.** El token tiene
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
  [[Execution Cost At Size]]). El impacto ya está **medido** sobre 168 ficheros `bookDepth`: a $500
  el round trip conservador de los 10 operables es **26bp** contra los 42bp heredados, con suelo de
  **13.0bp casi todo fees** e impacto **0.0bp** en BTC y ETH. Los libros **no se evaporan**:
  elasticidad de profundidad al movimiento **−0.02…−0.07**, así que el ×3 de slippage no tiene apoyo.
  Contra un bruto de **+13.2bp** sigue siendo pérdida —−2.4bp en vez de −29bp—: **ningún veredicto se
  recalcula** y F3 sigue cerrada. Vale para la banda de liquidez medida (banda 1 ≥ ~$690k), **no** para
  nombres más delgados sin sus datos. FTMUSDT y TRBUSDT siguen fuera del libro forward.
- **`RIESGO NUEVO` — la capacidad es el muro y va contra la intuición** (D-055). Bajo 26bp el máximo
  operable es BTC $3.39M, ETH $1.06M, XRP $28.3k, DOGE $11.4k, ADA/LINK/SOL $7.8k, KAVA $1.9k,
  WAVES $861, SNX $756. A $500/operación no muerde en 8 de 10; a **$10,000** —$100k al 10%— sólo lo
  soportan **4 nombres**. Multiplicar la cuenta ×20 **divide el universo operable por 2.5**, justo en
  los nombres delgados. §1 asumía que más capital ayuda; para mecanismos de nombre delgado, encarece.
- **Nada de la familia de cascadas es evidencia fuera de muestra en sentido de split**: cuatro pasadas
  sobre el mismo TRAIN gastado, registrado en cada contrato.
- **Significancia convencional exige ~6 años limpios.** Shadow no resuelve la pregunta estadística en
  plazo útil; sí resuelve ruta de datos, fills, participación, funding, reconciliación y outages.
- **Riesgos operativos no demostrados**: cola de libro, ADL, outages y reconciliación real no los
  prueba un backtest de barras. Ver [[Risks]], [[Liquidation Risk]], [[Capacity and Execution]].

## 12. Siguiente prioridad exacta

1. **Buscar un mecanismo cuyo bruto medio por evento supere 26bp** —no 44bp: D-054 midió el impacto
   y el listón bajó ×1.7–2.7. Sigue siendo consecuencia de D-047 (el apalancamiento no rescata un
   bruto por debajo del coste), pero el umbral honesto es **26bp conservador / 16bp central**, y el
   mejor bruto medido, +13.2bp, está a **factor 2** en vez de a factor 3.4. La maquinaria cubre **206
   símbolos** y cada mecanismo cuesta un contrato y una corrida: **continuación** y **expansión de
   volatilidad** siguen siendo los candidatos, ahora contra un umbral alcanzable.
   **Restricción de D-055:** declarar el notional por operación y comprobarlo contra la tabla de
   capacidad antes de reclamar cualquier neto.
2. **`GATE HUMANO` — F3 quedó cerrada dos veces.** MISSION-10 §6.1 reabrió el asunto y el intento
   honró el mandato estrechamente: un solo cambio, mecanismo distinto, bloque final retenido. El
   diagnóstico acertó (infraconfianza 2.78× → 1.72×) y **no bastó** (D-049). **No habrá cuarto
   intento** salvo instrucción humana explícita que nombre otra clase de estimador.
3. **Acumular evidencia prospectiva de cascadas.** Corre solo en el tick programado. Responde primero
   si los eventos **disparan al ritmo** del backtest y si la **distribución de dislocaciones** coincide;
   se lee a ~30 días decidibles.
4. **Warmup del runtime diario el ~2026-08-21**: L035 y L024 empiezan a liquidar en paralelo y dan la
   primera comparación forward entre candidatos. Después, **medir la divergencia acumulada
   modelo-contra-shadow**; a 60–90 días responde si el PnL shadow pertenece a la distribución del
   backtest.
5. **Vigilar la holgura de elegibilidad** en cada `HEALTH`. Es la variable dominante (r = +0.919), ya
   instrumentada; forward hay ~4 nombres de margen y 13 delistings de colchón.
6. Otras vías reversibles con prior real y sin gate humano, cada ronda registrada en [[log]]:
   **aplicar D-039 a los libros existentes** —si la paridad de riesgo invierte el alpha en un mecanismo
   convexo, comprobar si alguna decisión de tamaño de la familia transversal sufre una versión más
   leve—; y **el ratio de demanda como invariante, no el entero** (herencia de MISSION-08, exige un
   comparador apples-to-apples sobre la regla recuperada). Ambas con contrato nuevo obligatorio.
   Ningún backtest adicional cambia la decisión de operar; eso lo decide el registro forward.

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
