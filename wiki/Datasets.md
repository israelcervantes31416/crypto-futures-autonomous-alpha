---
id: wiki-datasets
type: hub
status: active
updated: 2026-08-09
sources:
  - DATA_CATALOG.json
  - artifacts/data_migration/autonomous_alpha_shared_downloaded_data_migration.json
  - artifacts/results/m03_full_universe_manifest.json
  - artifacts/results/m03_microstructure_acquisition_manifest.json
---

# Datasets

> **Historical page.** The research closed on 20 August 2026. No candidate, runtime or order is
> active, and the operational commands and permissions below are not current instructions. See
> [[FINAL_OVERVIEW]] for the terminal status.

**El catálogo maestro es `DATA_CATALOG.json`.** Ahí viven punteros, ventanas, splits,
checksums, estado y limitaciones de los datasets activos. Esta página sólo enruta y comenta
lo que un checksum no puede decir. Los valores raw, credenciales, fills, logs grandes y
ledgers permanecen fuera de la wiki y —salvo los dos artefactos forward— fuera de Git.

## Almacén compartido de descargas

`TRADING_DATA_ROOT` resuelve la raíz global y `alpha_engine/shared_data.py` es el único resolver
activo. Los datos descargados/reutilizables viven bajo
`${TRADING_DATA_ROOT}/Downloaded/{venue}/{market}/{data_type}/{resolution}/{representation}`.
Antes de adquirir, se inspecciona esa cobertura; los downloaders añaden sólo objetos ausentes y
nunca hacen fallback silencioso a `data/`.

Son globales los archivos públicos raw y sus formas normalizadas reutilizables. Permanecen locales
los paneles, features, labels, splits, modelos, caches específicamente científicos, resultados,
manifests, freezes y ledgers. Un snapshot histórico congelado puede conservar su ruta física cuando
moverlo rompería reproducibilidad; la excepción se declara, no se confunde con la copia activa.

La migración verificó 22,979 archivos y 2,399,203,445 bytes con SHA-256, sin coincidencias exactas
contra el `TradingData` preexistente. Retiró sólo 22,882 copias repo-locales tras volver a verificar
ambos lados; 97 archivos de once adquisiciones históricas se conservaron en su ruta anterior y se
copiaron al namespace activo. Inventario y fingerprints compactos:
`artifacts/data_migration/autonomous_alpha_shared_downloaded_data_migration.json`; manifest por
archivo, fuera de Git: `${TRADING_DATA_ROOT}/Downloaded/_manifests/`.

## Substratos de investigación

- **Panel congelado de 40 símbolos** (`b24_frozen_daily_and_execution_panel_40`) — la señal
  diaria y la caché de ejecución 4h de las lineages 018–038. Su **regla de universo** es el
  top 20 por liquidez refrescado mensualmente, y vale 2.41 pp/año: nadie la había preciado.
  Su **composición no se reproduce por regla causal** y eso es un riesgo abierto; véase
  [[Universe Composition]].
- **Panel intradía 15m** (`intraday_15m_panel_40`) — 6.27M barras-símbolo. Aporta order flow
  firmado y separación de saltos, que el panel diario no contiene. Detalle en
  [[Intraday Panel and Expectancy]].
- **Panel intradía extendido a 80** (`intraday_15m_panel_80_extended`) — construido para la
  prueba de escalado de universo y **refutado**: volumen no es calidad.
- **Universo completo de 396 símbolos** (`usdm_daily_full_universe_396`) — 9,706 objetos, 0
  mismatches. La breadth desde símbolos nuevos quedó **refutada** con él.
- **Microestructura 2023-06** (`microstructure_bookdepth_bookticker_2023_06`) — la única
  validación del modelo de costes contra libros reales. Conclusión: el modelo es
  conservador en conjunto y **subcobra exactamente en dos nombres** que además contribuyen
  mucho PnL.
- **Sensores BTC** (`btc_sensors_oi_positioning_basis_funding`) — open interest,
  posicionamiento de top-traders, basis y funding realizado. Las **liquidaciones no están
  archivadas públicamente** y se sustituyen por proxies declarados.
- **Funding público 2021–2024** (`binance_public_funding_2021_2024`) — 18 GET read-only,
  8,001 eventos cruzados contra el archive estático sin un solo mismatch y sin imputación.
  Véase [[Binance Public Data]].

## Holdouts

- **B24 y B10 VALIDATION**: consumidos, `NO_PASS`, prohibidos para retuning.
- **B24/B10 TEST y CONFIRMATION**: `SEALED_UNOPENED`.
- **2025 de [[Lineage 007 - Funding Hysteresis]]**: adquirido y consumido exactamente una vez
  como SELECTION `NO_PASS`. Nunca es DEVELOPMENT ni holdout limpio de una sucesora. Véase
  [[Selection 2025]].
- **2026-01-01 .. 2026-07-01**: `SEALED_UNACQUIRED` bajo `cb5fe635…`. No existe manifest,
  caché ni resultado, y no debe existir. Véase [[Splits and Gates]].

## Datos post-sello y prospectivos

El sello termina en `2026-07-01` **exclusivo**, así que julio de 2026 en adelante es
adquisición legítima y es el único terreno donde crece evidencia nueva:

- `usdm_daily_forward_2026H2` — 801 símbolos, 31 días, base del panel point-in-time forward.
- `forward_runtime_market_store` — lo que el runtime cachea en cada tick, con el guard del
  sello aplicado en código.
- `forward_prediction_log` y `forward_runtime_ledger` — encadenados por hash. El segundo es
  la evidencia prospectiva viva; véase [[Prospective Runtime]].
- `tradfi_perpetual_screen_2026_07` — 151 instrumentos del mismo venue, **aplazados** por
  decisión humana y por falta de historia fuera del sello.
