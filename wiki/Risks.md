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

## `RIESGO DURABLE` — nombres elegibles por día: el driver de primer orden que nadie había medido

**Siete de los cuarenta nombres congelados ya no cotizan** post-sello (EOSUSDT, FTMUSDT,
LUNAUSDT, MKRUSDT, SRMUSDT, WAVESUSDT, XEMUSDT). Investigarlo produjo un riesgo estructural
distinto y más importante del que se estaba buscando, y **dos retractaciones propias**.

**El hallazgo estructural.** La retención de retorno correlaciona **r = +0.919** con los nombres
elegibles/día, con un piso mecánico en **2 × legs_per_side**. Los sorteos de atrición que quedan
por encima del piso retienen **0.898**; los que caen por debajo, **0.323**. Pasado el piso el
libro simplemente deja de operar: con 14 nombres eliminados corre 30 campañas de 1,558. TRAIN
promediaba **18.17** elegibles contra una demanda de 16 —apenas dos nombres de margen— y ésa es la
razón real por la que la atrición parece catastrófica en muestra.

**Contrapeso, medido — `CORREGIDO`.** Escribí que forward el margen «mejora» (0.800 contra 0.881).
No mejora: **iguala** al régimen que importa. El pool imprimió 22.37 nombres/día en 2020 pero
**39.76 en 2021** y 37–40 después, y el universo efectivo fue **exactamente 20.00 todos los años
desde 2021** porque el cap muerde, así que el ratio de 8 legs ya era 0.800 post-2020. El 18.17
promedio lo arrastra 2020 solo. Lo que sí protege forward es el **pool**: 33 imprimiendo contra un
cap de 20 admite 13 delistings más antes de que el cap deje de morder. La continuidad también es
fuerte: el top-20 forward acumula 1,258 de 1,827 días de membresía TRAIN. Y **los dos nombres donde
el modelo de costes subcobra (FTMUSDT, TRBUSDT) quedan fuera del libro forward**.

**`RETRACTADO` (a):** dije que los siete eran «picks desproporcionadamente buenos». La curva de
atrición aleatoria lo refuta — la pérdida observada (77.3%) cae en el **percentil 38** y es *mejor*
que la media aleatoria (67.8%).
**`RETRACTADO` (b):** dije que la economía forward estaría «más cerca de 5–6% que de 7.49%». Salió
de una configuración con 16.32 elegibles/día, **más fina que TRAIN y que forward**; con r = +0.919
no es un estimador válido. **Lo que sobrevive:** `FTMUSDT` aportaba +$7,986, **24.6% del PnL
total**, y ya no es operable — pérdida concreta, sin cifra agregada detrás.

**Consecuencia operativa aplicada:** el runtime registra ahora la holgura al piso en cada intent y
en cada entrada `HEALTH`, con tests que lo fijan. Un libro pegado al piso está a un delisting del
régimen de retención 0.323. Detalle en [[Forward Universe Operability]] y, como evidencia
primaria, en
[[artifacts/results/m08_forward_universe_survival_and_delisting_exposure|supervivencia y exposición a delistings]]
y
[[artifacts/results/m08_universe_composition_explained_and_a_retraction|composición explicada y retractación]].
