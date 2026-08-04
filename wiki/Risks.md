---
id: wiki-risks
type: hub
status: active
updated: 2026-08-03
sources:
  - PROJECT_STATE.md
  - docs/research/M03_LINEAGE_006_BINANCE_OPERABILITY_SPEC.md
  - docs/research/M03_LINEAGE_007_RELIABILITY_STRESS_SPEC.md
---

# Risks

- [[Liquidation Risk]] — equity coin, maintenance, tiers y funding debitado.
- [[Capacity and Execution]] — participación, salidas extremas y sweep.
- Riesgo de venue/custodia — interrupción, insolvencia, ADL y transferencias.
- Riesgo científico — leakage, retuning, holdouts consumidos y floors post-hoc;
  véase [[Splits and Gates]].
- Riesgo de concentración — tres sleeves cripto correlacionados y dependencia de
  regímenes de funding. [[Lineage 007 - Funding Hysteresis]] sobrevivió stresses
  DEVELOPMENT, pero en SELECTION XRP explicó 71.07% del PnL y ETH no alcanzó el
  floor de actividad. Una curva positiva no reparó esa fragilidad.
- Riesgo de cuenta — Portfolio Margin, collateral tiers, fees y netting efectivos
  siguen siendo account-specific. Demo validó USD-M, pero `/papi` fue un catchall
  no semántico y collateral `/sapi` no estuvo disponible. Esos datos faltantes no
  justifican acceso productivo para el carry actual, que queda cerrado por baja
  rentabilidad fully funded; sólo serían gate para un diseño futuro más fuerte.
- Riesgo de régimen/selección — el overlay de volatilidad se eligió tras cinco
  diagnósticos TRAIN y **todos** los candidatos del proyecto son TRAIN-informed.
  Ningún holdout disponible puede decidirlo: el gate 2026H1 tiene poder medido
  13.6–13.7%. Lo que sí es evidencia leve a favor es que el mapa de horizontes
  generaliza (correlación in/out +0.454, 19/20 configuraciones con OOS positivo) y
  que el overlay sobrevivió al **borrado** y a la **sustitución por una alternativa
  ajustada**. Véase [[Splits and Gates]].
- Riesgo operativo residual — baseline tuvo 43 partial slices, cuatro rebalances
  incompletos y 12 emergency exits; los números incluyen su coste, pero bars 15m
  no prueban cola, ADL, outages ni reconciliación real.

## El floor de drawdown mide una realización, no un riesgo

`maximum_drawdown_fraction` prueba el máximo de **una** trayectoria de cinco años,
y el máximo de una trayectoria subestima su distribución. Con bootstrap
estacionario de bloques de 20 días, al gross congelado de 0.50
[[Lineage 024 - Horizon Ridge]] tiene **30.6%** de probabilidad de romper el 10%
y [[Lineage 021 - Volatility Managed Momentum]] **20.6%**, pese a drawdowns
realizados de 7.08% y 8.37%. Todo candidato promovido cruzó el floor con una
trayectoria afortunada.

Bajo una regla distribucional —mayor gross cuyo p95 de DD ≤ 10%— los puntos
honestos son gross 0.30 para L024 (6.13% anual) y 0.35 para L021 (5.12%), así que
los retornos titulares están sobreestimados 30–37%. La ventaja de L024 sobrevive
a riesgo igualado. Junto con `one_million_zero_capacity_breaches`, que es
tautológico bajo el modelo de ejecución causal, **dos de los veinte floors no
prueban lo que declaran**. Véase
[[artifacts/results/m03_drawdown_budget_is_satisfied_by_luck|el floor se satisface por suerte]].

Los riesgos operativos no demostrados impiden convertir un backtest en operación,
aunque el mecanismo sea positivo.

## `RIESGO DURABLE` — la ventaja del universo congelado sigue sin regla causal que la explique

Registrado como riesgo durable y **sesgo abierto** por mandato explícito del usuario
(2026-08-03). No es una sospecha resuelta y no debe presentarse como tal. Véase D-032 en
[[Decisions]] y el detalle en [[Universe Composition]].

**Lo medido.** El panel congelado de 40 símbolos **no se reproduce con ninguna regla causal**
de edad de listado más liquidez: la mejor llega al **78% del Sharpe del control** (0.998
contra 1.279), ninguna lo bate en más de 2 de 4 orígenes, y **24–38% de las tenencias** de
cualquier universo por regla caen **fuera** del panel congelado, así que no son versiones
ruidosas de él. Un universo rankeado por volumen mide mucho peor: volumen no es calidad.

