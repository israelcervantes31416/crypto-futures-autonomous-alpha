---
id: project-decisions
type: decisions
status: active
updated: 2026-08-03
sources:
  - PROJECT_STATE.md
  - artifacts/results
---

# Decisiones fundacionales

Router: [[index]] · [[PROJECT_STATE]] · [[Splits and Gates]] · [[Lineages]]

## D-001 — Separación y autoridad

El repositorio nuevo es físicamente independiente de `C:\Users\israe\Desktop\Trading`. El legado es archivo de evidencia de solo lectura. Ningún código, dataset, replay o runtime legado se copia.

## D-002 — Identidad B33

La identidad de cada candidato es el JSON canónico de `{identity,family,parameters}` con claves ordenadas, separadores `(',', ':')`, ASCII y SHA-256. El hash es reconstruido porque los artefactos fuente no tenían hash nativo. Esta reconstrucción no modifica parámetros ni usa resultados.

## D-003 — Fuente normativa de señales

Las reglas de señal se reconstruyen focalmente desde `features.py` y `engine.py` del commit legado preservado `7c66b88de4c749c29f87854b75386546d18411e3`. Sus contenidos económicos relevantes no cambiaron desde el source de DEVELOPMENT `5450cd56790ca3bd5b69620c96c9d3815fc52c4e`. El replay legado no es fuente normativa y no se reutiliza.

## D-004 — Resolución de ejecución defectuosa

Las ambigüedades históricas de latencia, costos, funding y forced close se resuelven por reglas ex ante en `EXPERIMENT_PROTOCOL.md`. La resolución busca causalidad y reconciliación, no el resultado más rentable. Los costos de precio se atribuyen pero no se descuentan dos veces.

## D-005 — Liquidez causal

Impacto y capacidad usan únicamente volumen conocido antes de la elegibilidad de la orden. Para B33 esto significa el último bar cerrado anterior al fill; el volumen completo del bar de fill sería look-ahead. Se conserva la fórmula congelada de impacto y el cap de participación, no el acceso futuro a volumen.

## D-006 — Maker deshabilitado para B33

B33 es taker-only porque no hay historial continuo de BBO, profundidad, cola ni volumen contra nivel. Los fixtures maker validan el contrato genérico únicamente cuando un input sintético aporta toda esa evidencia.

## D-007 — Splits sellados

Las fronteras son intervalos `[first,last_exclusive)`. Las órdenes que no puedan llenarse y cerrarse dentro del split se bloquean. El cierre forzado se agenda antes de la última apertura elegible; nunca usa datos del split siguiente.

## D-008 — Floors

Los floors históricos B33 se preservan para reproducción, sin waiver. Los floors del proyecto futuro son rangos provisionales hasta que capital objetivo, costos observables, universo, número de pruebas y presupuesto de riesgo se definan usando solo DEVELOPMENT. Deben congelarse y hashearse antes de revelar SELECTION.

## D-009 — Independencia futura

`primary_agent = CODEX` e `independent_cross_agent_reproduction = PENDING`. Una implementación futura independiente recibirá especificación, contratos, fixtures e inputs congelados, no el código económico de la primera implementación.

## D-010 — Orden causal en límites de barra

Un cierre de barra y la apertura posterior pueden compartir timestamp de pared, pero tienen secuencia distinta: funding preevento, publicación del cierre, decisión/orden y luego apertura posterior elegible. Así `latency_bars=1` nunca usa el evento informativo como fill y sí cambia de evento cuando aumenta la latencia.

## D-011 — B33 no se promueve

B33-09 y B33-10 conservaron expectativa positiva en SELECTION bajo costos ADVERSE, pero fallaron floors inmutables: concentración mensual de 38.54% contra máximo 35% y 14 exits sin capacidad justificable bajo el cap de participación de 2%. No se concede waiver, no se reduce notional retrospectivamente y CONFIRMATION permanece sellada.

## D-012 — Cierre económico de MISSION-01

Las tres familias intradía nuevas agotaron presupuestos fijos de 32, 54 y 16 contratos usando solo DEVELOPMENT. El rank general fue negativo; los filtros extremos y funding produjeron edges pequeños e inestables que fallaron tiempo, concentración o capacidad. Continuar añadiendo parámetros tendría valor esperado negativo. Estado terminal: `NO_PASS`; no se crea misión sucesora.

## D-013 — Cierre administrativo de SELECTION 2025 (`SUPERSEDED`)

El checkpoint M05 interpretó la frase «La SELECTION congelada ya está cerrada» como una declaración humana efectiva y registró un cierre administrativo sin resultado. El usuario aclaró después que la frase provenía de un prompt incorrecto generado por ChatGPT y que nunca ejecutó ni cerró la evaluación. Esta decisión carecía de autoridad y queda sustituida íntegramente por D-015; se conserva para hacer visible el error de procedencia. Véase [[Selection 2025]].

## D-014 — LLM Wiki mínima

La wiki es una capa de síntesis sobre fuentes raw, no una reorganización del repositorio. [[index]] y [[PROJECT_STATE]] enrutan; [[log]] es append-only; hubs y páginas focales usan wikilinks con procedencia. El lint detecta links rotos, basenames ambiguos, huérfanos wiki, frontmatter incompleto, estado obsoleto y `.obsidian` versionado. Véase [[Schema]].

## D-015 — Autoridad y estado de SELECTION 2025

Un prompt, resumen o afirmación administrativa no demuestra autorización, adquisición, apertura, consumo ni cierre de un holdout. La auditoría focal no encontró runner de apertura Lineage-007, archivos del scope COIN-M/spot/funding 2025, resultado, manifest de consumo ni commit de evaluación. Los manifests canónicos terminan en `2025-01-01` exclusivo y declaran `sealed_holdout_acquired=false`. Por tanto [[Selection 2025]] permanece `SEALED_UNACQUIRED_AWAITING_AUTHORIZATION` bajo el freeze vigente `5d591fa4835bdf944ee495b1fea377c3f928dba167b077bd5c8afc0a10406433`. Solo autorización humana explícita y evidencia auditable pueden cambiar ese estado.

## D-016 — Stress de fiabilidad conserva Lineage-007

El stress predeclarado de concentración y receipts pasó 8/8 sin alterar candidato ni freeze. Sobre DEVELOPMENT 2021–2024, excluir 2021 dejó +$14,435, eliminar los cinco mejores días dejó +$31,713, reconocer solo 50% de receipts positivos dejó +$14,971 y el peor outage continuo de 14 días dejó +$29,670. El bootstrap circular 28d produjo q05 anual +$2,561, pero la peor ventana real de 365 días fue -$573; por ello el resultado aumenta confianza sin ser confirmación. Se conserva `AWAITING_SELECTION_AUTHORIZATION`; no se promueve ni retunea. Véase [[Lineage 007 - Funding Hysteresis]].

## D-017 — SELECTION 2025 consume y cierra Lineage-007

El usuario autorizó después, de forma inequívoca, una única apertura exacta de [[Selection 2025]]. Codex verificó el commit limpio `1696c097…`, autorización, freeze canónico `5d591fa4…`, allowlists y ausencia de outputs; adquirió el scope público checksummed y ejecutó una vez el evaluador congelado. Baseline fue +$1,170, 1.17% anualizado, Sharpe 2.47 y DD 0.269%; adverse +$930. Sin embargo falló tres floors inmutables: solo 2/4 trimestres positivos, ETH 42/90 días activos y XRP 71.07%/60% de concentración. Resultado `230ee092…`; consumo `5e7a44ec…`. La evaluación queda `CONSUMED_NO_PASS`, Lineage-007 cerrada y 2025 prohibido para retuning; TEST/CONFIRMATION permanecen sellados. La positividad agregada no concede waiver.

## D-018 — Dos mecanismos no-carry cerrados sin búsqueda post-hoc

Tras el `NO_PASS` de Lineage-007, Codex fijó y ejecutó dos pruebas separadas usando sólo DEVELOPMENT. [[Lineage 008 - Diversified Trend]] ganó +$10,552 agregado, pero falló primera mitad, Sharpe, PF, drawdown, trimestres y leave-best-year; no se buscó otro horizonte. [[Lineage 009 - OI Liquidation Reversal]] perdió $6,907 en reversión y su control de continuación también perdió antes de costes; además incumplió capacidad. Ambas lineages quedan cerradas. Estos resultados reducen el valor esperado de seguir minando señales direccionales en los mismos paneles; no constituyen reproducción entre agentes.

## D-019 — Portfolio Margin account-specific es el siguiente gate

El carry lineal de Lineage-005 sigue siendo el único mecanismo positivo, diversificado y repetido, pero su arquitectura aislada perdió hasta 155% del margen del short. Un buffer fully funded que respete el ceiling 50% reduce el retorno adverse estimado a ~0.94% anual; Portfolio Margin puede ser material, pero elegibilidad, netting, collateral y fees son account-specific. La documentación oficial clasifica `/papi/v1/account` y `/balance` como `USER_DATA`; una consulta sin credencial al endpoint de collateral etiquetado `MARKET_DATA` devolvió `-2014` sin datos. Se fija `AWAITING_READ_ONLY_ACCOUNT_AUTHORIZATION`: sólo una clave sin `TRADE` y endpoints GET allowlisted pueden resolver el gate. No autoriza Lineage-010, Demo, órdenes, capital ni operación.

## D-020 — Demo resuelve integración, no Portfolio Margin; no se pide producción

El usuario autorizó credenciales externas exclusivamente para Binance Demo/Testnet. Codex implementó un preflight fail-closed GET-only: HMAC, reloj, cuenta/config USD-M y comisión funcionaron; Demo reportó tier 0, maker 2 bps, taker 4 bps y Multi-Assets false. Las cuatro rutas `/papi` devolvieron el mismo `ok` no JSON que una ruta imposible y collateral `/sapi` devolvió 404; por tanto Demo no aporta PM, netting ni haircuts. El resultado redactado es `2e1404c6…`; no contiene secretos ni payloads raw. La ambigüedad productiva existe, pero no es decisiva: el carry 7d cae a ~0.94% anual adverse bajo el buffer fully funded ya exigido. Se cierra la vía de rescate Portfolio Margin de Lineage-005, no se crea Lineage-010 y no se solicita acceso productivo. D-020 sustituye el gate operativo de D-019 sin borrar su procedencia. Véase [[Lineage 005 - Linear Carry]].

## D-021 — Broad momentum con control causal llega al gate 2026H1

Las lineages 015–017 cerraron carry parcial, relative trend y basis cross-sectional. Lineage-018 replicó broad momentum en Bybit pero falló capacidad; Lineage-019 confirmó el edge en Binance pero falló single-bar capacity, trimestres y DD. Lineage-020 introdujo account netting y 16 slices, resolvió $1m y breadth, pero quedó `NO_PASS` por PF diario 1.185 y DD 16.97%. Un primer replay 020 abortó sin métricas/output ante un gap live; la política adverse 10% se congeló antes del replay válido y el incidente se conserva.

Lineage-021 aplicó una sola capa risk-off elegida tras cinco diagnósticos TRAIN: volatilidad cross-sectional 28d >60% reduce el target agregado a 25%. Pasó 20/20 floors: 7.12%/6.72% anual baseline/adverse, PF 1.234, DD 8.32%, 5/5 años, 15 trimestres y replays $1m 6.35%/5.97% sin breaches. Esto es el mejor candidato DEVELOPMENT, no confirmación: el overlay se seleccionó sobre TRAIN. Se congela una única SELECTION pública 2026H1 bajo `cb5fe635a970ffcc237a6b64637e1f607d4c947c95f88baee2c34b6ff0081899` y se detiene antes de adquirirla. La siguiente acción requiere autorización humana explícita; 2025, TEST, CONFIRMATION y superficies operativas permanecen prohibidos. Véase [[Lineage 021 - Volatility Managed Momentum]].

## D-022 — MISSION-06 amplía la autoridad sobre Demo y procesos persistentes

Autoridad: usuario, MISSION-06 §7. Estado: `ACTIVE`.

DEVELOPMENT opera como laboratorio cuantitativo agresivo: cientos o miles de experimentos reversibles son legítimos cuando el conocimiento esperado justifica el coste, y el sesgo de selección **se mide y se administra** en vez de convertirse en prohibición de investigar. Binance Demo/Testnet reversible y los procesos persistentes de recolección read-only, replay prospectivo o shadow quedan autorizados **por criterio del agente**, sin volver a preguntar, con alcance estricto: nunca mainnet, sin capital real, sin extenderse a otras credenciales o entornos, secretos sólo en memoria, y todo proceso detenible y reiniciable con seguridad. Esto no autoriza órdenes. Véase [[Missions]].

## D-023 — MISSION-07 abre el frente operativo

Autoridad: usuario, MISSION-07. Estado: `ACTIVE`.

Tres pistas en paralelo —runtime shadow persistente, descubrimiento de alpha y política, y evidencia prospectiva—, la volatilidad tratada como oportunidad condicional en vez de razón automática para desapalancar, y criterios explícitos de retorno de misión. Consecuencia durable: el runtime **comparte el motor del backtest** en vez de reimplementar la ejecución, así que una divergencia modelo/shadow es evidencia sobre el venue y los datos, nunca sobre dos bases de código separándose. Véase [[Prospective Runtime]].

## D-024 — Igualdad jerárquica entre Claude Code y Codex

Autoridad: usuario, MISSION-08 §0. Estado: `ACTIVE`.

Claude Code y Codex son **pares con la misma jerarquía**. Ninguno supervisa, autoriza ni aprueba al otro; ambos tienen autonomía y control intelectual y operativo completos sobre todo trabajo reversible dentro de DEVELOPMENT. Si uno no está disponible, el otro continúa sin bloqueo. El trabajo previo de un agente **no** cuenta como reproducción independiente del otro. Esto sustituye la lectura implícita en D-009 de un `primary_agent` con un segundo verificador subordinado; D-009 conserva su valor sobre el método de reproducción (especificación, contratos, fixtures e inputs congelados, nunca el código económico ajeno) y `independent_cross_agent_reproduction = CORROBORATED_DEVELOPMENT_SCOPE` para Lineage-021 DEVELOPMENT.

## D-025 — El usuario es la única autoridad externa vinculante; ChatGPT es asesor

Autoridad: usuario, MISSION-08 §0. Estado: `ACTIVE`.

