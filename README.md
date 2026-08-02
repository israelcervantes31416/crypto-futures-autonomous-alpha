# crypto-futures-autonomous-alpha

Repositorio y bóveda Obsidian canónica para investigación verificable y eventual operación de un bot cuantitativo de futuros cripto. La configuración `.obsidian/` es local y está fuera de Git; datasets, credenciales y ledgers permanecen fuera del repositorio.

Estado actual bajo MISSION-03 + MISSION-04:

- B24 y B10 VALIDATION fueron consumidas una vez; ambas lineages cerraron `NO_PASS` sin retuning.
- Lineage-005 identificó carry lineal positivo, pero falló margen aislado y el
  screen conservador por sleeve de cross-collateral; quedó cerrada.
- Lineage-006 inverse coin-collateral pasó economía y margen en Bybit DEVELOPMENT
  (6.92% anualizado, DD 1.80%), pero la ejecución incondicional falló el peor día
  de liquidez y el archivo estático de Binance tiene funding incompleto. Estado:
  `BLOCKED_BY_DATA`, sin candidato congelado.
- No existe candidato congelado ni autorización para TEST, CONFIRMATION, Demo, mainnet, credenciales, órdenes o capital.
- Bóveda canónica: esta raíz, vault id `d9259a688e9cf941`; `Trading` conserva sólo memoria del laboratorio legado.

Punto de entrada de Codex: `AGENTS.md` → `PROJECT_STATE.md` → misiones activas → manifests focales.
