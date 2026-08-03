---
id: governance-splits-gates
type: governance
status: active
updated: 2026-08-02
sources:
  - PROJECT_STATE.md
  - artifacts/freezes
  - artifacts/results/m03_lineage_021_selection_2026h1_gate_power.json
---

# Splits and Gates

## Consumidos

- B24 VALIDATION: consumida, `NO_PASS`, prohibida para retuning.
- B10 VALIDATION: consumida, `NO_PASS`, prohibida para retuning.
- [[Selection 2025]] de Lineage-007: autorizada y consumida exactamente una vez
  bajo `5d591fa4…`; `NO_PASS`, lineage cerrada y prohibida para retuning.

## Sellados

- B24/B10 TEST y CONFIRMATION permanecen `SEALED_UNOPENED`.
- La SELECTION pública 2026H1 de [[Lineage 021 - Volatility Managed Momentum]]
  permanece `SEALED_UNACQUIRED_AWAITING_HUMAN_AUTHORIZATION` bajo freeze
  `cb5fe635…`. No adquirir 2026, no abrir arrays B24/B10 existentes y no usar
  2025 como warmup.
- Credenciales, cuenta/órdenes, Demo, mainnet operativo, capital, shadow y procesos
  persistentes requieren autorización humana explícita.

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

La causa real es el candidato: mediana de ventana 154d 3.47% anualizado, 30.1%
negativas y 2023 aportando 53.1% del PnL. Véase
[[Lineage 021 - Volatility Managed Momentum]].

## Por qué ningún holdout disponible puede cerrar esto

L021 es el superviviente de 23 lineages predeclaradas, así que su Sharpe 1.153
sobre 4.67 años (t = 2.49, p ingenuo 0.0063) debe juzgarse como el mejor de K
intentos: **p ajustada 0.137 con K=23** y 0.272 con K=50. Cruzar el 5% exigiría
**6.1 años de datos limpios**; el holdout público sin consumir son **0.42 años**.

De ahí la propiedad que gobierna todos los gates futuros: **cada lineage adicional
sube K y por tanto la barra que su propio superviviente debe cruzar.** Gastar
2026H1 aporta 0.42 años contra un requisito de 6.1 y se desaconseja. La única
fuente restante de datos limpios es el tiempo hacia adelante, que requiere
autorización humana para procesos persistentes. Véase el
[[artifacts/results/m03_search_termination_analysis|análisis de terminación]].

## Corrección de procedencia

MISSION-05 registró inicialmente un cierre administrativo a partir de un prompt
incorrecto generado por ChatGPT. El usuario negó explícitamente haber ejecutado o
cerrado la evaluación y la auditoría no encontró adquisición, apertura ni consumo.
D-013 está `SUPERSEDED`; D-015 restablece el gate humano. Un prompt o resumen no
puede sustituir autorización y evidencia ejecutada. La autorización posterior y
el resultado auditable sí cambiaron el estado; D-017 registra el consumo real.

Relacionados: [[Decisions]], [[Datasets]], [[PROJECT_STATE]].