Sólo el usuario emite mandatos externos vinculantes. Las ideas, críticas, recomendaciones y prompts de ChatGPT son **asesoría no vinculante**: los agentes pueden aceptarlas, modificarlas o rechazarlas según la evidencia. Un prompt, resumen o afirmación administrativa **nunca** prueba autorización, adquisición, apertura, consumo ni cierre de nada — la lección que D-013 y D-015 pagaron con un cierre administrativo falso.

## D-026 — El sello 2026H1 se conserva; la excepción TradFi queda declinada

Autoridad: usuario, 2026-08-02. Estado: `ACTIVE`.

La SELECTION pública 2026H1 permanece `SEALED_UNACQUIRED` bajo `cb5fe635…`, que nombra los parámetros de Lineage-021 y **no** se redirige a ningún candidato posterior. El usuario también declinó tallar una excepción para adquirir 2026-01..06 sólo para instrumentos `TRADIFI_PERPETUAL`, y esas peticiones **no se re-preguntan**. Consecuencia declarada: la vía cross-asset —151 instrumentos del mismo venue, con momentum cross-asset respaldado por décadas de evidencia publicada— queda **aplazada** por falta de historia fuera del sello hasta ~2027, no refutada. Recomendación del agente registrada y no vinculante: gastar 2026H1 está desaconsejado porque su poder medido es 13.6–13.7%. Véase [[Splits and Gates]].

## D-027 — El PnL de Demo no es evidencia de rentabilidad

Autoridad: agente, sobre MISSION-06 §7. Estado: `ACTIVE`.

Testnet corre su propio libro de órdenes con liquidez sintética y precios que derivan del mainnet. Demo existe para aprender si la ingeniería, los costes y la ejecución **preservan o destruyen** un edge estimado; no puede establecer que el edge existe. Todo criterio de éxito que exija «PnL prospectivo neto positivo con fills en Demo» **conflaciona validación operativa con rentabilidad**, y eso no cambia fondeando la cuenta. La rentabilidad económica se juzga con evidencia prospectiva, no con el PnL de un venue sintético.

## D-028 — L035 es el candidato operativo y L028 el benchmark científico

Autoridad: agente, DEVELOPMENT. Estado: `ACTIVE` mientras `PROJECT_STATE.md` no indique otro.

**Lineage-035** —un solo entero sobre L024, `legs_per_side` 4→8, con el gross que ese cambio permite— es el candidato **operativo**: 7.49% anual a riesgo honesto, Sharpe 1.367 y p95 DD 8.64%, es decir +22% de retorno a *menos* riesgo que L024, con warmup de 49 días. **Lineage-028** es el **benchmark científico** (9.24% a riesgo igualado, Sharpe 1.534) y **no es live-eligible**: exige 281 días de historia post-sello, warmup refutado como reducible por cuatro vías independientes. Las dos etiquetas son distintas y no compiten: el benchmark fija el techo medido, el candidato operativo fija lo que puede correr hoy. La autoridad de cuál es cuál es `PROJECT_STATE.md`, no esta página.

## D-029 — Corrección: `canTrade: false` fue un bug propio, no una restricción del venue

Autoridad: agente, evidencia Demo GET-only. Estado: `ACTIVE`.

`/fapi/v2/account` y `/fapi/v1/accountConfig` devuelven **`canTrade: true`** en los dos hosts Demo con saldo idéntico. Es `/fapi/v3/account` —el endpoint que consultaba el runtime— el que **omite el campo**, y el código lo leía con default `False`. La afirmación «el venue rehúsa» queda **retirada**; los permisos se leen ahora de `accountConfig`. Corrección de seguridad asociada: el guard de mainnet usaba coincidencia por substring, y `fapi.binance.com` es substring de `demo-fapi.binance.com`; se sustituyó por comparación **exacta de hostname parseado** en las dos direcciones. Que la cuenta pueda operar **no** autoriza órdenes.

## D-030 — $80,000 es el requisito del routing completo, no un piso de cualquier validación

Autoridad: usuario (corrección) y agente (medición). Estado: `ACTIVE`.

A $100,000 las 128 órdenes hijas del libro de 16 slices son enviables; al saldo Demo real ninguna lo es, y el routing completo necesita ~$80,000 incluyendo BTCUSDT (~$8,000 sin él). Pero **eso es un requisito del libro completo, no de una validación**: un canary de un símbolo con **una orden consolidada de ~$100** pasa todos los filtros del venue al saldo actual. Presentar los $80,000 como piso general de cualquier prueba fue un error de lectura y queda corregido.

## D-031 — El envío de órdenes es acción humana

Autoridad: límites del agente, invariante. Estado: `ACTIVE`.

Ejecutar una operación financiera —comprar, vender, transferir o convertir cualquier activo— queda **fuera de los límites del agente incluso con autorización explícita del usuario**. El agente construye, cuantiza contra filtros reales, verifica con guards fail-closed y deja el comando exacto preparado; abrir `ORDER_SUBMISSION_ENABLED` y ejecutar es acción de una persona o de un proceso que la persona ejecuta. Esto es independiente de que el gate de Demo esté autorizado por D-022.

## D-032 — La ventaja de composición del universo queda como sesgo abierto (`REVISADA` por D-034)

Autoridad: agente, y mandato explícito del usuario 2026-08-03. Estado: `ACTIVE`.

El panel congelado de 40 símbolos **no se reproduce con ninguna regla causal** de edad de listado más liquidez: la mejor llega al 78% del Sharpe del control (0.998 contra 1.279), ninguna lo bate en más de 2 de 4 orígenes, y 24–38% de las tenencias de cualquier universo por regla caen **fuera** del panel, así que no son versiones ruidosas de él. Un universo por volumen mide mucho peor: **volumen no es calidad**. La edad de listado sí es un factor económico (Sharpe 0.706 → 0.998 exigiendo 200 días).

Que el panel **operase LUNAUSDT durante el colapso de Terra** —273 días de membresía point-in-time, el último 2022-05-31— y SRMUSDT hasta 2021-10-31 **reduce** la hipótesis de cherry-picking directo por rendimiento realizado. **No la elimina, y no elimina sesgos de composición, de selección ni survivorship parcial**: la lista fue fijada conociendo el período, y la explicación más probable —que codifica capitalización— exige un dato que el proyecto no tiene. Por mandato del usuario esto se registra como **riesgo durable y sesgo abierto**, no como sospecha resuelta. Sería incorrecto reportar los números del panel congelado sin este caveat, **y también** cambiar a un universo por regla porque suena más principiado cuando mide peor. Véase [[Universe Composition]] y [[Risks]].

## D-033 — Reconciliación canónica de la memoria (MISSION-08 Fase A)

Autoridad: usuario, MISSION-08. Estado: `ACTIVE`.

Se fija una sola autoridad por tipo de conocimiento y se elimina la deriva observada: los contratos `CLAUDE.md` y `AGENTS.md` quedan permanentes, simétricos y **sin snapshots**; `PROJECT_STATE.md` es la **única** autoridad del estado vigente y se recorta de 293 líneas a un estado accionable, con la versión previa preservada verbatim en `docs/archive/PROJECT_STATE.20260803.superseded.md`; `index.md` vuelve a ser router; `README.md` es portada estable sin estado; `DATA_CATALOG.json` se **convierte en catálogo maestro** conservando el registro B33 como un dataset más, en vez de renombrarse, porque `EXPERIMENT_PROTOCOL.md` y misiones históricas inmutables lo referencian por ese nombre; y el material `.previous` se mueve a `docs/archive/` marcado `status: archived-noncanonical`, `authority: none`, `exclude_from_context: true`, excluido del lint y del router. `tools/wiki_lint.py` gana invariantes deterministas contra la deriva concreta que se observó.

## D-034 — La ventaja de composición es en gran parte un efecto de TAMAÑO; el sesgo se acota, no se cierra

Autoridad: agente, Lineage-039 bajo contrato predeclarado. Estado: `ACTIVE`. Revisa D-032 sin borrarla.

Una regla **causal** —rank promedio del *ticket medio* (volumen entre número de operaciones) y del *inverso de Amihud* (volumen por unidad de movimiento de precio), exigiendo 200 días de historia previa— **reproduce y supera ligeramente** al panel congelado a igual número de legs: Sharpe **1.054×** del control a N=20 con **78.4%** de tenencias dentro de los cuarenta, y **1.097×** a N=30. Eso es lo contrario de hindsight: tamaño es una propiedad medible en el momento, y la explicación que faltaba no era capitalización sino su proxy microestructural. La edad de listado, ya medida por L038, aporta la otra parte.

**Corrección de un número durable.** D-032 registraba que «la mejor regla llega al 78% del Sharpe del control». Ese 78% dividía una regla de **cuatro** legs por un control de **ocho**; como-por-como es **89.2%**. La regla de L038 se reproduce aquí en Sharpe 0.998 **exactamente**, así que la discrepancia es de comparación, no de medición. La conclusión «ninguna regla causal lo reproduce» descansaba en esa comparación cruzada y queda **superada**.

**Lo que sigue abierto, y es lo que impide cerrar el riesgo.** A **ocho** legs —la configuración que opera— toda regla pierde contra el panel congelado (mejor 0.832×), y la dirección se invierte: en el panel congelado más legs ayudan, en toda regla por tamaño más legs dañan. Lineage-036 probó el efecto de legs sobre tres **libros** pero siempre sobre el mismo **universo**; no sobrevive un cambio de universo. Por tanto **la ganancia de +22% de Lineage-035 parece propiedad de la composición congelada y no del mecanismo**, lo que concentra la dependencia en dos lugares en vez de uno: el nivel y la ganancia por legs.

**Qué cambia y qué no.** El sesgo de composición, selección y survivorship parcial queda **reducido y acotado**, no eliminado — la lista sigue habiendo sido fijada con conocimiento del período, y a la configuración operativa la ventaja sigue sin explicarse. **No se cambia de universo:** el criterio C2 de mejora promocionable falló (mejor 2 de 4 orígenes) y una regla mide peor a ocho legs. El mandato del usuario de mantener este sesgo en los libros se cumple: sigue registrado, con severidad revisada y alcance preciso.

## D-035 — Los nombres elegibles por día son el driver de primer orden, y ahora se vigilan

Autoridad: agente, medición. Estado: `ACTIVE`.

La retención de retorno del libro correlaciona **r = +0.919** con los nombres elegibles por día, con un piso mecánico en **2 × legs_per_side**: los estados por encima del piso retienen 0.898, los de debajo 0.323, y pasado el piso el libro deja de operar (30 campañas de 1,558 con 14 nombres eliminados). TRAIN promediaba 18.17 elegibles contra una demanda de 16 — dos nombres de margen. Es la variable dominante de esta arquitectura y no estaba medida ni instrumentada.

Consecuencia aplicada: `runtime/policy.py` registra en cada intent el conteo previo al cap, el piso requerido, la holgura y una bandera de «pegado al piso»; `runtime/supervisor.py` lo publica en cada entrada `HEALTH`, con tests que fijan el comportamiento y uno que confirma que bajo el piso el runtime **rehúsa** en vez de comprometer un libro. Es observabilidad, no un gate nuevo: la bandera nunca suprime un intent por sí sola.

**Dos retractaciones propias quedan asociadas a este hallazgo** y se conservan en [[log]] y en [[Risks]]: que los siete nombres deslistados fueran «picks desproporcionadamente buenos» (refutado: percentil 38 de la atrición aleatoria) y que la economía forward estuviera «más cerca de 5–6% que de 7.49%» (retirado: salió de una configuración más fina que TRAIN y que forward). Lo que sobrevive es concreto y sin cifra agregada: `FTMUSDT` aportaba 24.6% del PnL total y ya no es operable.

## D-036 — La regla de universo del runtime estaba incompleta; recuperada contra ground truth

Autoridad: agente, medición. Estado: `ACTIVE`.

La regla que el runtime ejecutaba reproducía el array congelado en **93.6% de celdas**, y eso se trataba como equivalencia. No lo es: a igual cap e igual número de legs rendía **5.78% contra 7.49%** y Sharpe 1.187 contra 1.367. Un 6.4% de desacuerdo de membresía costaba **23% del retorno del candidato**, y el runtime usaba esa regla tanto en el intent como en el settlement.

Faltaban dos condiciones de la regla congelada: **≥90 días de historia de listado** y haber impreso **todos** los días de la ventana de ranking. Se recuperaron por **ingeniería inversa contra el array congelado como ground truth, sin consultar PnL en ningún momento** — lo que hace legítima la búsqueda aquí donde una búsqueda por retorno no lo sería. Diecisiete candidatos enumerados y todos reportados; el mejor sube el acuerdo a **0.978** y el Jaccard a **0.953**, con 18.20 nombres/día contra los 18.17 congelados, y **cierra 98.1% del hueco económico** (7.45% contra 7.49%).

**Implementación:** la edad de listado se lee del `onboardDate` del venue vía `exchangeInfo` —ya en la allowlist GET— y **no** contando días impresos en el panel, porque un conteo relativo al panel nunca alcanza 90 dentro de una ventana forward de 32 días y **vaciaría el universo**: medido, 0.00 nombres/día. Un test fija esa razón para que nadie la «simplifique» de vuelta. `listing_age_source` se registra en cada entrada `HEALTH`, así que si el venue deja de ser alcanzable y el gate deja de aplicarse en silencio, la cadena lo muestra.

**Valor honesto, sin inflar:** forward es **no-op hoy** —la edad mediana de los supervivientes es 2,504 días y el gate no excluye a nadie—, así que **no** recupera 23% de retorno forward y afirmarlo sería falso. Lo que arregla es la **fidelidad del backtest** y con ella la futura medición de divergencia modelo-contra-shadow, que iba a venir sesgada 23% por una causa ajena al alpha y al venue. Más endurecimiento contingente: si un nombre del pool reaparece tras un hueco largo, el gate muerde correctamente.

**Convergencia que importa:** D-034 explicó la ventaja de composición como efecto de tamaño. Esta decisión aporta la otra mitad — la regla congelada **contenía** el requisito de historia de listado que L038 había medido de forma independiente (Sharpe 0.706 → 0.998). El panel congelado es **majors de alta capitalización con listado establecido**, y ambas mitades están medidas.

## D-037 — El cap de universo y el número de legs quedan validados

Autoridad: agente, Lineage-040 bajo contrato predeclarado. Estado: `ACTIVE`.

`POINT_IN_TIME_SIZE = 20` y `legs_per_side = 8` eran enteros heredados; el segundo lo examinó L035 y el primero **nunca** se había variado, pese a que desde 2021 el pool imprimía 37–40 nombres al día y sólo 20 se usaban. Nueve celdas de cap × legs, cada una en su propio gross honesto por presupuesto de drawdown: **ninguna satisface el criterio predeclarado** (las mejores llegan a 2 de 4 orígenes donde se exigían 3). El par heredado queda validado por un test que podía tumbarlo, y no se buscó un criterio más débil después de verlo.

