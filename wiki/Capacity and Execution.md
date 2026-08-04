---
id: risk-capacity-execution
type: risk
status: open
updated: 2026-08-02
sources:
  - artifacts/results/m03_cost_and_liquidity_model_validated_against_real_books.md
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

## Validado contra libros reales, no contra un proxy de volumen

Archivos públicos `bookDepth` y `bookTicker` de 2023-06, 186 archivos y 185
verificados por checksum, midieron por primera vez lo que el modelo asumía.

**Liquidez conservadora.** Dentro del 1% del mid y en la ventana 00:30–04:15 UTC,
cada leg es a lo sumo **1.23%** de la profundidad del percentil-5 a $100k; a $1m
sólo TRBUSDT supera el 10% (12.31%), y repartido en 16 slices queda en ~0.8%. El
bound de 0.25% del percentil-10 de volumen resulta más estricto que la profundidad
real, no más laxo.

**Spread conservador salvo dos nombres.** BTCUSDT cotiza **0.019 bp** de
half-spread contra 1 bp cobrado —53× de sobrecargo— y SOLUSDT 0.242, mientras
FTMUSDT da 1.587 y **TRBUSDT 4.325**. El motor además cobra 5.5 bp de fee taker
frente a los 4 bp de tier 0 que registró el preflight Demo.

Ambas mediciones dicen que la economía está **subestimada**, no inflada. La
cautela es compositiva: FTMUSDT y TRBUSDT son justo donde el modelo subcobra y
ambos figuran entre los mayores contribuyentes de PnL. Véase
[[artifacts/results/m03_cost_and_liquidity_model_validated_against_real_books|costes y liquidez validados]].