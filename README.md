# crypto-futures-autonomous-alpha

Repositorio y bóveda Obsidian canónica para investigación verificable y eventual operación de un bot cuantitativo de futuros cripto. La configuración `.obsidian/` es local y está fuera de Git; datasets, credenciales y ledgers permanecen fuera del repositorio.

Estado actual bajo MISSION-03 + MISSION-04 + MISSION-05:

- B24 y B10 VALIDATION fueron consumidas una vez; ambas lineages cerraron `NO_PASS` sin retuning.
- Lineage-005 identificó carry lineal positivo, pero falló margen aislado y el
  screen conservador por sleeve de cross-collateral; quedó cerrada.
- Lineage-006 identificó inverse carry operable en Binance, pero quedó `NO_PASS`
  al fallar el floor predeclarado de años positivos.
- Lineage-007 añadió histéresis causal y pasó DEVELOPMENT/falsificación, pero su
  SELECTION 2025 exacta quedó `NO_PASS`: +1.17% neto y Sharpe 2.47 no compensaron
  fallos de actividad, trimestres positivos y concentración XRP. El freeze queda
  histórico, el split consumido y la lineage cerrada sin retuning.
- Lineage-008 (trend semanal diversificado) y Lineage-009 (shock de OI 5m)
  quedaron `NO_PASS` sin búsqueda post-hoc: la primera falló estabilidad/DD y la
  segunda perdió en reversión y continuación.
- El preflight autorizado Binance Demo confirmó autenticación/parsers USD-M,
  pero no una superficie Portfolio Margin: `/papi` fue un catchall y collateral
  `/sapi` no existió. La vía de rescate PM de Lineage-005 quedó cerrada; su retorno
  adverse fully funded de ~0.94% anual no justifica pedir acceso productivo.
- TEST y CONFIRMATION permanecen sellados. Existe autorización estrecha para las
  credenciales Demo externas, nunca para producción, órdenes, capital, shadow o
  procesos persistentes.
- Bóveda canónica: esta raíz, vault id `d9259a688e9cf941`; `Trading` conserva sólo memoria del laboratorio legado.
- LLM Wiki: `index.md` → hubs/páginas focales → fuentes/artefactos. `log.md` es
  append-only y `python tools/wiki_lint.py` valida el grafo.

Punto de entrada de Codex: `AGENTS.md` → `PROJECT_STATE.md` → `index.md` → contexto focal.