Diagnóstico predeclarado que **no promueve nada**: dentro de la familia construida por regla, **10 legs es el mejor conteo a todo cap**. Eso no contradice el acantilado de L035 sino que lo explica — L035 probó 10 legs contra 18.17 nombres, ratio de demanda 1.10, infeasible; a N=25 los mismos 10 legs quedan en ratio 0.85. **El invariante es el ratio de demanda, no el entero.** Cualquier explotación de esto exigiría un contrato nuevo y un comparador apples-to-apples, porque el sustrato construido por regla estaba 23% por debajo del array congelado mientras se corrió L040.

## D-038 — Reset de paradigma: el proyecto deja de ser un fondo transversal diario

Autoridad: **mandato humano explícito** (MISSION-09). Estado: `ACTIVE`. No deroga evidencia previa.

Queda sustituido como **centro** del proyecto el enfoque de una sola familia transversal diaria
optimizando retorno anual moderado sobre un universo casi fijo. La pregunta central pasa a ser
dónde existe **ahora** una distribución de retornos suficientemente asimétrica para asumir
riesgo, qué mecanismo la genera, cuánto dura y cómo se explota neta de costes.

**Nada de la evidencia acumulada se invalida.** L035 queda preservado como candidato operativo
vigente y como **control económico** contra el cual toda arquitectura nueva debe demostrar
valor; L028 sigue siendo el benchmark científico; L024 la referencia forward. Lo que cambia es
que ninguno define el techo ni la arquitectura futura.

Consecuencia medible y no retórica: **la frecuencia de decisión deja de ser diaria**. El panel
de 15 minutos existía desde MISSION-03 pero sólo se usaba para resolver barreras y construir
features diarias; nunca para **decidir**. Decidir por evento a 15 minutos multiplica el tamaño
muestral efectivo de un mecanismo condicionado por dos órdenes de magnitud frente a 1,827
observaciones diarias, y eso es un cambio de poder estadístico, no de estética. Ver
[[Cascade Exhaustion]].

## D-039 — Para un mecanismo convexo, la paridad de riesgo es ponderación anti-alpha

Autoridad: agente, Lineage-041 bajo contrato predeclarado. Estado: `ACTIVE`. **Es la decisión
más transferible de MISSION-09** y aplica a cualquier mecanismo cuyo pago escale con la
magnitud del evento.

Lineage-041 dio `NO_PASS`: falló siete de ocho cláusulas de C1, alpha t **−2.98**, p de
bootstrap 0.9935 contra `FLAT`, y ningún escalón de la escalera de riesgo entró en el
presupuesto de drawdown. Se registra como `NO_PASS`, no como casi-acierto.

**La causa no fue el mercado, fueron dos decisiones del propio contrato.**

`notional = riesgo × equity / distancia al stop`, y la distancia al stop **es** la dislocación.
Así que la dislocación más pequeña recibe la posición más grande, exactamente donde la
expectativa bruta es +0.07% contra el +3.70% del quintil superior. Mismas operaciones, mismos
costes, mismos resultados: **notional igual de $10k da +$107,510; paridad de riesgo da
−$16,090.** La regla de tamaño, sola, cambia el signo.

**Regla durable:** cuando la expectativa escala con la magnitud del evento, el límite de
pérdida se impone **estrechando el stop**, no encogiendo la posición. Encoger la posición
invierte la ponderación respecto de donde vive la expectativa.

Segunda causa, del mismo tipo: **sin gate de magnitud**, cuatro de cinco quintiles tienen
expectativa bruta por debajo del coste de decisión, así que la política paga cuatro cubos
perdedores para llegar al que paga.

**Lo que el mecanismo sí demostró**, y sobrevive a Lineage-041 como hallazgo independiente:
gradiente monótono en Z (+0.11% / +0.85% / +2.00%) y en quintil de dislocación; mediana ≈ media;
supervivencia al recorte del 5% mejor; positivo en los cinco años; ningún símbolo sobre 4.4%
del PnL positivo; t agrupada por día **+6.28** sobre 175 días distintos; y **bate los 200
sorteos de barra aleatoria** con geometría y distribución de dislocación igualadas — el mejor
sorteo da +0.089% contra +0.846%. Sobrevive además retardos de entrada de 15, 30 y 60 minutos,
así que no es el privilegio de la primera impresión tras una barra violenta.

**Dos defectos declarados, no corregidos en silencio.** (a) La feature `breadth` del contrato
—fracción de pares moviéndose igual— vale ≥0.9 en 2,455 de 2,494 eventos de crash: sin varianza,
incapaz de separar idiosincrático de sistemático, y el cap de correlación anclado en ella actuaba
como un límite ciego de dos posiciones. Se conserva el **umbral** declarado de 0.7 y se repara la
**medida** (pares más allá de 2 sigma en sus propias unidades). (b) El máximo estadístico sobre
medias crudas está dominado por las celdas más ruidosas de la rejilla y es **ininformativo**, no
conservador; se añade la versión studentizada al lado y ambas se reportan.

## D-040 — Las horquillas cotizadas del venue son mucho más estrechas de lo que el proyecto asumía

Autoridad: agente, medición contra libros archivados. Estado: `ACTIVE`. Complementa el hallazgo
de MISSION-03 sobre subcobro en dos nombres, sin sustituirlo.

Media-horquilla relativa **ponderada por tiempo de vigencia de la cotización** por barra de 15
minutos, sobre bookTicker de Binance USD-M de 2023-06: BTCUSDT **0.02bp**, SOLUSDT 0.24bp,
WAVESUSDT 0.30bp, KAVAUSDT 0.50bp, FTMUSDT 1.56bp, TRBUSDT 4.28bp. **El proyecto cargaba 1.0bp
planos.** La ponderación importa: las actualizaciones llegan más rápido cuando el libro está
estrecho, así que una media simple sobre actualizaciones subestima lo que un taker encuentra.

El ensanchamiento en el 1% de barras más movidas es de **×1.01 a ×1.34**. La elasticidad
**intra-símbolo** es **0.007**; la agrupada de 0.176 es una **sección cruzada** entre un libro de
0.02bp y uno de 4.3bp y no debe leerse como ley de ensanchamiento. Reportarla como tal habría
sido una falacia de agregación con consecuencia económica.

**Decisión de gobernanza aplicada:** como el ajuste habría hecho el escenario «conservador» **más
barato** que el baseline, se invocó el **fallback declarado** del contrato —42bp de ida y vuelta—
en lugar del ajuste. Un escenario construido para ser conservador no puede salir más barato que
el cargo plano al que iba a desafiar, y la regla se declaró antes de ver el resultado
precisamente para que esta elección no se hiciera después.

Profundidad, que no necesita extrapolación: el nombre más delgado medido sostiene ≈134,558 USDT
dentro del 1% del mid. **Más allá de ~$1M de equity el límite lo pone la participación, no el
alpha.**

## D-041 — Lineage-042 no promociona, y la razón es aritmética de potencia, no de economía

Autoridad: agente, Lineage-042 bajo contrato predeclarado. Estado: `ACTIVE`.

Ocho de nueve cláusulas de C1 pasan: **+9.41% anual**, Sharpe 1.119, p95 bootstrap DD 9.27%
dentro del presupuesto, DD realizado 5.50%, racha perdedora más larga 2 días, 1.574× compuesto;
**alpha +10.42%/año con t +2.78** contra el panel equiponderado **y** contra BTC, con
`beta_panel −0.0115` — neutral al mercado, no exposición disfrazada; positivo en ambas mitades
walk-forward y en los cinco años; concentración dentro de límites. Los controles aíslan cada
afirmación: `UNGATED` +0.25% (el gate es **37×** el resultado), `RISK_PARITY_GATED` +1.45%
(confirma D-039), `SIGN_FLIPPED` **−12.14%**. Y es **casi insensible al coste**: +10.8% a coste
cero, +9.4% a 42bp, todavía **+5.6% a 160bp** — lo contrario de todo lineage anterior de este
proyecto.

**Falla la cláusula (h).** Máximo estadístico sobre las 289 estrategias buscadas: p = 0.985 en
medias crudas, p = 0.598 studentizado, y una Bonferroni cruda exige t ≈ 3.8 contra la t observada
de 2.31. **Los tres coinciden, así que el veredicto no depende del instrumento.** Ochenta y
cuatro operaciones en cinco años no pagan la búsqueda que las encontró.

Veredicto predeclarado que aplica: `ECONOMICALLY_PROMISING_STATISTICALLY_UNDERPOWERED`. **No
promociona y no se busca un criterio más débil después de verlo.**

Consecuencia aplicada, no propuesta: el paso siguiente que el contrato nombró de antemano era
medición **prospectiva**, no otro backtest, porque ningún trabajo adicional sobre un TRAIN
gastado cambia esa aritmética. `runtime/cascade_sleeve.py` ya corre en el mismo tick programado y
escribe al mismo ledger encadenado, comprometiendo cada decisión —tomada o `FLAT`— **antes de que
el resultado sea conocible**. Sin ruta de órdenes, con un test que lo fija. Ver
[[Cascade Exhaustion]] y [[Prospective Runtime]].

**El espejo SQUEEZE es negativo en las doce combinaciones** (−0.19% a −0.95%), como el contrato
predijo: un mercado apalancado es asimétrico porque los largos están más aglomerados que los
cortos. Eso cierra el lado squeeze de esta familia por ahora en vez de dejarlo abierto.

## D-042 — El edge de cascadas decae de forma monótona, y eso atenúa el titular de D-041

Autoridad: agente, medición sobre el propio artefacto de Lineage-042. Estado: `ACTIVE`. **Atenúa
D-041 sin derogarla.**

D-041 registró «positivo en ambas mitades walk-forward y en los cinco años». Es cierto y es
**engañoso por omisión**, así que se corrige la **prominencia**, no el número.

| Año | Anualizado | Sharpe |
| --- | --- | --- |
| 2020 | +3.39% | 0.873 |
| 2021 | **+26.93%** | 1.929 |
| 2022 | +12.78% | 1.211 |
| 2023 | +2.18% | 0.626 |
| 2024 | **+1.80%** | 0.404 |

Por mitades: **+14.35% con Sharpe 1.387** contra **+1.99% con Sharpe 0.498**. El +9.41% anual es un
promedio de cinco años que **no describe el régimen reciente**: en los dos últimos años el mecanismo
vale ~2% anual, que es aproximadamente nada frente a cualquier fricción no modelada — y aquí la
fricción no modelada incluye el supuesto de que el stop se llena **al precio de la barrera** dentro
de una cascada.

**La decadencia es consistente con el mecanismo, no evidencia contra él.** Si lo que se cobra es una
prima por aportar liquidez cuando es más escasa, la prima se comprime a medida que el capital de
market making y los motores de liquidación mejoran. Pero convierte la lectura honesta en **mecanismo
real y probablemente en vías de arbitraje** en lugar de descubrimiento explotable.

Consecuencia: **refuerza** la decisión de no promocionar de D-041, y hace que la medición
prospectiva sea la única prueba que importa, porque forward es el único régimen que todavía no se ha
visto. Ver [[Cascade Exhaustion]] §4bis.

## D-043 — Floor económico vinculante para toda oportunidad agresiva promovida

Autoridad: **mandato humano explícito** del usuario, incorporado a MISSION-09 §2.3 en la revisión 3.
Estado: `SUPERSEDED_BY_D073`. Fue el gate de los contratos evaluados bajo esta decisión, cuyos
resultados no cambian; ya no es el gate global de componentes de MISSION-12.

Cinco cláusulas simultáneas:

- **F1 — target base mínimo de +10% neto sobre margen.** Requisito sobre el **target**, no sobre la
  media realizada. `retorno sobre margen = retorno sobre notional × apalancamiento aplicado`, con
  margen inicial `= notional / apalancamiento`; a 1× coinciden, que es el caso de todos los libros
  que este proyecto opera, porque la exposición se expresa como fracción del equity y no se aplica
  apalancamiento encima.
- **F2 — expectativa matemática neta positiva** después de todos los cargos.
- **F3 — probabilidad calibrada suficiente de alcanzar el target antes del stop.** Una regla sin
  modelo de probabilidad **falla por definición**, no por un número.
- **F4 — pérdidas, drawdown y riesgo de ruina controlados y medidos**, no afirmados.
- **F5 — prohibido usar apalancamiento para maquillar una señal débil**: debe cumplir F1 y F2 al
  apalancamiento aplicado **y también a 1×**.

**Exentos:** L035, L024, L026, L028, coberturas, cierres y sleeves defensivos. **La exención no es
cumplimiento:** su comportamiento no cuenta como que el motor oportunista alcanzó el floor.

**Stretch:** 1,000% anual sigue siendo aspiracional para el sistema completo, nunca floor ni
criterio de promoción. La distancia entre un resultado real y esa cifra **no es un defecto que se
cierre con apalancamiento**.

### Lo que el floor cambia, medido y no supuesto

El floor existe como código en `tools/claude_economic_floor_audit.py`, que devuelve veredicto por
cláusula. Aplicado a Lineage-042, el único candidato agresivo que existe:

| Cláusula | Veredicto | Medida |
| --- | --- | --- |
| F1 target ≥ +10% neto sobre margen | `PASS` | **100%** de las operaciones tomadas lo cumplen; mediana **14.91%**, mínimo **10.22%**, máximo 104.72% |
| F2 expectativa neta positiva | `PASS` | +2.853% neto por operación sobre 84 operaciones |
| F3 probabilidad calibrada | **`FAIL`** | **no emite probabilidad alguna**; P(target) 0.143 contra P(stop) 0.060, timeout 0.798 |
| F4 pérdidas y ruina | `PASS` | p95 bootstrap 9.27% ≤ 10%; peor caso por operación acotado por construcción en 0.20 × 0.20 = **4.0%** del equity |
| F5 sin maquillaje por apalancamiento | `PASS` | apalancamiento aplicado 1×; cumple F1 sin ayuda |

**Convergencia que no se diseñó y merece registro.** F1 pasa al 100% porque el gate de magnitud de
L042 admite dislocaciones en o por encima del percentil 80 causal —que se sitúa cerca de 10.8%— y el
target es 1.0× la dislocación. **El gate de magnitud y el floor de +10% son la misma restricción
alcanzada por dos vías independientes:** una desde el mecanismo económico, otra desde el mandato del
usuario. Que coincidan dentro de décimas es evidencia débil pero real de que el umbral no es
arbitrario.

