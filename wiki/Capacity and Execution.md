---
id: risk-capacity-execution
type: risk
status: open
updated: 2026-08-01
sources:
  - artifacts/results/m03_lineage_006_capacity.json
  - artifacts/results/m03_lineage_006_binance_operability.json
---

# Capacity and Execution

## Evidencia

- Bybit incondicional falló por colas: los peores días exigían 25–93% del volumen.
- Binance pasó a `$100k`: p95 conservador implicó capacidad aproximada de `$564k`
  y la peor entrada XRP fue 0.49% del volumen diario.
- La histéresis de [[Lineage 007 - Funding Hysteresis]] no redistribuye capital
  entre sleeves, limitando selección y presión accidental.
- [[Lineage 009 - OI Liquidation Reversal]] mostró que $5k por campaña era
  excesivo en barras 5m de alts: 65 breaches, p95 1.38% y peor 6.02%. Reducir
  notional después de ese resultado no rescata su expectativa negativa.
- Lineage-018 aisló el límite Bybit (~$139k). Lineage-019 mostró que una sola
  barra Binance tampoco bastaba ($100k). El account netting y 16 slices de
  [[Lineage 021 - Volatility Managed Momentum]] ejecutaron directamente el
  replay a $1m: 6.35%/5.97% anual baseline/adverse, cero breaches, 100 partial
  slices y nueve rebalances incompletos en baseline $1m. Esto demuestra capacidad
  de barras, no profundidad/order book real.

## Riesgo residual

Volumen diario no reproduce order book, cola, partial fills, outages ni slippage
de una salida urgente. El motor ya incluye salida fail-closed con penalización
10% para gaps, pero antes de operación aún se necesitan límites por símbolo,
reserva de salida y observación prospectiva. Relacionados:
[[Liquidation Risk]] y [[Funding Carry]].
