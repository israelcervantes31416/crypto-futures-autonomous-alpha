# crypto-futures-autonomous-alpha

Repositorio y bóveda Obsidian canónica para investigación verificable y eventual operación de un bot cuantitativo de futuros cripto. La configuración `.obsidian/` es local y está fuera de Git; datasets, credenciales y ledgers permanecen fuera del repositorio.

Estado actual bajo MISSION-03 + MISSION-04 + MISSION-05:

- B24 y B10 VALIDATION fueron consumidas una vez; ambas lineages cerraron `NO_PASS` sin retuning.
- Lineage-005 identificó carry lineal positivo, pero falló margen aislado y el
  screen conservador por sleeve de cross-collateral; quedó cerrada.
- Lineage-006 identificó inverse carry operable en Binance, pero quedó `NO_PASS`
  al fallar el floor predeclarado de años positivos.
- Lineage-007 añadió histéresis causal y pasó DEVELOPMENT/falsificación. Su freeze
  2025 permanece vigente e idéntico; la SELECTION está
  `SEALED_UNACQUIRED_AWAITING_AUTHORIZATION` y no se ha abierto ni consumido. Un
  stress adicional de concentración y fallos de receipts pasó 8/8 sin retuning.
- TEST y CONFIRMATION permanecen sellados. No hay autorización para Demo, mainnet
  operativo, credenciales, órdenes, capital, shadow o procesos persistentes.
- Bóveda canónica: esta raíz, vault id `d9259a688e9cf941`; `Trading` conserva sólo memoria del laboratorio legado.
- LLM Wiki: `index.md` → hubs/páginas focales → fuentes/artefactos. `log.md` es
  append-only y `python tools/wiki_lint.py` valida el grafo.

Punto de entrada de Codex: `AGENTS.md` → `PROJECT_STATE.md` → `index.md` → contexto focal.