**Lo que el floor añade es una segunda razón independiente para no promover.** L042 ya no era
promocionable por la cláusula (h) de su contrato —84 operaciones no pagan una búsqueda de 289
estrategias— y ahora tampoco lo es por **F3**: es deliberadamente una **regla** y no lleva modelo de
probabilidad, porque su predecesor midió que un modelo lineal no aportaba nada (AUC 0.528, Brier peor
que la tasa base). El floor **no rescata nada y no se esperaba que lo hiciera**.

**Consecuencia dirigida, no cosmética.** La cláusula F3 convierte el trabajo de probabilidad de
«cerrado por inútil» en **requisito de entrada** para cualquier promoción agresiva futura. Reabrirlo
exige un estimador adecuado a un objetivo sesgado y condicionado a evento —el ridge de mínimos
cuadrados sobre un objetivo cuyo máximo es +105% era el instrumento equivocado, no la pregunta
equivocada— y calibración explícita medida contra la tasa base. Eso, y no otro backtest de la misma
regla, es lo que el floor pide a continuación.

## D-044 — F3 sigue sin cumplirse, pero por tolerancia de calibración y no por imposibilidad

Autoridad: agente, Lineage-043 bajo contrato predeclarado. Estado: `ACTIVE`.

F3 del floor (D-043) es un gate duro sobre **todo** el motor oportunista: sin probabilidad
calibrada no se promueve nada agresivo, por buena que sea la economía. L043 midió si tal
probabilidad **puede** existir aquí.

| Criterio | Veredicto | Medida sobre el subconjunto con gate |
| --- | --- | --- |
| P1 calibración bate la tasa base | `PASS` | Brier **0.08094** contra base **0.08804** |
| P2 ECE ≤ 0.05 y tabla monótona | **`FAIL`** | ECE **0.0622**; la tabla **sí** es monótona |
| P3 lift de deciles, p < 0.05 | `PASS` | decil superior **31.25%** contra inferior **0.00%**, p = **0.0165** |

**F3 no se cumple.** Falla **sólo** en P2, y por 0.012 de ECE.

**La clausura predeclarada NO se dispara.** El contrato la ató a que fallara P1, y P1 pasó. Por
tanto **no** está medido que esta familia nunca pueda cumplir F3; lo medido es que la
**tolerancia** de calibración no se alcanza con esta muestra. La distinción importa porque una
cosa cierra la línea y la otra no.

**No se retoca nada para pasar.** El contrato declaró un estimador, un conjunto de seis features
y un número de bins. Ajustar cualquiera de ellos ahora, habiendo visto que el ECE se quedó a
0.012, es exactamente el retuning que la predeclaración existe para impedir. Cualquier intento
adicional exige **contrato nuevo**.

### Corrección de un número propio del contrato

El contrato de L043 declaró «~14% de tasa de acierto del target, o sea ~350 positivos en total».
**Falso.** Medido: la tasa base sobre todos los eventos es **3.84%**, con **97** positivos en
total, **41** dentro del set con gate y sólo **12** dentro del set con gate y puntuado. El 14%
era la tasa sobre las **84 operaciones tomadas** del padre —después del gate y de los caps de
portafolio— y usarlo como tasa base de muestra completa fue error mío. La corrección hace el test
**más duro** que el que diseñé, no más fácil.

### Retractación parcial de una afirmación propia de L041

L041 cerró la línea de modelado con «el modelo no aporta nada». **La decisión era correcta y el
razonamiento estaba mal.** Con objetivo **binario** de primer paso en vez de un retorno continuo
cuyo máximo es +105%, seis features en vez de diecinueve, y un mapa de recalibración monótono
ajustado sobre una porción **retenida** de cada ventana de entrenamiento, el AUC pasa de **0.528**
a **0.648** sobre todos los eventos y a **0.886** sobre el subconjunto con gate.

**El estimador era el problema, no la pregunta.** Dicho con la fragilidad que corresponde: ese
0.886 descansa sobre **12 positivos** y no soporta ningún peso; lo que está medido es la
dirección, no la magnitud. Y la calibración sigue siendo el punto débil — sobre todos los eventos
el bin superior predice 0.126 contra 0.046 observado, sobreconfianza clara en la cola.

**Predicción propia, fallada en una dirección informativa.** Predije que la calibración se vería
bien en el set completo y se rompería en el subconjunto con gate. Ocurrió **lo contrario**: sobre
todos los eventos el Brier **no** bate la tasa base (0.03024 contra 0.02853) y sobre el
subconjunto con gate **sí**. Predije correctamente que P2 fallaría, por la razón equivocada.

**Consecuencia:** la familia de cascadas sigue bloqueada bajo el floor por **tres** razones
independientes —cláusula (h) de multiple testing, la decadencia monótona de D-042, y F3— y la
tercera es ahora **cuantificada y direccionable** en vez de definicional. El cuello de botella
medido es el **número de positivos**, que la acumulación prospectiva y los universos de nombres
delgados sí pueden aumentar y más trabajo sobre los mismos 2,525 eventos no.

## D-045 — El mecanismo de cascadas replica en 166 símbolos nuevos; mi estrato elegido estaba mal

Autoridad: agente, Lineage-044 bajo contrato predeclarado. Estado: `ACTIVE`.

Dos resultados independientes, y el segundo es una crítica a mi propio diseño.

### A2 `PASS` — replicación independiente, en una prueba que podía refutar L042

166 símbolos que este proyecto **nunca había visto** a 15 minutos, seleccionados por regla
point-in-time sobre volumen **rezagado** —nunca por resultado—, con **20 deslistados conservados**
y **sin filtro de supervivencia** de ningún tipo. Regla de L042 congelada en todos sus aspectos.

| Corte | Estrato nuevo | Panel congelado |
| --- | --- | --- |
| Z=4 | +0.094% | +0.11% |
| Z=6 | +0.811% | +0.85% |
| Z=8 | **+2.503%** | +2.00% |

Gradiente monótono, t agrupada por día +1.03 / +3.58 / +5.41, y el control de barra aleatoria
separa por completo: observado con gate **+2.218%** contra un máximo de 200 sorteos de **+0.342%**.
`SIGN_FLIPPED` pierde (−5.50%). **El mecanismo no es específico de la composición del panel
congelado**, que era la vía por la que este lineage podía tumbar mi propio resultado anterior.

**Hallazgo nuevo sobre D-042:** la decadencia monótona **está ausente** en este estrato. Los
majors cayeron un factor 15 (2021 +26.9% → 2024 +1.8%); aquí es plano (2021 +6.8%, 2022 +5.0%,
2023 +5.2%, 2024 +3.9%). Es **consistente con la lectura de prima por liquidez** —los libros más
competidos se comprimen primero— y es evidencia nueva sobre D-042, no una repetición.

### A1 `FAIL` — y la causa es mi elección de estrato, no el mercado

El propósito declarado de la adquisición era comprar los positivos que F3 necesita. Falló, y no
por poco: **0.61× los positivos totales** del panel congelado y **0.24× los positivos con gate**,
contra un umbral declarado de 3×.

**Sospecha descartada limpiamente antes de escribir esto:** que mi filtro de liquidez sobre la
**suma** de volumen de 15m subestimara el volumen diario donde la cobertura de barras es parcial.
Medido, el cociente suma-15m sobre diario-verdadero tiene mediana **1.000**, p10 1.000, p90 1.000
y **cero** symbol-days se pierden por ahí. **El fallo es propiedad del estrato, no del filtro.**

Dos causas medidas:

1. **El estrato es más estrecho en symbol-days que el propio panel congelado.** 36,168 symbol-days
   elegibles contra **65,272** de los cuarenta congelados: **45% menos**, pese a recurrir a 166
   símbolos. Los rangos 21–60 exigen ≥60 nombres elegibles para llenarse, y al principio de la
   ventana había hasta **3** elegibles en un mes, así que la banda va medio vacía y cada símbolo
   pasa por ella brevemente. Media real: **19.83 huecos/día** de 40 nominales.
2. **El estrato no es delgado.** Volumen diario mediano rezagado **$70M**, p05 **$19M**. Los rangos
   21–60 de todos los perpetuos USDT son el **segundo escalón de majors**, no nombres delgados. El
   argumento de mecanismo del contrato apuntaba a libros poco profundos; los de esta banda son
   profundos. Por eso el **coste escalado por liquidez que construí y corregí nunca mordió**: el
   suelo de 42bp aplicó al **94.5%** de los symbol-days.

**Consecuencia para F3:** los positivos escalan con **symbol-days elegibles**, y bajo esta familia
de reglas los cuarenta congelados ya aportan más que cualquier banda de 40 huecos por debajo. El
conteo de positivos **no se compra bajando de liquidez**; exige una banda **más ancha** o tiempo
prospectivo. Eso es un argumento de **potencia**, no de mecanismo, y actuar sobre él **exige
contrato nuevo**: este declaró rangos 21–60 y prohibió expresamente ensancharlos después.

### A3 `FAIL`, y de hecho no medible

Sobre el subconjunto con gate quedan **n=129 con 1 positivo**. No se calibra nada con un positivo;
AUC 0.2344 es ruido. F3 aquí no falló, **fue impotente**.

### A4 `PASS` en sus propios términos, sin promover nada

+4.16% anual, Sharpe 0.746, p95 DD 7.55%, ambas mitades positivas (+3.91%/+4.52%), alpha t **+1.91**
sobre **40 operaciones**. Insuficiente por potencia, y no se busca promoción: L042 sigue bloqueado
por multiple testing y por D-042 con independencia de esto.

### Marcador de mis predicciones: 1 de 3

- «A1 pasa casi mecánicamente» — **MAL**, y era comprobable **antes** de adquirir: la propia
  corrida de selección ya imprimió «elegibles/mes, mínimo 3», lo que implicaba una banda vacía al
  principio. No uní esos dos hechos.
- «A2 replica» — **BIEN**.
- «A4 falla o es marginal porque la capacidad muerde» — **MAL en ambos**. A4 pasó y la capacidad
  **nunca** mordió: 0 de 40 operaciones topadas por participación, porque una cascada llega **con**
  shock de volumen, así que el 2% de la barra de entrada es generoso justo cuando se opera. **La
  capacidad de este mecanismo debe medirse en barras de evento, no en barras medias**, y medirla en
  barras medias la habría subestimado. El mecanismo que invalidó mi predicción es en sí un hallazgo.

## D-046 — F3 falla con potencia suficiente: la ruta de promoción de la familia de cascadas queda CERRADA

Autoridad: agente, Lineage-045 bajo contrato predeclarado. Estado: `ACTIVE`. **Es la consecuencia
predeclarada y no se suaviza aquí.**

L045 quitó **mi propio** cap de rangos: elegibilidad por las condiciones causales solas —90 días de
historia, día previo con ≥48 barras, mediana rezagada de 30 días ≥ $5M/día—, sin ranking y sin
estrato. **No adquirió nada**: los 206 símbolos ya en disco cubren el 87% de los symbol-days que la
regla admite, así que quitar el cap compró **3.09×** los symbol-days de los cuarenta congelados
gratis. Regla de L042 y estimador de L043 **congelados** en todo, para que el efecto del tamaño de
muestra fuera separable.

### El `POWER_CHECK` pasa, y eso es lo que hace decisivo el fallo

| | positivos con gate |
| --- | --- |
| L043 (majors) | 12 |
| L044 (rangos 21–60) | 1 |
| **L045 (universo causal completo)** | **99** |

Umbral declarado: 40. **Pasa.** Ya no hay excusa de muestra.

### F3 falla, y sólo en P2

- **P1 `PASS`** — Brier con gate **0.06761** contra tasa base **0.07535**.
- **P2 `FAIL`** — ECE **0.0516** contra el límite declarado de 0.05, **y la tabla de fiabilidad no
  es monótona**.
- **P3 `PASS`** — decil superior **0.3885** contra inferior **0.0094**, p = **0.0005**.

**Consecuencia predeclarada, aplicada:** con potencia suficiente el fallo ya no es atribuible al
tamaño de muestra, así que la cláusula **F3 queda medida como fuera de alcance** para este mecanismo
con esta clase de estimador. Y como F3 es un **gate duro** del floor, esto **cierra la ruta de
promoción de toda la familia de cascadas**.

### El diagnóstico, que no cambia el veredicto

El modelo **discrimina muy bien** —AUC con gate **0.8677** sobre 99 positivos, lift de deciles 41×
con p=0.0005— y lo que falla es la **escala** de sus probabilidades. El bin superior predice
**0.1308** y observa **0.3636**: infraconfianza de 2.8×. La no-monotonía viene de los bins bajos,
con 2–4 positivos cada uno.

Es decir: **hay señal y está mal calibrada**, no «no hay señal». Eso es información real y se
registra. **Lo que no se va a hacer es ajustar un tercer mapa de calibración y declarar F3
cumplida.** El patrón «falla, cambio el instrumento, pasa» es exactamente lo que la predeclaración
existe para impedir, ya se han gastado **dos** contratos en F3, y reabrirlo por tercera vez en la
misma sesión sería indistinguible de minería. **Reabrir F3 requiere decisión humana visible**, no
otro contrato escrito por el agente.

### Convergencia con D-042, ahora sobre 3.09× la muestra

Sobre el universo causal completo, con coste que **por primera vez varía por símbolo** (21.7% de los
eventos cargados por encima del suelo de 42bp, hasta 70.9bp):

- **+2.29% anual**, Sharpe 0.565, en f=0.08 —muy por debajo del 0.20 de L042—.
- **Mitades +5.21% / −2.08%: la segunda es NEGATIVA.**
- Por año: 2020 +3.6%, 2021 +9.9%, 2022 +2.2%, 2023 +0.5%, **2024 −4.7%**.

D-042 registró la decadencia sobre los majors. Aquí, sobre 3× la muestra y con costes por símbolo,
**la segunda mitad walk-forward es directamente negativa**. La lectura «mecanismo real y
probablemente en vías de arbitraje» **se refuerza y se endurece**.

### Lo que sigue en pie

La **replicación** vuelve a pasar y con más fuerza: gradiente Z monótono +0.086 / +0.608 / +1.834%,
t por día +1.35 / +4.20 / **+7.98**, y la barra aleatoria queda pulverizada — observado con gate
**+2.724%** contra un **máximo** de 200 sorteos de **+0.161%**. `UNGATED` da **−5.19%**, así que el
gate sigue siendo todo el mecanismo. `SIGN_FLIPPED` pierde.

