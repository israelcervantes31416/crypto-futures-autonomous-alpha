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

## Corrección de procedencia

MISSION-05 registró inicialmente un cierre administrativo a partir de un prompt
incorrecto generado por ChatGPT. El usuario negó explícitamente haber ejecutado o
cerrado la evaluación y la auditoría no encontró adquisición, apertura ni consumo.
D-013 está `SUPERSEDED`; D-015 restablece el gate humano. Un prompt o resumen no
puede sustituir autorización y evidencia ejecutada. La autorización posterior y
el resultado auditable sí cambiaron el estado; D-017 registra el consumo real.

Relacionados: [[Decisions]], [[Datasets]], [[PROJECT_STATE]].
