---
id: wiki-external-quant-sources
type: focal
status: active
updated: 2026-08-05
sources:
  - artifacts/results/m10_external_source_audit.json
  - artifacts/results/m10_opportunity_matrix.json
  - artifacts/freezes/m10_lineage_046_leverage_floor_frequency_development_contract.json
  - artifacts/results/m10_lineage_046_leverage_floor.json
  - artifacts/results/m10_lineage_046b_conformal_calibration.json
---

# External Quant Sources — qué se estudió, qué se adoptó, qué se rechazó

MISSION-10 ordenó auditar cuatro repositorios externos. **Ninguno es autoridad.** La matriz
completa vive en `artifacts/results/m10_opportunity_matrix.json`; esta página es el router.

## 1. Procedencia y licencias

| Fuente | Commit auditado | Licencia | Uso permitido |
| --- | --- | --- | --- |
| stefan-jansen/machine-learning-for-trading | `a7519a59` | **MIT** | adaptación con atribución |
| cantaro86/Financial-Models-Numerical-Methods | `585ed194` | **AGPL-3.0** | **sólo conceptos**, reimplementación independiente; nada copiado ni enlazado |
| LechGrzelak/Computational-Finance-Course | `f2c192d6` | **BSD-3-Clause** | adaptación con atribución |
| wilsonfreitas/awesome-quant | `200880bb` | **sin licencia en la raíz** | sólo como índice de punteros |

Clonados en `--depth 1` **fuera** del repositorio canónico. Nada vendorizado, sin instalar
dependencias, **sin ejecutar código externo** —sólo lectura y grep—, sin secretos presentes.

**Higiene de cadena de suministro, digna de recordar:** `awesome-quant` incluye su propio
`CLAUDE.md` y `AGENTS.md` en la raíz. Un repositorio externo clonado que trae ficheros de
instrucciones dirigidos a agentes es una **superficie de inyección**. Ambos se leyeron como
**datos** y se verificaron: describen el pipeline README→sitio estático de ese propio repositorio
y **no** contienen instrucciones dirigidas a un agente visitante. Veredicto **BENIGNO**. Se
registra para que el siguiente agente sepa que existen y que fueron revisados.

## 2. La separación P contra Q, con instancias concretas

La misión exigió separar pricing de predicción y `P` de `Q`. Dos de las cuatro fuentes son cursos
de valoración, así que el riesgo era concreto.

**Instancia atrapada:** el generador de trayectorias de Merton en compfin lleva el drift
`(r − ξ·(E[e^J]−1) − ½σ²)`. El compensador `−ξ·(E[e^J]−1)` y la tasa `r` existen **para que los
precios descontados sean martingalas bajo Q**. Copiar ese drift a una simulación del mundo real
impondría en silencio una medida de valoración sobre un problema de predicción. **Se conserva la
estructura de saltos y se borra el drift.**

**Regla aplicada:** todo lo adoptado es **un null, una medida de riesgo o una disciplina de
validación**. Ninguno es una fuente de alpha. Si algún informe futuro presenta uno de estos como
estrategia, ese informe está mal.

## 3. Lo adoptado

- **Calibración split-conformal sobre residuos OUT-OF-SAMPLE PREVIOS**, con embargo del horizonte
  de la etiqueta (ml4t, MIT). El primer bloque no emite nada; cada bloque posterior calibra sólo
  con residuos de bloques anteriores. **Es un diagnóstico directo del fallo de F3 de este
  proyecto:** L043/L045 ajustaban el mapa sobre el último 30% de cada ventana de **entrenamiento**,
  un tramo adyacente al ajuste donde los scores están mejor ajustados y menos dispersos, lo que
  comprime el extremo alto. El síntoma medido era exactamente eso: bin superior predicho 0.1308,
  observado 0.3636, **infraconfianza 2.78×**. Expone además un segundo hueco: embargaba el
  entrenamiento contra el bloque de predicción, pero **nunca el tramo de calibración**.
- **Monte-Carlo first passage como NULL** (numerical, AGPL, reimplementado). La propia fuente
  admite que la densidad del tiempo de primer paso de un OU es **un problema abierto**, lo que
  descarta buscar forma cerrada y justifica simular. Complementa el control de barra aleatoria:
  las barras reales llevan colas gruesas, un null gaussiano no, así que juntos separan
  **geometría** de **colas** de **condicionamiento por evento**.
- **Estructura de saltos Poisson con marcas log-normales, sin el drift** (compfin, BSD-3), para
  pérdida más allá del stop y liquidación. **Nunca como predictor direccional.**
- **Benjamini-Hochberg FDR** junto al bootstrap agrupado por día (ml4t, MIT). BH-FDR es el
  instrumento correcto para muchas celdas **correlacionadas** en una pregunta de descubrimiento;
  no rescata a L042, cuya t de 2.31 falla bajo cualquier corrección.

## 4. Lo rechazado, y por qué

- **Toda la maquinaria de valoración**: PIDE, Fourier/FFT, sonrisa de volatilidad, calibración a
  superficies de opciones, Heston, Bates, forward-start, exóticos. No existe superficie de opciones
  líquida para los perpetuos que este proyecto opera, y una probabilidad bajo `Q` es el objeto
  equivocado para una pregunta de predicción. **La matemática de primer paso transfiere; los
  números no.**
- **Migración de stack** a polars/sklearn/LightGBM: es migración de framework, no alpha.
- **Casos de estudio de acciones** (características de firmas, panel de renta variable): descansan
  en fundamentales transversales sin análogo cripto.
- **Optimización media-varianza clásica**: un solo periodo, dirigida por covarianza, ya superada
  aquí por gross con presupuesto de drawdown y bootstrap.
- **awesome-quant como fuente: VALOR BAJO** para los cuellos reales de este proyecto, y eso es un
  resultado, no una falta de búsqueda. **Cero** aciertos para conformal, microprice, Hawkes, first
  passage o survivorship. `purgedcv` es el único ítem relevante y depende de scikit-learn, que este
  entorno no tiene, mientras que walk-forward purgado son ~50 líneas. `hftbacktest` es creíble pero
  exige L2 continuo, del que este proyecto tiene tres días.
- **Los «bots» cripto de consenso de indicadores** que la lista expone: sin mecanismo, sin
  causalidad, sin contabilidad de costes. **RECHAZADOS.** Aparecer en un índice «awesome» no valida.

## 5. Lo diferido, y el orden importa

**Kalman, AR(1) dinámico, seguimiento de volatilidad, optimal stopping y Longstaff-Schwartz** son
DIFERIDOS, no rechazados. La razón es de **orden**: los cuellos vinculantes son el conteo de
oportunidades y la calibración. Un mejor estimador de estado no crea eventos, y Longstaff-Schwartz
necesita una función de valor condicional fiable, que presupone la probabilidad calibrada que F3
todavía no tiene. **El stopping viene después de la calibración, no antes.**

## 6. Lo que la misión produjo económicamente

Ver [[Leverage Cannot Buy The Floor]] para el resultado material: la aritmética del floor, los 32
cells, los tres nulls, y por qué el apalancamiento **amplifica** un edge negativo en vez de
rescatarlo. Y D-047, D-048.