**Conclusión honesta de la línea:** el mecanismo de agotamiento de cascadas **existe, es
reproducible en 206 símbolos y no es promocionable**. Tres bloqueos independientes, ninguno
removido: multiple testing, la decadencia de D-042 —ahora negativa en la segunda mitad— y F3.

## D-047 — El apalancamiento no compra el floor: multiplica el signo que ya existe

Autoridad: agente, Lineage-046 bajo contrato predeclarado (MISSION-10). Estado: `ACTIVE`.
**Es una restricción permanente, no un resultado de una ronda.**

MISSION-10 §1.4 ordenó probar si una oportunidad de ~2% del subyacente puede dar ~10% sobre margen
a 5× después de costes. Medido: **no**, y la razón es álgebra ahora comprobada.

**La aritmética del floor.** Con apalancamiento `L` y coste de ida y vuelta `c` sobre notional, un
target de +10% neto sobre margen exige un movimiento de **m\*(L) = 0.10/L + c**, que tiende a **`c`**
y no a cero. A 42bp: 3.75% a 3×, **2.42% a 5×**, 1.42% a 10×, 0.92% a 20×.

**La ley medida.** El apalancamiento multiplica `(bruto medio − coste)`. El bruto medio por evento
es **+13.2 bp en el mejor caso** contra un coste de **44.3 bp**, así que la cantidad multiplicada es
negativa y **ningún** apalancamiento ayuda: la pérdida escala linealmente en `L`.

| L | E[neto sobre margen] |
| --- | --- |
| 3 | −0.93% a −1.52% |
| 5 | −2.75% a −3.47% |
| 10 | −5.62% a −6.82% |
| 20 | −11.86% a **−14.46%** |

Cero de 32 celdas con expectativa positiva. **BH-FDR sobre 32 celdas: 0 supervivientes.**

MISSION-10 §1.3 prohibía multiplicar apalancamiento para maquillar un edge débil **como conducta**.
Esto lo convierte en **imposibilidad medida**: no es que esté prohibido, es que no funciona.

**Lo que sí quedó demostrado: la premisa de frecuencia es real.** Quitando el gate de magnitud y
usando un target absoluto derivado del floor, Z=4 da **19,718 eventos = 14.1×** los 1,399 con gate
del padre. El conteo de oportunidades —cuello raíz de todos los bloqueos de este proyecto— **sí se
multiplica por 14 sin tocar apalancamiento**. Lo que falta es un mecanismo cuyo **bruto medio por
evento supere 44bp**, no un multiplicador sobre uno que no lo hace.

**La trampa que este lineage expone, y que es su hallazgo más peligroso.** Contra un null de primer
paso gaussiano por Monte-Carlo (20,000 trayectorias, volatilidad pre-evento del propio símbolo), la
probabilidad observada de alcanzar el target bate al null de forma masiva: **0.279 contra 0.074, un
edge de +20.5 puntos porcentuales y 3.8× el null** — y **pierde dinero**. Un informe que citara sólo
ese edge describiría un mecanismo excelente. **La probabilidad de alcanzar un target no es la
economía de alcanzarlo.**

**Riesgo declarado que queda parcialmente retirado.** El contrato proponía **simular** la pérdida
más allá del stop con saltos de Merton; las barras de 15m permiten **medirla**, y se midió: máximo
**0.21 a 5.21 bp**, media ~0.0005 bp. A distancias de stop de 0.46% a 3.75%, las barras de 15
minutos **prácticamente nunca saltan por encima del stop**. Se retira a esta resolución y a estas
distancias; **no** en tiempo de tick ni con stops más estrechos. Medir lo que se planeaba simular es
una mejora en la dirección honesta y se registra como tal.

**Liquidación:** a L=20, 2.6% a 4.1% por operación, por encima del umbral declarado C6 de 1%. Aun
con economía favorable, L=20 fallaría por riesgo.

## D-048 — Tercera instancia: un control de riesgo calibrado a un objetivo externo destruye el mecanismo

Autoridad: agente, Lineage-046. Estado: `ACTIVE`. **Generaliza D-039 y la explica.**

Mismos eventos, misma ventana, mismo motor:

- **L042**, target = 1.0× la dislocación (≈8%), mayoría timeouts → bruto medio **+0.85%**
- **L046**, target = 2.42% con stop simétrico → bruto medio **−0.23%**

Un stop simétrico y estrecho **trunca la cola derecha** que sostenía el mecanismo. Es la **tercera**
vez que este proyecto encuentra la misma clase de error:

1. **D-039** — paridad de riesgo: tamaño inverso a la magnitud, invirtió el alpha (+$107k → −$16k).
2. **L042** — sin gate de magnitud, cuatro quintiles perdedores pagaban por el único que ganaba.
3. **L046** — stop calibrado a un target externo, trunca la distribución que generaba el edge.

**Regla durable:** un control de riesgo calibrado a un **objetivo externo** —un floor, un target de
retorno, una paridad de riesgo— y no a la **forma del pago** del mecanismo, destruye el mecanismo.
Antes de imponer cualquier control de riesgo nuevo, medir la contrafactual sin él; cuesta una línea
y ya ha cambiado el signo del resultado tres veces.

## D-049 — F3 sigue cerrada: el diagnóstico acertó y no bastó

Autoridad: agente, Lineage-046b bajo contrato predeclarado. Estado: `ACTIVE`. **Confirma D-046.**

D-046 cerró F3 y exigió decisión humana visible para reabrirla. **MISSION-10 §6.1 Ruta A es esa
decisión** —nombra explícitamente calibración out-of-fold y cota conformal—, así que se honró
**estrechamente**: un solo cambio declarado (el mapa se ajusta sobre residuos **out-of-sample
previos** con embargo, en vez del último 30% de la ventana de entrenamiento), sobre un mecanismo
**distinto**, y juzgado sobre un **bloque temporal final retenido** que no participó en ningún
ajuste — una prueba **más dura** que la que F3 falló.

**El diagnóstico era correcto:** la infraconfianza del bin superior baja de **2.78× (L045) a 1.72×**.
Calibrar sobre un tramo adyacente al entrenamiento **sí** comprimía el extremo alto, tal como se
había deducido.

**Y no bastó.** Sobre el bloque retenido: **P1 `FAIL`** (Brier 0.1977 contra base 0.1919), **P2
`FAIL`** (ECE 0.0918), **P3 `PASS`** (lift de deciles +0.1698, p=0.0005). El problema más profundo
en esta etiqueta es la **discriminación**: AUC **0.5698**, contra 0.8677 en la cascada con gate de
L045. **La calibración no arregla una discriminación débil.**

**F3 sigue CERRADA y no habrá cuarto intento** salvo instrucción humana explícita que nombre otra
clase de estimador. El contrato lo declaró antes de correr y se cumple.

**Lo que se conserva como método, no como resultado:** la construcción de calibración sobre residuos
OOS previos con embargo queda disponible y documentada para el siguiente mecanismo, junto con el
segundo hueco que expuso — L043/L045 embargaban el entrenamiento contra el bloque de predicción pero
**nunca el tramo de calibración**.

## D-050 — El pipeline no filtra futuro: primera comprobación empírica, y pasa bit-exacta

Autoridad: agente, MISSION-11, método reimplementado de freqtrade `a765493e` (GPL-3.0, sólo
conceptos). Estado: `ACTIVE`.

Toda la disciplina anti-leakage de este proyecto era **por construcción** —indexado cuidadoso, lags
declarados, sigma sobre una ventana que termina estrictamente antes del evento— más razonamiento y
tests unitarios sobre datos sintéticos. **Ninguno era un test empírico del pipeline completo.** El
razonamiento no detecta los errores que comete el razonamiento.

**Test de invarianza por truncamiento:** recalcular sobre el rango completo y sobre uno truncado
antes, comparar en los timestamps compartidos. Si un valor en `t` cambia porque existían datos
posteriores a `t`, usa el futuro.

**Resultado `INVARIANT`, bit-exacto:** 4,648,126 valores de sigma y 4,639,489 de `jump_z` con
`max|diff| = 0.000e+00`, y **conjunto de eventos idéntico** (3,051 contra 3,051, cero diferencias en
ambos sentidos).

**Qué significa y qué no.** Significa que no llega información futura a sigma, `jump_z` ni la
detección de eventos, y eso **no se seguía** de los tests existentes, que ejercitan el
comportamiento del lag sobre datos sintéticos y no el pipeline completo sobre datos reales. **No**
valida la economía, las etiquetas, el modelo de costes ni la contabilidad de multiple testing, y
**no reabre ningún veredicto cerrado**.

Queda como test de regresión permanente.

## D-051 — Sensibilidad al orden de acumulación en punto flotante: real, acotada y sin efecto en decisiones

Autoridad: agente, MISSION-11. Estado: `ACTIVE`. **Incluye una corrección de mi propia herramienta.**

**Test de invarianza a longitud de historia** (concepto de `recursive-analysis` de freqtrade):
recalcular con distinto historial previo y comparar en el mismo timestamp absoluto.

**Bitwise falla:** `max|Δσ| = 5.9e-05`, `max|Δz| = 2.1e-03`; sólo 42.7% de valores bit-idénticos al
desplazar el origen 400 días. **Y cero de 3,558 eventos cambian.**

**Causa verificada por tres vías, y no es información:**

1. la ruta de sumas acumuladas coincide con una desviación típica calculada **directamente por
   ventana** hasta **3.3e-15** al mismo origen;
2. recalcular al mismo origen es **bit-idéntico**, `max|diff|` exactamente **0**;
3. las diferencias aparecen **sólo** al mover el origen del `cumsum`, que cambia el orden en que se
   acumula el redondeo.

Es una propiedad numérica de **cualquier** estadístico rodante acumulativo. No es leakage.

**`CORRECCIÓN` de mi propia herramienta.** Su primera versión calificó esto `FAIL` con el mensaje
«hay un defecto; todo lo que dependa de esta cantidad es sospechoso hasta que se corrija y se
remidan los lineages afectados». **Eso estaba sobredimensionado** y se escribió antes de establecer
la causa. La suma en punto flotante **no es asociativa**, así que exigir independencia exacta del
origen mantendría el test permanentemente rojo por una razón sin contenido económico. El estándar
honesto —y el que ahora aplica— es **tolerancia declarada más cero cambios de decisión**, siendo el
segundo el que importa. La calificación se corrigió; el criterio no se relajó para pasar, se
sustituyó por el correcto y la corrección queda registrada.

**Excepción declarada.** La elegibilidad cuenta la edad de listado con un acumulado **dentro del
panel**, así que no es invariante: 94.0% de acuerdo, 38.39 contra 35.99 elegibles/día al desplazar
400 días. Dentro de TRAIN es autoconsistente y **conservador** (sólo puede excluir, nunca admitir
antes de tiempo). El runtime forward deliberadamente **no** usa esa construcción: D-036 registra que
un conteo relativo al panel nunca alcanza 90 días en una ventana forward corta y midió **0.00
elegibles/día**, y por eso el sleeve lee el `onboardDate` del venue. Se reporta como **esperado**.

## D-052 — Un timeout ambiguo es el único fallo que puede crear una posición fuera del ledger

Autoridad: agente, MISSION-11, de ccxt (MIT `159e00a7`) y hummingbot (Apache-2.0 `2bfaccc4`).
Estado: `ACTIVE`. **Restricción de diseño a imponer antes de habilitar cualquier ruta de órdenes.**

Dos fuentes independientes convergen en la misma respuesta a un problema que este proyecto **no ha
resuelto porque el envío de órdenes está deshabilitado** — y que se vuelve real en cuanto una
persona ejecute el canary.

**De ccxt, la taxonomía con la división correcta.** `BaseError` se bifurca en `ExchangeError` —el
exchange **respondió**: `InvalidOrder`, `InsufficientFunds`, `DuplicateOrderId`— y `OperationFailed`
—el resultado es **desconocido**—, con `NetworkError` y `RequestTimeout` **bajo el segundo**. Un
timeout ambiguo es el único fallo capaz de crear una posición en el venue ausente de nuestro ledger;
clasificarlo junto a «el exchange te rechazó» sería un error de categoría con consecuencia
financiera. Nuestro `runtime/venue.py` separa `OrderSubmissionDisabled` de `VenueUnavailable`, pero
**no** separa «rechazado con certeza» de «resultado desconocido».

**De hummingbot, el orden correcto de las operaciones.** En `exchange_py_base.py`,
`start_tracking_order` está en la línea **424** y la llamada real a la API en la **479**, con estado
inicial `PENDING_CREATE`. **No existe ventana** en la que una orden exista en el venue y en ningún
sitio local. Nosotros comprometemos el **libro** (`INTENT`) al ledger encadenado antes de que el día
se resuelva —la misma disciplina un nivel más arriba— pero **no cada orden hija antes de su envío**.
`reconcile_fills` ya calcula `unknown`, así que tenemos la mitad de **detección** y no la de
**atribución**.

**Dónde ya somos mejores.** El procedimiento de recuperación de ccxt tiene que **tantear**:
`fetchOrders`/`fetchOpenOrders`/`fetchClosedOrders` y, si no está abierta, `fetchBalance` para
detectar que se llenó entre intentos. Eso es necesario porque su API unificada no asume clave
idempotente del llamante. Nuestro `client_order_id` es
`sha256(candidate|trade_date|symbol|slice|reduceOnly)`, así que la recuperación es **una consulta
idempotente por ese ID exacto**: existe o no existe. **El diseño nuestro es estrictamente superior;
lo que falta es que el procedimiento esté escrito, porque no hay ninguno.**

**Restricciones que quedan registradas para antes de habilitar órdenes:**

1. dividir los errores de venue en **«respondió»** contra **«resultado desconocido»**;
2. escribir los IDs de las órdenes hijas previstas a la cadena **antes** de enviarlas;
3. añadir estados **`PENDING_CREATE`** y `PENDING_CANCEL` al modelo de órdenes;
4. escribir el procedimiento de recuperación por consulta idempotente del `client_order_id`.

Nada de esto se implementa ahora: el envío está deshabilitado y construirlo sin ruta de órdenes
sería sobrearquitectura. Queda como **precondición del canary**, no como trabajo pendiente genérico.

## D-053 — TradingAgents queda rechazado como fuente de señal, con una sola pieza conservada

Autoridad: agente, MISSION-11, TradingAgents Apache-2.0 `a33fd4c0` v0.3.1. Estado: `ACTIVE`.

