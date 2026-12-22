---
id: governance-splits-gates
type: governance
status: active
updated: 2026-08-03
sources:
  - PROJECT_STATE.md
  - artifacts/freezes
  - artifacts/results/m03_lineage_021_selection_2026h1_gate_power.json
  - artifacts/results/m03_engine_reality_check.json
---

# Splits and Gates

> **Historical page.** The research closed on 20 August 2026. No candidate, runtime or order is
> active, and the operational commands and permissions below are not current instructions. See
> [[FINAL_OVERVIEW]] for the terminal status.

El **estado** de cada split lo declara [[PROJECT_STATE]] §9. Esta página explica *por qué* los
gates están donde están y qué mide cada uno.

## Consumidos

- B24 VALIDATION: consumida, `NO_PASS`, prohibida para retuning.
- B10 VALIDATION: consumida, `NO_PASS`, prohibida para retuning.
- [[Selection 2025]] de Lineage-007: autorizada y consumida exactamente una vez
  bajo `5d591fa4…`; `NO_PASS`, lineage cerrada y prohibida para retuning.

## Sellados

- B24/B10 TEST y CONFIRMATION permanecen `SEALED_UNOPENED`.
- La SELECTION pública 2026H1 de [[Lineage 021 - Volatility Managed Momentum]]
  permanece `SEALED_UNACQUIRED_AWAITING_HUMAN_AUTHORIZATION` bajo freeze
  `cb5fe635…`. **No adquirir 2026-01..06**, no abrir arrays B24/B10 existentes y no
  usar 2025 como warmup. El freeze nombra los parámetros de L021 y **no se redirige**
  a ningún candidato posterior: apuntar un holdout sellado a otro candidato sería
  cambiar el candidato dentro de un freeze.
- Mainnet, capital real, endpoints de órdenes y toda acción irreversible requieren
  autorización humana explícita. **Ampliado por MISSION-06 §7:** Demo/Testnet
  reversible y los procesos persistentes read-only, de replay prospectivo o shadow ya
  **no** requieren volver a preguntar; véase D-022 en [[Decisions]].

## La frontera del sello es exclusiva, y eso importa

El sello 2026H1 termina en `2026-07-01` **exclusivo**. Por tanto **2026-07-03 en adelante es
adquisición legítima** y es el único terreno donde crece evidencia genuinamente nueva. El
runtime lo aplica en código: `marketdata.guard` levanta `SealViolation` para cualquier fecha
anterior al piso, así que no es una convención recordada. **2026-01..06 no fue tocado y no
debe tocarse.**

## Vía cross-asset: aplazada por decisión humana, no refutada

Los 151 instrumentos `TRADIFI_PERPETUAL` del mismo venue pasaron los dos screens baratos
—liquidez y diversificación contra el factor cripto— medidos **sólo con julio 2026 post-sello**.
Su historia usable fuera del sello es un mes, porque se onboardearon entre 2025-12-11 y
2026-06-22. El usuario declinó el 2026-08-02 tallar una excepción para adquirir 2026H1 sólo
para esos instrumentos, y la petición **no se re-pregunta**. Queda aplazada hasta ~2027. Véase
D-026 en [[Decisions]].

## Poder del gate 2026H1

Un gate debe medirse antes de gastarse. Barriendo las 1,553 ventanas contiguas de
154 días del DEVELOPMENT reproducido y un nulo sin alpha, el freeze `cb5fe635…`
tiene **poder 13.7% y tamaño 1.2%**: si 2026H1 se comporta exactamente como
DEVELOPMENT, el gate devuelve `NO_PASS` el 86% de las veces. Alargar el holdout
no lo corrige (365d → 9.9%; 730d → 30.8%). Dejar caer cualquier floor mueve el
poder a lo sumo a 14.6%, salvo `maximum_positive_symbol_share` (23.6% con tamaño
6.1%): los fallos se solapan, no hay un floor roto. Una re-especificación
consciente del tamaño muestral fue construida y **rechazada** porque degrada
poder/tamaño de 11.8x a 3.6x. No se relajan floors ni se altera el freeze.

Y el poder **no mejora** con un candidato mejor: una estrategia 34% superior deja el poder en
13.6%, porque los floors vinculantes son tests de **signo en ventana corta**. Eso es evidencia
sobre el instrumento, no sobre el candidato.

La causa concurrente está en el candidato: mediana de ventana 154d 3.47% anualizado para L021,
30.1% de ventanas de cinco meses negativas y 2023 aportando 53.1% del PnL. Véase
[[Lineage 021 - Volatility Managed Momentum]].

## Contabilidad de pruebas múltiples: la lectura correcta y la que quedó `SUPERSEDED`

**Vigente.** El reality check de White con bootstrap estacionario, corrido sobre las series del
**motor promovible** para las 20 configuraciones realmente replayadas, da p de configuración
única **0.0025**, **p del reality check 0.0295**, e **intentos independientes efectivos 12 de
20**. Cargando además el mapa de scouting la cota conservadora es **0.083**. La correlación
entre pruebas absorbe la mayor parte de una búsqueda; contarlas como independientes las
sobrepenaliza.

**`SUPERSEDED`, conservado como historial del error.** Esta página sostuvo que L021 era el
superviviente de 23 lineages y que su Sharpe debía ajustarse best-of-K con K=23 → **p 0.137**,
de donde se derivaba que «cada lineage adicional sube K, así que la búsqueda se autoderrota y
su valor esperado es negativo». Esa tesis quedó **RETIRADA**: trataba pruebas correlacionadas
como intentos independientes idénticos, y el hecho la refutó — una sola pasada de búsqueda
produjo un candidato materialmente mejor. Se conserva porque el error importa: la corrección
no relajó ningún estándar, cambió el objeto al que se pegaba el estadístico. Véase el
[[artifacts/results/m03_search_termination_analysis|análisis de terminación]] como documento
histórico.

## Qué puede y qué no puede cerrar el tiempo hacia adelante

Alcanzar significancia convencional sobre este Sharpe exige del orden de **6 años de datos
limpios**; el holdout público sin consumir son **0.42 años** y los datos forward llegan a un
año por año. **Shadow no probará la estrategia estadísticamente en ningún plazo útil.** Lo que
sí resuelve rápido es lo que ningún backtest de barras toca: ruta de datos y agendado (días);
fills reales contra el modelo de 16 slices y slippage efectivo (semanas); participación
realizada dentro del cap; liquidación de funding, fills parciales y reconciliación al céntimo
(semanas); outages, límites de API y delistings (meses); y si el PnL vivo pertenece a la misma
distribución que el backtest (meses). Por tanto la decisión honesta no es «operar cuando esté
probado», sino operar a un tamaño donde equivocarse sea sobrevivible y tratar los primeros
meses como **validación operativa**.

## Corrección de procedencia

MISSION-05 registró inicialmente un cierre administrativo a partir de un prompt
incorrecto generado por ChatGPT. El usuario negó explícitamente haber ejecutado o
cerrado la evaluación y la auditoría no encontró adquisición, apertura ni consumo.
D-013 está `SUPERSEDED`; D-015 restablece el gate humano. Un prompt o resumen no
puede sustituir autorización y evidencia ejecutada. La autorización posterior y
el resultado auditable sí cambiaron el estado; D-017 registra el consumo real.

Relacionados: [[Decisions]], [[Datasets]], [[PROJECT_STATE]].
