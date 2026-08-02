---
id: wiki-datasets
type: hub
status: active
updated: 2026-08-01
sources:
  - PROJECT_STATE.md
  - artifacts/results/m03_lineage_006_binance_static_data_quality.json
---

# Datasets

- [[Binance Public Data]] — archivos estáticos y funding público DEVELOPMENT.
- Bybit inverse funding/klines — evidencia DEVELOPMENT de [[Lineage 006 - Inverse Carry]].
- B24/B10 — holdouts consumidos; véase [[Splits and Gates]].
- 2025 asociado al freeze de [[Lineage 007 - Funding Hysteresis]] — adquirido y
  consumido una vez como SELECTION `NO_PASS`; nunca es DEVELOPMENT ni holdout
  limpio de una sucesora. Véase [[Selection 2025]].
- B24 TRAIN 15m 2020–2024 — fuente DEVELOPMENT del cache de ejecución 4h
  `22f87338…`; 40 panels checksum-verified, sin resolver sealed arrays.
- Binance 2026H1 para [[Lineage 021 - Volatility Managed Momentum]] —
  `SEALED_UNACQUIRED_AWAITING_HUMAN_AUTHORIZATION`; scope y allowlist congelados
  bajo `cb5fe635…`. No existe manifest, cache ni resultado todavía.

Datasets, NPZ, JSON extensos y ledgers permanecen fuera de la wiki. Esta página
solo enruta procedencia, integridad y estado de consumo.