**Medición que lo decide:** el repositorio completo tiene **cero** ocurrencias de `slippage`,
`commission`, `transaction cost`, `sharpe` y `drawdown`. **No hay modelo de costes ni métrica de
riesgo.** Bajo el floor de MISSION-09 —expectativa neta positiva tras costes completos, cola adversa
cuantificada, riesgo de ruina controlado, probabilidad calibrada— **no puede producir un veredicto
conforme ni en principio**. No es una crítica a su propósito declarado; es que su propósito no es el
nuestro.

**El proyecto se autodescalifica, y merece crédito por decirlo:** «Backtest results are not
guaranteed to match any published figure. Returns depend on the model, the temperature, the date
range, data quality, and the sampling above.» Un instrumento de investigación para este proyecto
tiene que ser **determinista dado un seed**.

**Objeciones estructurales sostenidas:**

- **El look-ahead es estructural, no incidental.** El LLM base fue entrenado con texto **posterior**
  a cualquier fecha histórica que se le pregunte. No se purga ni se embarga como un feature numérico.
- **La diversidad es falsa.** Un agente alcista y otro bajista sobre el mismo backbone son dos
  muestras de **una** distribución con distinto condicionamiento. Su desacuerdo mide sensibilidad al
  prompt, no desacuerdo informativo, y debatirlos no crea independencia.
- **Coste y latencia.** Nuestra rejilla es de 15 minutos sobre 206 símbolos; un debate multiagente
  por símbolo es infeasible en dinero y en reloj a ese ancho.
- **Forma de renta variable.** Sus roles giran en torno a estados financieros y valor intrínseco. No
  hay emisor, ni beneficios, ni balance detrás de un perpetuo.
- **La inyección de prompt es inherente**, no un bug: el sistema ingiere noticias y contenido social,
  así que quien escribe lo que lee puede dirigirlo. Para un sistema cuya salida pudiera convertirse
  en una orden, eso es una superficie de ataque financiera directa.

**Lo que ya está superado aquí.** La crítica adversarial existe en este proyecto en forma **más
fuerte y no-LLM**: contratos predeclarados con criterios de cierre escritos antes del primer número,
nulls con signo invertido y barra aleatoria emparejada, bootstraps agrupados por día, BH-FDR y
retractaciones registradas. Eso es estructura adversarial con **arbitraje reproducible**; un debate
de LLM sustituye el arbitraje reproducible por retórica.

**Lo único que se conserva:** la **salida estructurada** por esquema (`TraderProposal` vía
`bind_structured`), porque impone exactamente la separación que esta misión exige entre **advisory** e
**intención ejecutable**. Una propuesta ligada a esquema es auditable, comparable y rechazable; la
prosa libre no. **Regla dura:** si algún día se usa un LLM en el bucle de investigación de este
proyecto, su salida debe ir ligada a esquema y terminar en un paso con gate humano o de contrato,
**nunca** en una intención que el runtime pueda consumir.

## D-054 — El coste que mató a la familia de cascadas estaba sobreestimado ×1.6–2.7, y aun así la familia sigue en negativo

Autoridad: agente, MISSION-09 §12.1, contrato
`artifacts/freezes/m09_execution_impact_at_size_contract.json` commiteado **antes del primer
número**. Estado: `ACTIVE`.

**Qué era el 42bp.** Todo veredicto de la familia de cascadas se midió contra un round trip de
`2 × (6.0 fee + 3 × 2.0 half-spread + 3 × 3.0 slippage) = 42bp`. La propia herramienta que lo
produjo registra el half-spread como **medido** —0.019bp en BTCUSDT, 0.238 en SOLUSDT, 4.279 en el
nombre más delgado— y el término de slippage como **fallback declarado** que hacía de sustituto de
una única cantidad no medida: el impacto de una orden taker recorriendo el libro. Unos **30 de los
42bp eran un placeholder**, y por D-047 el coste es el término dominante de todo veredicto.

**Medición.** 168 ficheros `bookDepth` con checksum verificado, 12 símbolos, 2023-06-01..14,
39,169 snapshots por símbolo. `bookDepth` da el notional acumulado en cada banda de ±1%..5%, así
que para una orden de Q USDT responde directamente hasta dónde llega. Dos interpolaciones, ambas
cotas superiores porque `bookDepth` **no ve dentro del 1%** y los libros son más densos en el touch.
Estadístico de decisión declarado de antemano: el **marginal**, en el p99 del decil tensionado.

**Resultado al tamaño que esta cuenta opera realmente ($500 = $4,996.30 al 10%, 1×):**

| Condicionamiento | Round trip, peores 10 operables |
| --- | --- |
| p99 del decil tensionado (estadístico declarado) | **15.6bp** |
| p99 del 1% de libros más delgados | **25.6bp** |
| peor snapshot único, tras cribado | **37.0bp** |
| constante heredada | 42.0bp |

El **suelo es 13.0bp y es casi todo fees**: `2 × 5.5 + 2 × 1.0`. A $500 el impacto en BTC y ETH es
**0.0bp**. Se arrastra hacia delante **26bp**, el número conservador, no el declarado — y conviene
notar que 42bp supera incluso al **peor snapshot único observado** en cualquier nombre operable.

**Los libros no se evaporan bajo tensión, y esto refuta el multiplicador ×3.** La elasticidad de la
profundidad al movimiento absoluto es **−0.02 a −0.07** (t entre −35 y −95): en el decil superior de
movimientos la profundidad es el **80–94%** de lo normal, y el 1% de libros más delgados conserva el
**32–67%** de la mediana. Ninguna observación sostiene triplicar half-spread y slippage.

**Y NO rescata nada.** El bruto medio por evento de la familia es **+13.2bp**, por debajo de 15.6bp
y muy por debajo de 26bp: **sigue siendo negativa**, ahora por −2.4bp en vez de por −29bp.
**Ningún veredicto se recalcula**; L042, L045 y L046 quedan como están y F3 sigue cerrada por gate
humano. Lo que cambia es **el listón de los mecanismos futuros: de 44bp a 26bp conservador y 16bp
central**, es decir la §12.1 de `PROJECT_STATE` estaba pidiendo un umbral 1.7–2.7× demasiado alto.

**Por qué esto no es relajar un floor tras verlo fallar.** El motivo se declaró **dentro del
contrato**: los fallos repetidos identificaron **qué parámetro domina**, y aprender eso de un fallo
es legítimo. La regla R2 prohíbe la versión ilegítima —recalcular un veredicto consumido— y un test
la fija: si el coste revisado cayera alguna vez por debajo de los 13.2bp de bruto, ese test rompe.
Además el placeholder era conservador **por declaración propia**; sustituir un placeholder por una
medición es hacer el trabajo que el placeholder aplazaba, no rebajar un criterio.

**Corrección propia, dentro de esta misma decisión.** El primer cribado de artefactos sumaba los dos
lados del libro, así que un snapshot medio escrito podía **esconderse detrás del lado sano**: por eso
ETHUSDT llegó a marcar 113bp de round trip sobre un libro de $106M. Cribado **por lado**, ETHUSDT
son 13.0bp y el culpable era **1 snapshot de 39,169**. Y los máximos de movimiento que primero leí
como 7.4% eran **aritmética sobre huecos** de la serie: sólo con snapshots contiguos el mayor
movimiento real es **3.776%**, es decir **0.472× la escala de evento**. Ambas correcciones quedan
registradas, no editadas.

**Límite que manda sobre la transferencia.** Los 12 símbolos son mayormente majors; el más delgado
medido tiene un libro de banda 1 de ~$690k. **El número revisado vale para esa banda de liquidez**, y
para nombres más delgados que eso la constante **no se baja** sin sus propios datos de profundidad.
La cadencia de snapshot es de ~43s, no un fill, y el condicionamiento llega a 0.472× la escala de
evento: la extrapolación de la elasticidad a un 8% dice que el coste apenas sube, y **precisamente
por ser extrapolación no se usa como número de decisión**, igual que L041 rehusó usar su ajuste
extrapolado de spread.

## D-055 — La capacidad, no el edge, es el muro del escalado: crecer la cuenta ×20 reduce el universo operable de 10 nombres a 4

Autoridad: agente, MISSION-09 §12.1, mismo contrato y misma medición que D-054.
Estado: `ACTIVE`.

El coste no es una constante: es **una función del tamaño contra la profundidad**. Para una orden
dentro de la banda 1, `round_trip_bp ≈ 13.0 + 100 × Q/N_ask + 100 × Q/N_bid`, con `N` el notional
en reposo de ese lado. Eso convierte el coste en una **tabla de capacidad**: el mayor notional cuyo
round trip aún cabe bajo un listón, evaluado en el 1% de libros más delgados.

**Notional máximo bajo 26bp:** BTCUSDT $3.39M · ETHUSDT $1.06M · XRPUSDT $28,300 · DOGEUSDT $11,442
· ADAUSDT/LINKUSDT/SOLUSDT $7,762 · KAVAUSDT $1,871 · WAVESUSDT $861 · SNXUSDT $756. La **mediana de
los 10 operables aguanta $7,762** y el más delgado $756.

**La consecuencia que nadie había cuantificado.** A la cuenta actual —$4,996.30 al 10%, es decir
$500 por operación— la capacidad **no muerde en 8 de 10 nombres**. A $100,000 con la misma fracción
son $10,000 por operación, y bajo 26bp sólo **BTCUSDT, ETHUSDT, XRPUSDT y DOGEUSDT** lo soportan.
**Multiplicar la cuenta por 20 divide el universo operable por 2.5**, y lo hace precisamente sobre
los nombres delgados donde la familia de cascadas encuentra sus dislocaciones.

Esto reordena una creencia del proyecto: `PROJECT_STATE` §1 nombraba «tamaño de cuenta» como cuello
de botella de la familia transversal, dando por hecho que **más capital ayuda**. Para cualquier
mecanismo que dependa de nombres delgados, más capital **encarece**, y el stretch de 1,000% anual
choca con esta tabla antes de chocar con cualquier estadístico. No es un veredicto sobre ningún
candidato: es una restricción de diseño que toda propuesta agresiva futura debe declarar y respetar.

## D-056 — Los 26bp son evidencia condicionada, no una constante universal

Autoridad: **mandato explícito del usuario**, 2026-08-05, cualificando D-054. Estado: `ACTIVE`.
**Vinculante para toda campaña futura.**

D-054 midió el término de impacto y bajó el round trip conservador de 42bp a **26bp** a $500 de
notional. Ese número **no es una constante del proyecto**. La medición cubre **12 símbolos**
—mayormente majors, el más delgado con banda 1 de ~$690k— durante **14 días de junio de 2023**, con
snapshots cada ~43s y sin reposición, cola ni selección adversa. Cuatro reglas de uso:

1. **Usar ~26bp sólo** para los símbolos, tamaños y condiciones de profundidad que la medición
   respalda. Fuera de esa banda el número no aplica.
2. **No extrapolarlo automáticamente a los 206 símbolos.** El universo de eventos es mucho más
   delgado que el panel medido, y el coste crece con `Q/N` sin cota superior útil.
3. **Usar coste por símbolo y por tamaño cuando existan datos**, con la forma
   `round_trip_bp ≈ 13.0 + 100 × Q/N_ask + 100 × Q/N_bid` dentro de la banda 1, y no un escalar.
4. **Mantener supuestos conservadores donde falten datos** — el fallback declarado sigue siendo
   **42bp**, no 26bp.

Y la conclusión que **se conserva intacta**: **bajar el hurdle no rescató ninguna estrategia
anterior.** El bruto medio por evento de la familia de cascadas es **+13.2bp**, por debajo incluso del
estadístico más generoso (15.6bp). L042, L045 y L046 siguen cerradas, F3 sigue cerrada por gate
humano, y ningún veredicto consumido se recalcula con el coste revisado. Un coste menor amplía el
espacio de búsqueda **futuro**; no reabre el pasado.

## D-057 — Autoría Git exclusiva del usuario

Autoridad: **mandato explícito del usuario**, 2026-08-05. Estado: `ACTIVE`. **Obligatoria para toda
acción futura.**

Toda acción Git se atribuye **exclusivamente al usuario** y usa únicamente su identidad configurada,
verificada antes de crear commits:
`Israel Cervantes Juárez <israelcervantes31416@users.noreply.github.com>`, coincidente con la cuenta
GitHub `israelcervantes31416`. La identidad global **no se modifica** salvo necesidad.

**Prohibido** en commits, merges, pull requests, ramas, títulos, cuerpos, logs, changelogs, trailers y
metadatos: nombres de herramientas o proveedores de IA, nombres de modelos, la palabra «agent», firmas
automáticas y líneas `Co-Authored-By` de terceros. El historial se redacta como trabajo realizado
exclusivamente por el usuario.

**Consecuencias operativas ya aplicadas:**

- el PR #11 se fusionó **en local** con `git merge --no-ff`, no vía el servidor, porque un merge
  server-side registra `GitHub <noreply@github.com>` como committer;
- el cuerpo del PR #11 se limpió antes de fusionar;
- las entradas nuevas de `log.md` y `DECISIONS.md` se redactan sin atribución de terceros, y la
  autoridad se cita como **usuario** o como **contrato predeclarado**, nunca como «agente».

**Límite declarado:** los commits históricos **ya fusionados** conservan sus trailers previos. El
usuario prohibió expresamente reescribirlos sólo para retirar atribuciones, y reescribir historia
fusionada exigiría force-push, que el contrato prohíbe. La regla rige de aquí en adelante.

## D-058 — G001 `NO_PASS`: el flujo agresivo no deja deriva operable, y el control que lo cerró no fue el que yo creía

Autoridad: contrato predeclarado `artifacts/freezes/g001_absorption_impact_contract.json`,
MISSION-12. Estado: `ACTIVE`. Primera lineage greenfield, **cerrada**.

**Hipótesis.** El par (flujo agresivo firmado, movimiento realizado) separa dos estados que una
señal sólo-precio no distingue: agresión contra libro delgado, y **absorción** —agresión que no
mueve el precio porque hay tamaño pasivo al otro lado que no ha terminado—. El flujo con
resolución de barra nunca se había usado aquí: sólo existía colapsado a un agregado diario.

**Resultado `C1`.** Con **~2 millones de operaciones por celda** sobre **1,792 días**, el mejor de
los 12 estadísticos declarados es **+1.54bp** bruto (MOVE_WITHOUT_FLOW, h=16) contra un coste de
**42bp**: falta por **40.5bp**, y su IC bootstrap 95% **incluye el cero**. Es un veredicto de
**magnitud, no de potencia**: la muestra es enorme y mide con precisión que el efecto es ~0.

