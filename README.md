# crypto-futures-autonomous-alpha

> **ARCHIVED ENGINEERING AND ECONOMIC PRECURSOR — 2026-08-20**
>
> Start at [PROJECT_STATE.md](PROJECT_STATE.md), [index.md](index.md) and
> [wiki/FINAL_OVERVIEW.md](wiki/FINAL_OVERVIEW.md). Active research and the frozen
> Demo champion live in `btc-futures-autonomous-alpha`; this repository has no
> order authority and did not demonstrate profitability.

Repositorio y bóveda Obsidian canónica para la investigación verificable y la eventual
operación de un bot cuantitativo de futuros cripto de Binance.

**Esta portada es estable y no contiene estado del proyecto.** El candidato, las métricas, el
runtime, los splits, los gates, los riesgos, la rama y el PR viven **únicamente** en
[`PROJECT_STATE.md`](PROJECT_STATE.md).

## Por dónde entrar

| Archivo | Para qué |
| --- | --- |
| [`PROJECT_STATE.md`](PROJECT_STATE.md) | Única autoridad del estado actual y punto exacto de reanudación. **Empieza aquí.** |
| [`CLAUDE.md`](CLAUDE.md) | Contrato permanente de Claude Code: mandato, autoridad, límites, integridad. |
| [`AGENTS.md`](AGENTS.md) | Contrato permanente de Codex. Simétrico al anterior. |
| [`index.md`](index.md) | Router de la LLM Wiki hacia las páginas focales. |
| [`docs/missions/`](docs/missions) | Misiones. La activa se declara en `PROJECT_STATE.md` §3. |
| [`DECISIONS.md`](DECISIONS.md) | Decisiones durables y su procedencia. |
| [`DATA_CATALOG.json`](DATA_CATALOG.json) | Catálogo maestro de datasets: punteros, ventanas, splits, checksums. |
| [`log.md`](log.md) | Historia append-only, incluidas correcciones y retractaciones. |

## Convenciones invariantes

- `.obsidian/` es configuración local y está fuera de Git.
- Datasets, credenciales, fills y ledgers grandes permanecen fuera del repositorio; sólo se
  versionan manifests, contratos y resultados.
- `python tools/wiki_lint.py` valida el grafo de la wiki y los invariantes de deriva antes de
  cada checkpoint.
- `docs/archive/` contiene material `archived-noncanonical`: sin autoridad, sólo procedencia.
