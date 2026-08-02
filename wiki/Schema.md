---
id: wiki-schema
type: schema
status: active
updated: 2026-08-01
sources:
  - docs/missions/MISSION_05_AUTONOMOUS_LLM_WIKI_IMPLEMENTATION_AND_REPAIR.md
---

# Schema

## Capas

- **Raw:** misiones, specs, resultados, freezes y artefactos. Son evidencia; no se
  reescriben para embellecer la wiki.
- **Wiki:** síntesis durable en `wiki/`, [[index]], [[log]] y [[PROJECT_STATE]].
- **Schema:** esta página y las reglas compactas de `AGENTS.md`/`CLAUDE.md`.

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