**Y `C4` a la vez, que es el hallazgo real.** Permutar el flujo entre símbolos dentro del mismo
timestamp —conservando volatilidad y estructura temporal, destruyendo sólo el emparejamiento—
reproduce los resultados: la parte **atribuible al flujo** queda entre **−1.31bp y +1.92bp**, y en
la celda mejor son **+0.44bp**. Lo poco que había era **estructura de volatilidad, no flujo**.

**Conocimiento que se conserva.** `VACUUM` es negativa y **estable en ambas mitades**: ir **con** el
agresor hacia un libro delgado pierde ~2bp. Es reversión tras agresión, con el signo correcto, y
**ese es el retorno que cobra quien provee liquidez, no quien la consume**.

**`CORRECCIÓN` a mi propio diseño de controles.** `SIGN_FLIPPED` **no es un control informativo**
para una media de retorno por operación: invertir el lado **niega la media por construcción** y no
puede fallar. Comprueba consistencia de código, no realidad de la señal. El contrato lo listó como
control real y no lo era aquí; sí lo sería con salidas o stops asimétricos. `OFI_SHUFFLED` fue el
control decisivo. Queda registrado.

**Consecuencia declarada.** El par flujo-movimiento **se conserva como variable de estado** para
condicionar otros mecanismos, y ese reuso exige contrato propio. No se intenta una segunda
calibración de esta familia. Detalle en [[Order Flow Has No Tradeable Drift]].

## D-059 — Dos familias independientes mueren contra la misma pared, y la pared es cruzar la horquilla

Autoridad: síntesis de D-047, D-054 y D-058, MISSION-12. Estado: `ACTIVE`.
**Reorienta la siguiente prioridad.**

Dos familias medidas sobre el mismo universo, con mecanismos y resoluciones distintas:

| Familia | Bruto medio por evento | Coste | Neto |
| --- | --- | --- | --- |
| Agotamiento de cascadas (L041–L046) | **+13.2bp** | 42bp | **−29bp** |
| Estado de flujo agresivo (G001) | **+1.54bp** máx | 42bp | **−40bp** |

**Las dos mueren por el mismo término, y no es el alpha: es el coste.** Y todo lo medido hasta
ahora asume **cruzar la horquilla en las dos patas**. En Binance USD-M tier 0 el fee **maker es
2bp** contra **5bp taker**, y una orden pasiva **no paga horquilla**. Un round trip maker-maker es
del orden de **4bp de fees** frente a **42bp**: una reducción del hurdle de **~10×**, mucho mayor
que cualquier mejora plausible del bruto.

**Y el propio G001 apunta ahí.** La celda `VACUUM` dice que la reversión tras agresión es real y
estable. Cobrar esa reversión es exactamente lo que gana **quien provee** liquidez. El mecanismo
está diciendo que el lado correcto de la operación es el pasivo.

**La parte difícil, declarada antes de medir:** los fills maker están **adversamente
seleccionados**. Te llenan cuando el precio viene hacia ti y no te llenan cuando se va. Cualquier
backtest maker que asuma fill al precio publicado es fraudulento. La siguiente lineage debe usar
una **regla de fill conservadora** que cobre la selección adversa en vez de suponerla ausente:
llenar sólo si el precio **negoció realmente** en el nivel, lo que por construcción sólo ocurre
cuando el mercado se movió en tu contra.

**Siguiente prioridad exacta:** medir si la ejecución pasiva convierte alguna de estas ventajas
medidas en neto positivo, bajo fill conservador y con la selección adversa **medida, no asumida**.
Esto **no reabre** ningún veredicto: L042, L045, L046 y G001 quedan cerradas con coste taker. Es una
pregunta nueva sobre el **método de ejecución**, y por el criterio de valor de MISSION-11 —sólo
cuenta una reducción verificable de coste— es lo de mayor valor esperado disponible.

## D-060 — G002 `C1`: la ejecución pasiva no crea economía neta, y la selección adversa es plana en la distancia

Autoridad: contrato predeclarado `artifacts/freezes/g002_passive_execution_contract.json`,
MISSION-12. Estado: `ACTIVE`. Segunda lineage greenfield, **cerrada**.

**El control era el objeto del estudio, y el control pierde en las nueve celdas.** `RANDOM` da
**−10.15bp por señal** en los parámetros primarios y entre **−3.71 y −17.56bp** en toda la rejilla
(k, m). Ninguna combinación es positiva → **`C1`: la ejecución pasiva no rescata una ventaja débil.**

**La medición que importa: la selección adversa vale ~17bp por fill.** `RANDOM` da **−17.08bp por
operación llenada** con un coste de fees de sólo 4–8.5bp, así que el bruto de un fill pasivo aleatorio
es de unos **−9 a −13bp**. Eso es lo que cuesta obtener un fill pasivo: te llenan precisamente cuando
el precio viene hacia ti y sigue.

**Y es PLANA en la distancia, que es lo que cierra la ruta.** El neto por señal mejora al alejar la
orden (−17.6 → −12.4 → −6.6 con m=0.25), y eso invita a extrapolar. Pero el neto **por fill** apenas
se mueve: **−17.71, −17.08, −16.52** con m=0.5 al pasar k de 0.25 a 1.0, mientras la tasa de fill cae
**0.776 → 0.594 → 0.315**. La mejora del neto por señal es **dilución por no operar**, no mejora
económica. Alejar la orden no compra mejores fills: compra menos fills.

**Las dos señales sí baten al control, y por eso no basta.** `VACUUM_REVERSION` **+2.73bp** sobre
`RANDOM` y `DISLOCATION_REVERSION` **+0.77bp**: la señal de G001 es real y reaparece aquí de forma
independiente. Pero **+2.7bp de señal contra ~17bp de selección adversa** es un cuarto de lo
necesario. No es que falte precisión: falta un orden de magnitud.

**Hallazgo lateral: el target apretado destruye valor.** La cláusula P5, que fuerza **todas** las
salidas a cierre taker, sale **mejor** que el primario: `RANDOM` **−6.34** contra **−10.15**. Es decir,
el target de 0.5σ **corta la cola favorable** y eso cuesta más que los 4.5bp extra de fee. Tras un
fill pasivo el precio **sigue revirtiendo más allá** del target. Coincide con el gradiente en m
(−20.9 → −17.1 → −11.1 por fill al ampliar el target) y confirma D-048: un control de riesgo
calibrado a comodidad destruye el mecanismo.

**Sesgo del modelo de fill: declarado y SIN signo.** Exigir penetración estricta **sobre-selecciona
los fills adversos** —una orden al frente de la cola también se llenaría cuando el precio sólo toca,
y esos fills son menos adversos—, lo que hace **pesimista** la cifra. Pero la posición en cola también
implica que penetrar **no garantiza** un fill, lo que la hace **optimista**. Las dos direcciones
existen y estos datos **no pueden resolver cuál domina**. Consecuencia: la ruta se cierra **con esta
evidencia**, y reabrirla exige **datos de libro de órdenes**, no un supuesto más amable. Cambiar el
supuesto después de ver el resultado es exactamente lo que la predeclaración impide.

**Dos defectos propios, corregidos y registrados.** La primera corrida devolvió NaN en todo: las
operaciones cuya barra de salida no tenía precio —símbolo deslistado a media posición— se puntuaban
igual y el NaN contaminaba toda media. Ahora se excluyen de numerador y denominador y **se cuentan**;
ponerlas a cero habría sido peor, porque afirmaría un resultado plano para un deslistado. Y peor aún:
**la lógica de veredicto leyó ese NaN como aprobado**, porque `NaN <= base` es falso y la cadena caía
en «la señal bate al bounce» sobre un estudio que no había calculado nada. Ahora un estadístico no
finito es `VOID`, `aggregate()` levanta excepción, y un test construye la entrada exacta que lo habría
cazado.

## D-061 — El cuello no es el coste: es el cociente coste/magnitud, y sólo es favorable a horizonte multidía

Autoridad: síntesis de D-047, D-054, D-058, D-059 y D-060, MISSION-12. Estado: `ACTIVE`.
**Reorienta la prioridad del proyecto.**

Tres estudios independientes, mismo universo, y convergen:

| Estudio | Magnitud disponible | Coste | Neto |
| --- | --- | --- | --- |
| Cascadas L041–L046 | +13.2bp por evento | 42bp taker | −29bp |
| Flujo agresivo G001 | +1.54bp máx | 42bp taker | −40bp |
| Ejecución pasiva G002 | +2.73bp de señal | ~17bp de selección adversa + 4bp fees | −7bp |

**D-059 concluyó que la pared era el coste. Eso era incompleto y queda corregido:** la pared es el
**cociente entre coste y magnitud de la señal**, y a 15 minutos ese cociente es adverso por
construcción. Bajar el coste de 42bp a ~21bp no sirve cuando la señal mide 1–13bp. La ejecución pasiva
**sí** redujo el coste —de 42bp de cruce a ~21bp entre selección adversa y fees— y **siguió sin
bastar**, que es justamente la prueba de que el problema no era el coste solo.

**Dónde el cociente sí es favorable, y ya está medido.** A horizonte diario el movimiento típico de un
alt es del orden de **400bp**, así que 42bp es ~10% del movimiento en vez de ~300%. Y no es teoría:
**la única economía netamente positiva que este proyecto ha encontrado en 46 lineages es la familia
diaria** —L035, **7.49% anual** a riesgo honesto, Sharpe 1.367, 20/20 floors—. Funciona precisamente
porque el coste deja de morder.

**Corolario incómodo y explícito:** el giro de MISSION-09 hacia el intradía movió el proyecto **hacia
el horizonte donde el coste domina**. Ese giro produjo mecanismos reales —las cascadas replican en 206
símbolos y el sign-flip pierde 12%/año— y ninguno operable. La evidencia no dice «no hay señal
intradía»; dice **«la señal intradía disponible es un orden de magnitud menor que el coste de
obtenerla a este tamaño de cuenta»**.

**Siguiente prioridad, y es donde va el esfuerzo:** subir el **Sharpe** de la familia multidía por
**amplitud**, no subir el retorno por operación. Por la ley fundamental, IR ≈ IC × √amplitud: con
Sharpe 1.367 sobre **40 símbolos congelados y 8 legs**, el proyecto nunca ha probado la misma clase de
señal sobre el **universo causal point-in-time de 206 símbolos** con construcción neutral al mercado.
Eso multiplica la amplitud disponible sin exigir un IC mayor, y el coste a ese horizonte no es
vinculante. **Cero de las 46 lineages ha hecho esa prueba.**

## D-062 — Aprender retornos absolutos borra el único prior económico que sí funciona

Fecha: 2026-08-07. Autoridad: G009, MISSION-12. Estado: `ACTIVE`.

G009 fue el primer harness común de modelos adaptativos: ridge, logística, boosting, cuantiles y
ensemble, todos congelados y walk-forward. Ninguno produjo gross edge material (rango anual
−0.28%…+0.70%); el turnover añadió 3.54%…6.31% de coste y dejó −3.46%…−6.56% neto. No es un caso de
accuracy insuficiente ni de costes exagerados: el target absoluto no recuperó la estructura de
momentum persistente que sostiene L035.

Consecuencia: **G009 queda cerrado sin retuning.** El siguiente uso legítimo de aprendizaje conserva
el mecanismo L035 intacto y pregunta si una meta-política causal mejora su asignación de riesgo.
Volver a un modelo absoluto exige información nueva o un mecanismo distinto, no más hiperparámetros.
Evidencia: `artifacts/freezes/g009_adaptive_challenger_contract.json`,
`artifacts/results/g009_adaptive_challenger.json`.

## D-063 — El modelo identifica estados adversos, no una escala monotónica de convicción

Fecha: 2026-08-07. Autoridad: G010/G010b, MISSION-12. Estado: `ACTIVE_LIMITED`.

Preservar L035 y aprender sólo exposición produjo el primer screen survivor adaptativo: 8.36% neto
contra 6.97% en fechas iguales. La auditoría pareada lo cerró como challenger: CI95 del delta
−0.89…+4.66pp, sólo 6/11 ventanas mejoran, DD y ES empeoran. La causalidad sí pasa bit-exacta.

El conocimiento reusable es más estrecho: el bucket adverso realizó −9.07% anual a 0.5×, el normal
13.74% a 1× y el supuesto bucket de alta convicción sólo 7.37% a 1.5×. Por tanto el modelo contiene
información para **abstención**, no evidencia para upsize. G010 no se retunea. G011 predeclara una
nueva política `FLAT`/1×, reconociendo que fue seleccionada sobre TRAIN consumido.

Evidencia: `artifacts/results/g010_adaptive_champion_overlay.json`,
`artifacts/results/g010b_boosted_meta_audit.json`.

## D-064 — La abstención mejora riesgo, pero la información actual no generaliza el gate

Fecha: 2026-08-07. Autoridad: G011, MISSION-12. Estado: `ACTIVE_LIMITED`.

Convertir el forecast adverso en `FLAT` elevó L035 de 6.97% a 8.87%, Sharpe 0.744→1.035 y mejoró
DD/ES. Aun así falló el contrato: delta +1.90pp <2pp, 6/11 ventanas, segunda mitad −1.03pp y CI95
del delta −1.01…+5.56pp. G011 queda cerrado sin mover el umbral.

La inferencia útil no es «casi pasa», sino que abstenerse puede preservar capital y las features
actuales no identifican el estado de forma estable. La siguiente prueba requiere información nueva;
G012 predeclara OI y posicionamiento públicos point-in-time. Evidencia:
`artifacts/results/g011_utility_flat_gate.json`.

## D-065 — Los estados HMM son reales pero ambos tienen utilidad L035 positiva

Fecha: 2026-08-07. Autoridad: G013, MISSION-12. Estado: `ACTIVE`.

El HMM causal de dos estados pasó disciplina temporal, pero en cada refit ambos estados tuvieron
utilidad futura L035 positiva. Casi siempre replicó al champion y perdió 0.25pp. G013 queda cerrado
sin buscar tres estados ni cambiar features.

G009–G013 agotan overlays sobre la información actual. G014 congela OI/posicionamiento y requiere
autorización humana para B33 SELECTION 2024. Evidencia:
`artifacts/results/g013_hidden_regime_utility.json`.

## D-066 — La frontera activa es 10× final en ~12 meses, neta y sin leverage

Fecha: 2026-08-07. Autoridad: mandato humano explícito, MISSION-12. Estado: `ACTIVE`.

