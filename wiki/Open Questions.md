---
id: wiki-open-questions
type: questions
status: active
updated: 2026-08-03
sources:
  - PROJECT_STATE.md
  - artifacts/results/m03_lineage_038_universe_by_rule.json
---

# Open Questions

> **Historical page.** The research closed on 20 August 2026. No candidate, runtime or order is
> active, and the operational commands and permissions below are not current instructions. See
> [[FINAL_OVERVIEW]] for the terminal status.

Preguntas vivas, ordenadas por valor económico esperado de la respuesta. Cerrar o reformular
cuando la evidencia cambie y registrarlo en [[log]].

1. **¿La ventaja de composición del panel congelado persiste hacia adelante?** Ninguna regla
   causal la reproduce, y su explicación más probable —capitalización— exige un dato que el
   proyecto no tiene. El instrumento que responde ya corre: [[Prospective Runtime]] opera el
   panel congelado, así que si la ventaja es real persiste y si fue artefacto de composición o
   selección, el rendimiento forward decepcionará. Sólo hace falta tiempo. Véase
   [[Universe Composition]].
2. **¿El PnL shadow pertenece a la distribución del backtest?** Es la primera pregunta que
   ningún backtest de barras puede tocar. Se responde a 60–90 días de ticks liquidados
   midiendo divergencia acumulada modelo-contra-shadow.
3. **¿Qué edge sobrevive a tiers históricos exactos, ADL, outages y salidas de emergencia?**
   Véanse [[Liquidation Risk]] y [[Capacity and Execution]].
4. **¿Existe una señal de precio materialmente mejor, no una recombinación de las
   existentes?** El screening amplio sobre este panel está cerrado con evidencia (90
   configuraciones, p=0.32, y validación walk-forward que retiró al ganador). Cualquier
   trabajo futuro de señal exige datos genuinamente nuevos o una hipótesis única
   predeclarada y validada walk-forward desde el inicio.
5. **¿Se puede reducir el warmup de 281 días del estado de dispersión sin destruirlo?**
   Refutado por cuatro vías independientes: cortes absolutos, ventanas más cortas,
   referencias híbridas y gates binarios absolutos. La pregunta queda abierta sólo para un
   mecanismo distinto, no para otra parametrización del mismo.
6. **¿Merece reabrirse una lineage cerrada por un único floor estructural en una cartera
   multi-venue?** Sobre todo [[Lineage 008 - Diversified Trend]] y Lineage-018, que falló
   **sólo** capacidad en Bybit, hoy reparable con la ejecución neteada posterior. No iniciada.
7. **¿A qué tamaño se opera?** El candidato está especificado a $100k; el routing completo de
   16 slices exige ~$80,000. Es una pregunta de negocio y de gate humano, no de backtest.

## Cerradas recientemente

- *¿Cuándo aporta valor una reproducción independiente entre agentes?* — Cerrada:
  `independent_cross_agent_reproduction = CORROBORATED_DEVELOPMENT_SCOPE` para
  [[Lineage 021 - Volatility Managed Momentum]] DEVELOPMENT. El alcance **no** cubre 2026H1,
  TEST, CONFIRMATION ni ejecución real, y ningún candidato posterior tiene reproducción
  cruzada.
- *¿Sobrevive L021 una SELECTION 2026H1?* — Sigue sin responderse y **ya no es la pregunta
  correcta**: el gate tiene poder medido 13.6–13.7%, así que devolvería `NO_PASS` el ~86% de
  las veces aunque nada esté mal. Véase [[Splits and Gates]].
- *¿Qué carry mínimo justifica pedir elegibilidad de producción?* — Cerrada sin pedir acceso:
  el carry cae a ~0.94% adverse fully funded. Véase [[Funding Carry]].
