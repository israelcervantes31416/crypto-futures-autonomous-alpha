---
id: wiki-open-questions
type: questions
status: active
updated: 2026-08-01
sources:
  - PROJECT_STATE.md
---

# Open Questions

1. ¿Autorizar un preflight Binance `USER_DATA` estrictamente GET-only, con clave
   sin `TRADE`, para resolver Portfolio Margin, collateral y fee tier reales?
2. ¿Cuánto edge sobrevive tiers históricos exactos, ADL, interrupciones y salidas
   de emergencia? Véanse [[Liquidation Risk]] y [[Capacity and Execution]].
3. ¿El carry lineal conserva valor económico después de coste de oportunidad del
   colateral, custodia y riesgo venue? El buffer fully funded estimado baja adverse
   a ~0.94% anual.
4. Si el preflight account-specific rechaza netting usable, ¿qué periodo/venue
   prospectivo se reserva antes de investigar otra lineage?
5. ¿Cuándo aporta valor real una reproducción independiente por Claude Code?
   Hasta entonces `independent_cross_agent_reproduction = PENDING`.

Cerrar o reformular preguntas cuando la evidencia cambie y registrarlo en [[log]].
