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

El scope separado de [[Selection 2025]] fue adquirido y consumido una vez bajo su
freeze. Sus 3,213 eventos funding compartidos coincidieron exactamente entre
archive oficial y API pública; manifest `78ce7b42…`. Está fuera de Git y no se
mezcla con DEVELOPMENT 2021–2024. El resultado `NO_PASS` impide usarlo para
retuning o presentarlo como holdout limpio de una sucesora.

Relacionados: [[Datasets]], [[Funding Carry]], [[Sources]].
