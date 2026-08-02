---
id: dataset-binance-public
type: dataset
status: development-open
updated: 2026-08-01
sources:
  - docs/research/M03_LINEAGE_006_BINANCE_PUBLIC_FUNDING_SUPPLEMENT_SPEC.md
  - artifacts/results/m03_lineage_006_binance_static_data_quality.json
---

# Binance Public Data

## DEVELOPMENT 2021–2024

- Static spot/COIN-M klines: checksummed, con cuatro días inverse reparados desde
  archivos diarios oficiales.
- Los archivos mensuales de funding tenían cierres faltantes; no se imputaron.
- El endpoint público histórico aportó 4,383 eventos por símbolo.
- Los 8,001 eventos compartidos entre API y archivo coincidieron exactamente.

Manifests autoritativos: static reparado `e1c278…`, funding público `d59800…`.
Datos grandes y ledgers permanecen fuera de Git.

## Estado posterior

El scope congelado de [[Selection 2025]] permanece `SEALED_UNACQUIRED`: no hay
archivos COIN-M/spot/funding 2025 en el almacén del proyecto, los manifests
autoritativos terminan en `2025-01-01` exclusivo y ambos declaran
`sealed_holdout_acquired=false`. Una búsqueda filename-only encontró datos USDM
2025 en un almacén legado separado; no coinciden con símbolos, fuentes ni contrato
del freeze y no son evidencia de apertura.

Relacionados: [[Datasets]], [[Funding Carry]], [[Sources]].
