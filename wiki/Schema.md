---
id: wiki-schema
type: schema
status: active
updated: 2026-08-07
sources:
  - docs/missions/MISSION_05_AUTONOMOUS_LLM_WIKI_IMPLEMENTATION_AND_REPAIR.md
  - docs/missions/MISSION_08_CANONICAL_WIKI_RECONCILIATION_AND_PROFIT_ACCELERATION.md
  - tools/wiki_lint.py
---

# Schema

## Una autoridad por tipo de conocimiento

Ésta es la regla que MISSION-08 hizo verificable, no sólo declarada:

| Tipo de conocimiento | Autoridad única |
|---|---|
| Reglas permanentes del agente | `CLAUDE.md` y `AGENTS.md`, simétricos y **sin snapshots** |
| Estado actual: candidato, benchmark, runtime, splits, gates, riesgos, rama, PR, siguiente prioridad | **`PROJECT_STATE.md`** |
| Trabajo autorizado | misión activa en `docs/missions/` |
| Navegación | `index.md`, router y nunca segundo estado |
| Decisiones durables y procedencia | `DECISIONS.md` |
| Conocimiento semántico | páginas de `wiki/` |
| Datasets: punteros, ventanas, splits, checksums | `DATA_CATALOG.json` |
| Evidencia primaria | `artifacts/` y `data/` |
| Historia, correcciones y retractaciones | `log.md`, append-only |

Un veredicto de lineage es permanente y vive en su página. Un **rol** —qué libro opera hoy—
cambia y vive **sólo** en `PROJECT_STATE.md`. Confundirlos es la deriva que MISSION-08 corrigió.

## Capas

- **Raw:** misiones, specs, resultados, freezes y artefactos. Son evidencia; no se
  reescriben para embellecer la wiki.
- **Wiki:** síntesis durable en `wiki/`, [[index]], [[log]] y [[PROJECT_STATE]].
- **Schema:** esta página y las reglas compactas de `AGENTS.md`/`CLAUDE.md`.
- **Archivo:** `docs/archive/` conserva material sustituido con
  `status: archived-noncanonical`, `authority: none` y `exclude_from_context: true`. El lint lo
  **excluye del grafo**, así que no puede crear enlaces entrantes falsos ni competir con una
  autoridad vigente. No se borra: conserva procedencia.

## Claim contract

Toda afirmación material debe poder distinguirse como hecho observado, resultado
experimental, inferencia, hipótesis, opinión o decisión. Las páginas enlazan su
procedencia en frontmatter y, cuando importe, junto al claim.

Para gates humanos, separar texto del prompt, autoridad y evidencia ejecutada. Un
prompt o resumen puede transmitir contexto, pero no prueba por sí solo que hubo
autorización, adquisición, apertura, consumo o cierre. Los cambios de estado de un
holdout requieren una instrucción humana inequívoca y el artefacto auditable
correspondiente; si difieren, prevalece el estado más conservador y se registra la
contradicción sin borrar el historial.

## Ingest incremental

1. Preservar la fuente raw y su hash/procedencia.
2. Extraer solo conocimiento durable.
3. Actualizar la página de lineage o concepto afectado.
4. Actualizar hubs únicamente si cambia navegación o estado.
5. Añadir una entrada compacta a [[log]].
6. Actualizar [[PROJECT_STATE]] solo si cambia estado, gate o reanudación.
7. Ejecutar `python tools/wiki_lint.py`.

## Query y compaction

Ante una tarea: contrato → [[index]] → 1–4 páginas focales → `rg`. Consultar [[PROJECT_STATE]],
`DECISIONS.md`, misión o evidencia primaria sólo si la pregunta necesita su autoridad o detalle;
ninguno forma parte obligatoria del contexto inicial.
Tras la tarea, escribir únicamente si cambió conocimiento durable. Integrar en una página existente
antes de crear otra; sustituir narrativa redundante por la síntesis vigente, conservando estados,
contradicciones y pointers. El objetivo es mayor conocimiento por token, no mayor número de archivos.

`MEASURED`, `INTERPRETATION` y `HYPOTHESIS` no son intercambiables. Una contradicción material marca
la afirmación anterior `SUPERSEDED` o `LIMITED`, explica el cambio y conserva ambas rutas de evidencia.

No crear una página por trial, log, dataset o conversación. No copiar JSON,
ledgers, código ni resultados extensos. Si un claim es sustituido, conservar la
procedencia y registrar la corrección en [[log]].

## Convenciones

- Basenames únicos para que los wikilinks de Obsidian no sean ambiguos.
- Frontmatter obligatorio en páginas wiki: `id`, `type`, `status`, `updated`,
  `sources`.
- Una página debe recibir al menos un enlace entrante semántico.
- Hubs conectan categorías; no enlazan todo con todo.
- `.obsidian/` permanece local e ignorado por Git.

## Invariantes que el lint hace cumplir

`python tools/wiki_lint.py` falla —no advierte— si:

- se declara un **rol de candidato** fuera de `PROJECT_STATE.md` — los marcadores literales
  están en `ROLE_MARKERS` dentro de `tools/wiki_lint.py`, para que esta página no los duplique
  y no se desincronicen — o si `PROJECT_STATE.md` declara más de un `operational_candidate`;
- `canTrade` aparece afirmado como verdadero y falso a la vez en la superficie de routing;
- `$80,000` se describe **sin** decir que es el requisito del routing de 16 slices;
- un contrato (`CLAUDE.md`/`AGENTS.md`) contiene métricas, lineages, hashes, `canTrade`, rama
  o PR, o los dos contratos dejan de ser simétricos;
- `README.md` duplica estado cambiante;
- la wiki activa enlaza material `.previous` o `docs/archive/`;
- un dataset mencionado por la wiki activa no está en `DATA_CATALOG.json`;
- existe trabajo sin fusionar y `PROJECT_STATE.md` no nombra rama y PR;
- hay wikilinks rotos, basenames duplicados, frontmatter incompleto, huérfanos, `.obsidian`
  versionado o un archivo de `docs/archive/` sin sus tres marcas.

Y **advierte** (no falla) si `index.md` o `PROJECT_STATE.md` crecen por encima de sus umbrales
de narrativa, porque eso es deriva gradual y no un error puntual.