**Lo que reduce la sospecha, y hasta dónde.** El panel no sólo *contiene* activos que
fracasaron: los **operaba hasta el fracaso**. `LUNAUSDT` fue miembro point-in-time **273 días,
el último 2022-05-31**, atravesando el colapso de Terra; `SRMUSDT` 31 días hasta 2021-10-31; y
`XEMUSDT`, aunque figura en la lista de 40, **nunca** entró en el top-20 por liquidez. Eso
**reduce** la hipótesis de cherry-picking directo por rendimiento realizado —un universo
elegido por rendimiento no sostiene un token que fue a cero mientras se operaba—, pero
**no la elimina y no elimina otras tres cosas distintas**:

1. **Sesgo de composición.** La lista privilegia majors. Ser major no es una regla causal
   escribible con los datos de este proyecto, y su ventaja medida es exactamente la que
   ninguna regla reproduce.
2. **Sesgo de selección.** La lista de 40 fue fijada por una persona con conocimiento del
   período, incluso sin optimizar contra retornos. Eso condiciona la muestra aunque nadie
   haya mirado un PnL.
3. **Survivorship parcial.** Que dos nombres fallidos sobrevivieran en la lista demuestra que
   el filtro no fue total; no demuestra que no hubiera filtro.

**Consecuencia operativa.** La explicación más probable es que el panel codifica
**capitalización**, dato que el proyecto no tiene. La edad de listado captura una parte y
ayuda de forma medible (Sharpe 0.706 → 0.998 exigiendo 200 días de historia previa), pero no
la capitalización. Un universo irreproducible es uno cuyo comportamiento forward no puede
garantizarse, así que **todo número reportado sobre el panel congelado lleva este caveat
adjunto**. Y sería igualmente deshonesto en la dirección opuesta cambiar a un universo por
regla porque suena más principiado cuando mide peor.

**El instrumento que lo resuelve ya corre.** [[Prospective Runtime]] opera el panel congelado.
Si la ventaja es real, persiste hacia adelante; si fue artefacto de composición o selección,
el rendimiento forward decepcionará. No requiere trabajo nuevo, sólo tiempo — y hasta entonces
el riesgo permanece **abierto**.

## `RIESGO DURABLE` — exposición a delistings: 38% de la economía a riesgo honesto

Medido, no supuesto. **Siete de los cuarenta nombres congelados ya no cotizan** post-sello
(EOSUSDT, FTMUSDT, LUNAUSDT, MKRUSDT, SRMUSDT, WAVESUSDT, XEMUSDT). Re-rankeando el candidato
operativo sólo sobre los 33 supervivientes: **retención cruda 77.3%, retención a riesgo honesto
62.1%** — 4.65% contra 7.49%, porque el libro restringido concentra más por nombre, así que el
retorno baja **y** el drawdown sube por encima del presupuesto.

**El mecanismo no es el obvio.** No es amplitud: las campañas caen sólo **1.9%** y los días con
nombres elegibles suficientes también 1.9%. Lo que cae es **PnL por campaña, −22.6%**. El libro
opera igual de a menudo y **elige peor**: los siete eran picks desproporcionadamente buenos y los
supervivientes no los reemplazan.

**El número más incómodo:** `FTMUSDT` aportaba **+$7,986, el 24.6% del PnL total del candidato**,
y es uno de los **dos** nombres donde el modelo de costes fue medido contra libros reales y
**subcobra**. El mayor ganador del backtest estaba a la vez optimistamente preciado y hoy no es
operable.

**Contrapeso operativo, también medido:** el margen de diseño **mejora** forward. TRAIN promediaba
18.17 nombres vivos/día porque la mayoría no había listado aún; forward los 33 supervivientes
están vivos **simultáneamente**, así que el top-20 se satura y 8 legs demandan 16 de 20 —
ratio **0.800** contra **0.881** en TRAIN. El acantilado de legs que L035 localizó en 10 está más
lejos hacia adelante, lo cual **respalda** el 8 actual y no autoriza subirlo.

**Sesgo declarado en ambas direcciones:** eliminar nombres que *después* deslistaron es selección
por supervivencia aplicada hacia atrás — sesgada al alza porque sólo retiene supervivientes, y a
la baja porque descarta diversificación que estaba genuinamente disponible y genuinamente pagó.
No es un backtest mejor y no se reclama como tal. Detalle en
[[artifacts/results/m08_forward_universe_survival_and_delisting_exposure|supervivencia y exposición a delistings]].
