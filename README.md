# crypto-futures-autonomous-alpha

Repositorio limpio para especificación, investigación verificable y eventual operación de un bot cuantitativo de futuros cripto. Este repositorio no contiene datasets, credenciales, runtimes heredados ni código de replay.

Estado fundacional:

- B33 conserva 12 candidatos exactos para reproducción sin retuning.
- La evidencia histórica de PnL B33 no es autoritativa.
- `DEVELOPMENT`, `SELECTION` y `CONFIRMATION` permanecen separados; `CONFIRMATION` no fue abierta.
- La verdad económica se define en [EXPERIMENT_PROTOCOL.md](EXPERIMENT_PROTOCOL.md), se prueba con `fixtures/economic/` y se reconcilia desde el ledger.
- La recuperabilidad y sus checksums están en `artifacts/preflight/b33_recoverability.json`.
- No se ha demostrado una estrategia rentable y no existe autorización para Demo, mainnet, credenciales, órdenes ni capital.

Punto de entrada: leer primero `EXPERIMENT_PROTOCOL.md`, `DECISIONS.md`, `DATA_CATALOG.json` y el preflight. No consultar resultados B33 para cambiar candidatos o reglas.
