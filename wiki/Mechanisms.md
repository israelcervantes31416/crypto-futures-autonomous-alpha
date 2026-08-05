---
id: wiki-mechanisms
type: hub
status: active
updated: 2026-08-03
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
  tanto reversión como continuación bajo el mismo evento causal. **Reabierto y esta
  vez con señal**, por otra vía: [[Cascade Exhaustion]] mide el sobrepaso a 15
  minutos condicionado a la **magnitud** de la dislocación y no al OI, con gradiente
  monótono en Z y en tamaño, y bate 200 sorteos de barra aleatoria con geometría
  igualada. Lineage-041 dio `NO_PASS` porque la paridad de riesgo invertía su alpha;
  Lineage-042 corrige el sizing y llega a +9.41% neutral al mercado, pero **no
  promociona**: 84 operaciones no pagan una búsqueda de 289 estrategias.
- Persistencia temporal de funding — falsificada por [[Lineage 004 - Funding Persistence]].
- Momentum cross-sectional broad — replicó en Bybit y Binance. Por sí solo falló
  capacidad/riesgo; account netting más 16 slices resolvió capacidad y el overlay
  causal de volatilidad de [[Lineage 021 - Volatility Managed Momentum]] redujo
  DD/PF a rango promovible en DEVELOPMENT. El overlay fue elegido sobre TRAIN.
  **Corrección posterior:** este punto decía que su independencia real dependía de
  «la SELECTION limpia». El poder de ese gate se midió después en 13.6–13.7%, así
  que no puede decidirlo; lo que sí lo sostiene es que el overlay sobrevivió al
  **borrado** (L029-S2: sin él ningún gross entra en el presupuesto de DD) y a la
  **sustitución por una alternativa ajustada** (L030-V4). Véase [[Splits and Gates]].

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

## El screening amplio no funciona sobre este panel

Se probaron 18 familias de señal × 5 lookbacks —rango high-low, volatilidad,
volumen, iliquidez, skew, MAX, intradía, overnight, funding, Parkinson y otras—
todas causales y con racional *ex ante*. `RANGE_POS` encabezó y en el motor
completo dio Sharpe 1.623, pero **no sobrevive**: reality check p = 0.3237 con
70.9 intentos independientes efectivos de 90, y la validación walk-forward es
demoledora — la elección **ciega** del screen pierde dinero fuera de muestra
(−5.90% anual) mientras el momentum crudo gana 12.74%, con correlación rango
in-sample/out-of-sample de **−0.016** y sólo 45 de 90 configuraciones positivas.

El Sharpe in-sample no informa del out-of-sample aquí. Cinco años y cuarenta
símbolos no bastan para separar dieciocho familias, y añadir familias empeora la
barra en vez de mejorar el hallazgo. Las familias con forma de tendencia
—`MOM`, `MOM_RISK_ADJ`, `RESID_MOM`, `RANGE_POS`— sí tienen media OOS positiva,
mientras `DISTANCE_HIGH`, un **nivel** y no una tendencia normalizada, es la única
claramente negativa y fue justo la elegida por el procedimiento ciego. Eso es
agrupación post-hoc y queda como pista, no como evidencia. Véase
[[artifacts/results/m03_signal_factory_screening_does_not_work|el screening industrial no funciona]].

Un mecanismo no equivale a una estrategia promovible: debe sobrevivir [[Risks]],
costes, capacidad y un split limpio descrito en [[Splits and Gates]].
