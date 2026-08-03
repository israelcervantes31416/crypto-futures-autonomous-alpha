---
id: wiki-mechanisms
type: hub
status: active
updated: 2026-08-02
sources:
  - docs/research
  - artifacts/results
---

# Mechanisms

- [[Funding Carry]] — mecanismo identificado con controles de signo y basis.
- Trend direccional/idiosincrático — explorado en [[Lineage 002 - Idio Trend]];
  la evidencia limpia fue negativa. El trend temporal lento de
  [[Lineage 008 - Diversified Trend]] ganó agregado, pero falló estabilidad y
  riesgo; no diversifica de forma defendible.
- Liquidación/OI intradía — [[Lineage 009 - OI Liquidation Reversal]] rechazó
  tanto reversión como continuación bajo el mismo evento causal.
- Persistencia temporal de funding — falsificada por [[Lineage 004 - Funding Persistence]].
- Momentum cross-sectional broad — replicó en Bybit y Binance. Por sí solo falló
  capacidad/riesgo; account netting más 16 slices resolvió capacidad y el overlay
  causal de volatilidad de [[Lineage 021 - Volatility Managed Momentum]] redujo
  DD/PF a rango promovible en DEVELOPMENT. Su independencia real depende de la
  SELECTION limpia, porque el overlay fue elegido sobre TRAIN.

## Dónde vive el edge del momentum

Medición directa sobre TRAIN, sin ajustar ni promover nada. El IC de toda la
sección cruzada es indistinguible de cero en los cinco años y negativo en 2021,
pero el spread top-4 menos bottom-4 —la apuesta que realmente se opera— es
**positivo en los cinco años**: +206 bp por quincena en el sample completo y
+212 bp excluyendo 2023, contra +185 bp en 2023 mismo.

Tres consecuencias. El edge vive en las **colas**, no en la sección cruzada, lo
que explica mecánicamente por qué [[Lineage 022 - Maximum Breadth Momentum]]
perdió retorno: diluyó una apuesta de cola con un centro sin información. La
señal **no** está concentrada en 2023, así que la concentración del PnL se
introduce aguas abajo, en el sizing. Y el overlay captura estructura condicional
real: +305 bp en días risk-on contra +144 bp en risk-off.

Límite honesto: t = 1.54 sobre cinco años con ~121 observaciones efectivas no es
significancia. Muestra que el edge es **estable entre años**, no que sea grande
ni probado. Evidencia:
[[artifacts/results/m03_momentum_signal_ic_diagnostic_checkpoint|diagnóstico IC del momentum]].

Un mecanismo no equivale a una estrategia promovible: debe sobrevivir [[Risks]],
costes, capacidad y un split limpio descrito en [[Splits and Gates]].
