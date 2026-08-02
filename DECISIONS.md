---
id: project-decisions
type: decisions
status: active
updated: 2026-08-01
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
