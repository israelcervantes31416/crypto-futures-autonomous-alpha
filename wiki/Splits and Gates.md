---
id: governance-splits-gates
type: governance
status: active
updated: 2026-08-01
sources:
  - PROJECT_STATE.md
  - artifacts/freezes
---

# Splits and Gates

## Consumidos

- B24 VALIDATION: consumida, `NO_PASS`, prohibida para retuning.
- B10 VALIDATION: consumida, `NO_PASS`, prohibida para retuning.

## Sellados

- B24/B10 TEST y CONFIRMATION permanecen `SEALED_UNOPENED`.
- [[Selection 2025]] permanece `SEALED_UNACQUIRED_AWAITING_AUTHORIZATION` bajo el
  freeze vigente `5d591fa4…`; no fue ejecutada ni cerrada.
- Credenciales, cuenta/órdenes, Demo, mainnet operativo, capital, shadow y procesos
  persistentes requieren autorización humana explícita.

## Corrección de procedencia

MISSION-05 registró inicialmente un cierre administrativo a partir de un prompt
incorrecto generado por ChatGPT. El usuario negó explícitamente haber ejecutado o
cerrado la evaluación y la auditoría no encontró adquisición, apertura ni consumo.
D-013 está `SUPERSEDED`; D-015 restablece el gate humano. Un prompt o resumen no
puede sustituir autorización y evidencia ejecutada.

Relacionados: [[Decisions]], [[Datasets]], [[PROJECT_STATE]].