El objetivo se evalúa como **equity final ≥10× equity inicial**, no como etiqueta porcentual. El
crecimiento debe proceder de alpha, payoff natural, frecuencia, capital recycling, compounding,
breadth, horizontes, sleeves independientes, abstención y asignación; gross agregado nunca supera
1.0 en la línea activa. Esto sustituye sólo el uso de leverage para alcanzar la ambición terminal.

Consecuencia adversarial: L035 sigue intacta en prospectivo pero deja de ser el centro de la búsqueda;
7.49% anual no es un precursor cuantitativamente cercano a 10×. G014/B33 permanece cerrado y no
bloquea. G015 cambia el objeto aprendido de retorno medio a **probabilidad, utilidad logarítmica y
tiempo de primer paso de movimientos que dejan +10% neto**, en walk-forward DEVELOPMENT y con capital
reciclable. Evidencia contractual:
`artifacts/freezes/g015_first_passage_distributional_contract.json`.

## D-067 — First-passage tiene techo, pero la discriminación y el truncamiento destruyen la economía

Fecha: 2026-08-07. Autoridad: G015, MISSION-12. Estado: `ACTIVE`.

G015 midió 364,448 side-events causales y un oracle top-decile enorme: el sustrato tiene magnitud y
frecuencia suficientes en principio. El modelo real, walk-forward y calibrado sólo con pasado,
seleccionó 1,713 trades/año-equivalente 575 y perdió **29.74% geométrico anual**, Sharpe −1.325,
DD 77.49%, ES95 diario −3.22% y ruina bootstrap 87.75%. El target rate fue 28.20% contra 26.51%
uncondicional, muy por debajo del ~35% requerido por +10/−5 después de costes. Peor: el score de
log-growth no fue monotónico fuera de muestra; subirlo redujo utilidad.

No se retunea G015. La conclusión no es que las colas sean impredecibles en general: es que clasificar
primer paso y liquidar a +10/−5 convierte el problema en una frontera de probabilidad muy exigente y
corta precisamente la cola favorable capaz de pagar 10×. G016 conserva el target +10% como
probabilidad informativa, aprende utilidad neta a 14/30d y usa una salida sin profit cap: invalidación
de estado tras 7d o 60d máximo. Evidencia: `artifacts/results/g015_first_passage_distributional.json`,
`artifacts/results/g015_first_passage_trades.jsonl`.

## D-068 — Preservar colas corrige el signo, pero OHLCV no identifica suficientes episodios 10×

Fecha: 2026-08-07. Autoridad: G016, MISSION-12. Estado: `ACTIVE`.

G016 eliminó el profit target y mantuvo trades hasta invalidación de estado. El resultado pasó a
**+2.16% geométrico anual**, Sharpe 0.269, DD 12.49%, sin ruina; los 13 trades promediaron **+7.23%
neto** y 4 superaron +10%. La corrección de payoff funcionó, pero el sistema quedó 97.46% FLAT y
produjo sólo 4.46 trades/año. No es challenger ni una ruta cuantitativa hacia 10×.

No se rebajan los hurdles ni se retunea el modelo. La información OHLCV actual agota esta versión:
el siguiente test legítimo debe aportar un sensor causal sobre participación y crowdedness. G017 usa
sólo B33 DEVELOPMENT y compara el mismo learner BASE contra BASE+OI/mark/funding/intraday-state; no
abre B33 SELECTION. Evidencia: `artifacts/results/g016_uncapped_trend_survival.json`,
`artifacts/freezes/g017_oi_participation_trend_contract.json`.

## D-069 — OI/funding Binance no añaden discriminación; la siguiente información debe ser externa

Fecha: 2026-08-07. Autoridad: G017, MISSION-12. Estado: `ACTIVE`.

En B33 DEVELOPMENT, el brazo BASE no abrió trades bajo el hurdle 10×. Añadir OI, mark-basis,
funding e intraday state abrió cuatro y produjo **−5.48% geométrico anual**, Sharpe −0.882. La
diferencia log anual contra BASE fue −5.64pp, CI95 −18.83…+2.61 y P(sensor>base)=15.35%.
La información de participación del mismo perp no resuelve la identificación.

No se abren subsets ni B33 SELECTION. G018 predeclara una fuente distinta: volumen y precio spot
Coinbase frente a Binance USD-M. La hipótesis causal es que una tendencia financiada por demanda cash
externa sobrevive mejor que una dominada por OI/funding del perp. La adquisición es pública,
read-only, sin autenticación y estrictamente DEVELOPMENT. Evidencia: `artifacts/results/g017_oi_participation_trend.json`,
`artifacts/freezes/g018_cross_venue_spot_leadership_contract.json`.

## D-070 — Spot externo contiene información débil; el cuello exige asignación portfolio y listings

Fecha: 2026-08-07. Autoridad: G018, MISSION-12. Estado: `ACTIVE`.

Coinbase spot elevó el brazo comparable de −0.22% a **+1.01% geométrico anual** y Sharpe −0.031→
0.201, pero produjo seis trades, sólo ganó 2/6 ventanas, empeoró ES y el bootstrap del delta fue
+1.23pp log/año con CI95 −4.72…+7.54 y P(delta>0)=64.8%. La hipótesis spot-led es plausible pero
demasiado débil y escasa; G018 queda cerrado sin subsets.

La revisión expuso además un supuesto heredado contrario a 10×: todos los motores recientes exigían
90 días de listing history, excluyendo la fase de price discovery de mayor dispersión. La regla de
90d es correcta para reproducir L035, no una ley de operabilidad. G019 no la relaja dentro de la misma
lineage: crea un mecanismo portfolio distinto con cohortes 7–30/31–90d, costes más duros y asignación
online entre sleeves, junto a controles establecidos. Evidencia:
`artifacts/results/g018_cross_venue_spot_leadership.json`,
`artifacts/freezes/g019_online_lifecycle_portfolio_contract.json`.

## D-071 — Listings no contienen el salto; queda beta direccional como payoff distinto

Fecha: 2026-08-07. Autoridad: G019, MISSION-12. Estado: `ACTIVE`.

G019 midió 8,350 symbol-days early y 18,626 discovery, con costes 84bp y sin survival filter. Ningún
sleeve alcanzó simultáneamente utilidad diaria `ln(10)/365` y P(+10%/14d)≥0.5; allocator y controles
quedaron FLAT. La atribución congelada tampoco ocultó un survivor: listings long/short destruyeron
capital; el mejor primitivo, momentum establecido 30d long, fue apenas 1.067× anual con DD ~99% bajo
los eventos adversos declarados. Reducir hurdles fabricaría frecuencia, no 10×.

La ruta OHLCV restante cambia el objeto económico: capturar el beta direccional completo de ciclos
alcistas/bajistas con una cesta high-beta y salida sólo al cambiar el estado. G020 usa HMM causal de
tres estados y mapea cada estado a LONG/SHORT/FLAT exclusivamente con training. No modifica G013:
allí ambos estados tenían utilidad L035 positiva; aquí las acciones son direccionales y el payoff es
otro. Evidencia: `artifacts/results/g019_online_lifecycle_portfolio.json`,
`artifacts/freezes/g020_directional_regime_beta_contract.json`.

## D-072 — El dominio histórico actual queda cerrado; forzar beta destruye geometría

Fecha: 2026-08-07. Autoridad: G020, MISSION-12. Estado: `SUPERSEDED_BY_D073` en su conclusión global;
la evidencia y el cierre de la especificación G020 permanecen vigentes.

G020 aplicó un HMM causal de tres estados a 973 días walk-forward y resolvió cada mapping sólo con
training purgado. Ningún estado alcanzó a la vez utilidad diaria `ln(10)/365` y probabilidad mínima
de campaña +10%; por contrato, el candidato y el control HMM de dos estados quedaron totalmente
`FLAT`. Esto es abstención correcta, no una estrategia rentable.

Forzar dirección mostró por qué no se relaja el hurdle: always-long terminó en 0.535×, −20.92%
geométrico anual, DD 77.86%, ES95 diario −10.80% y ruina bootstrap 65.25%; always-short perdió
69.93% geométrico anual y BTC60-sign 63.70%. La aritmética positiva del control long (+17.84% anual)
era engañosa frente a su geometría negativa y a eventos de desaparición adversos.

G015–G020 ya usaron materialmente probabilidad calibrada, distribuciones de primer paso,
supervivencia, utilidad geométrica, asignación online y estados ocultos como generadores de alpha.
La hipótesis de subexplotación era correcta al inicio y queda corregida; esos métodos no descubrieron
una economía cercana a 10× en OHLCV, ciclo de listing, OI/funding Binance ni spot Coinbase diario.
El cierre es del **dominio histórico actual**, no del objetivo. Desde aquí sólo procede evidencia
genuinamente prospectiva o un split sellado con autorización humana explícita; no más estimadores,
subsets ni hurdles menores sobre la misma matriz. Evidencia:
`artifacts/results/g020_directional_regime_beta.json`.

## D-073 — 10× es una propiedad del sistema; DEVELOPMENT continúa

Fecha: 2026-08-07. Autoridad: mandato humano explícito, MISSION-12. Estado: `ACTIVE`.

La frontera de equity final ≥10× en ~12 meses pertenece al sistema completo. No es un hurdle que cada
sleeve, señal, régimen, modelo u horizonte deba superar aisladamente. Un componente es elegible si su
contribución marginal mejora materialmente crecimiento geométrico, expectativa, riesgo o independencia,
aunque su retorno standalone sea menor.

La aspiración del conjunto de señales agresivas es ≥+10% neto medio realizado por señal sobre winners,
losers, invalidaciones, costes, missed fills y tails. No es un target fijo ni permiso para seleccionar
sólo winners. G019/G020 siguen midiendo correctamente sus contratos; queda retirada únicamente la
inferencia de que agotan DEVELOPMENT o todo el dominio informativo.

DEVELOPMENT reversible continúa sin abrir B33 ni otro split sellado. La siguiente búsqueda prioriza
información causal nueva capaz de distinguir oportunidades extraordinarias —en particular flujo
forzado/deleveraging observado directamente o mediante sensores point-in-time— y evalúa contribución
portfolio, no suficiencia 10× standalone.

## D-074 — Forced flow directo aporta un componente material sólo post-evento; medirlo forward

Fecha: 2026-08-07. Autoridad: G021–G026, MISSION-12. Estado: `ACTIVE_LIMITED_PROSPECTIVE`.

G021B amplió sin cambiar mecánica el sensor directo COIN-M a 33 mercados. En 127 días pseudo-OOS:
equity 1.03945×, +11.76% geométrico anualizado, Sharpe 1.480, DD 1.60%, ES95 −0.958%, 45 trades a
+0.922% neto medio y +0.415% bajo 84bp. Añadido a L035 aportó +11.12pp/año de log-growth con
correlación activa −0.033. Es un **componente material bajo D-073**, no promoción: primera mitad
negativa, 2/5 ventanas positivas, ES combinado peor y sólo dos señales agresivas a +2.19% medio.

Las falsificaciones ubican el mecanismo. Convertir eventos en clusters dejó el policy `FLAT` (G022);
Coinbase spot intradía no eligió ningún OOS y perdió contra su control stale (G023); neutralizar beta
volvió −0.456% el par mientras el mismo alt unhedged dio +1.13% (G024); anticipar la cascada con
hazard boosting produjo 162 señales a −0.657% y −28.0% geométrico, peor con OI/funding que sin ellos
(G026). No se retunea. En las representaciones consumidas, el valor medido existe **después** de la
liquidación directa, en dirección absoluta y sin hedge; no antes del evento, no en spot-confirmation
y no en residual beta-neutral.

El archive post-sello no publica `liquidationSnapshot` (G025: 9/9 probes 404, control kline 200), por
lo que no se sustituyó la fuente. G025A usa el stream público merged UM/CM `!forceOrder@arr`, quedó
`CONNECTED` y capturó su primer snapshot in-universe con receipt comprometido. La colección prueba
disponibilidad y causalidad prospectiva, no rentabilidad. G021B se preserva inmutable hasta acumular
resultados resueltos; B33/2026H1 continúan cerrados. Evidencia:
`artifacts/results/g021b_broad_forced_flow.json`,
`artifacts/results/g026_forced_flow_hazard.json`,
`artifacts/results/g025a_force_order_checkpoint.json`.

## D-075 — Una sola copia activa para datos descargados; evidencia científica permanece local

Fecha: 2026-08-09. Autoridad: mandato humano explícito y
`MISSION_AUTONOMOUS_ALPHA_SHARED_DOWNLOADED_DATA_MIGRATION`. Estado: `ACTIVE`.

Los datos de mercado públicos raw o normalizados y reutilizables de autonomous-alpha se resuelven
exclusivamente mediante `TRADING_DATA_ROOT/Downloaded`; no existe fallback repo-local. La estructura
es source-first —venue, mercado, tipo, resolución y representación— y toda adquisición futura debe
consultar la cobertura canónica y traer sólo lo ausente cuando sea viable.

La separación es semántica, no por tamaño: paneles, features, labels, splits, modelos, resultados,
freezes, manifests y ledgers siguen siendo proyecto-locales. Los snapshots históricos cuyo path
participa en reproducibilidad se conservan como excepción declarada y read-only. La migración
comparó hashes fuertes contra el `TradingData` existente, copió y verificó 22,979 archivos
(2,399,203,445 bytes), y sólo entonces retiró 22,882 copias bajo `data/`. Cero candidato, gate,
coste, seed, floor, resultado o ventana cambió; B33/CONFIRMATION no se abrió. Evidencia:
`artifacts/data_migration/autonomous_alpha_shared_downloaded_data_migration.json`.

## D-076 — Edición pública del archivo: ruta offline, contratos de mantenimiento e historia intacta

Fecha: 2026-12-22. Autoridad: encargo explícito del mantenedor. Estado: `ACTIVE`.

El repositorio original se prepara para abrirse con toda su historia, sin reescribirla. La parte
soportada es sólo la ruta offline de `docs/PUBLIC_QUICKSTART.md`, con biblioteca estándar y datos
sintéticos. Los contratos de agentes pasan a autorizar mantenimiento, no investigación ni operación;
las versiones anteriores quedan en Git y en el tag `archive-final-20260820`.

Ningún resultado, veredicto, freeze, split, fixture ni parámetro económico cambia. Los defectos
conocidos en código identificado por hash se documentan en `docs/REPOSITORY_MAP.md` y no se corrigen.
`tools/wiki_lint.py` deja de exigir que `PROJECT_STATE.md` nombre la rama actual cuando el proyecto
está archivado, porque esa regla rechazaba cualquier rama de contribución.
