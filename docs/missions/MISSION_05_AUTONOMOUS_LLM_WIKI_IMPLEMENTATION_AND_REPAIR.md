# MISSION-05 — Autonomous LLM Wiki Implementation and Repair

**Proyecto:** `crypto-futures-autonomous-alpha`
**Bóveda canónica:** `C:\Users\israe\Desktop\crypto-futures-autonomous-alpha`
**Vault ID:** `d9259a688e9cf941`
**Agentes responsables:** Codex y Claude Code
**Relación con MISSION-03 y MISSION-04:** complementaria
**Activación recomendada:** después de cerrar la SELECTION 2025 actualmente congelada
**Objetivo:** convertir la bóveda actual en una LLM Wiki persistente, incremental, interconectada y autónomamente mantenida

---

## 1. Mandato

Transformar la bóveda actual desde una colección de archivos Markdown parcialmente aislados hacia una wiki viva y acumulativa mantenida por Codex y Claude Code.

La wiki debe:

- compilar conocimiento una sola vez;
- conservarlo entre sesiones;
- enriquecerlo con cada experimento, fuente, análisis y decisión;
- actualizar contradicciones y conocimiento sustituido;
- conectar conceptos, mecanismos, lineages, riesgos, decisiones, datos y evidencia;
- reducir la necesidad de releer raw sources, chats o todo el repositorio;
- permitir que los agentes reanuden el proyecto con contexto mínimo;
- mostrar relaciones semánticas reales en la vista gráfica de Obsidian.

No basta con que existan archivos `.md`, una ruta correcta o `PROJECT_STATE.md`.

---

## 2. Autonomía

Codex y Claude Code conservan 100% de autonomía, control y decisión dentro de DEVELOPMENT.

Esta misión define el resultado, no una arquitectura rígida. Los agentes deciden estructura, convenciones, frontmatter, páginas, índices, enlaces, herramientas, scripts, lint, automatización e integración con Git.

Pueden aceptar, modificar o rechazar cualquier sugerencia concreta si encuentran una solución superior que preserve el propósito.

ChatGPT actúa únicamente como asesor no vinculante.

---

## 3. Arquitectura conceptual

La wiki debe respetar tres capas:

### Fuentes raw

Fuentes originales e inmutables: documentación, papers, transcripciones, datasets, manifests, resultados, checkpoints, artefactos e imágenes.

### Wiki

Páginas generadas y mantenidas por los agentes: conceptos, mecanismos, lineages, estrategias, riesgos, decisiones, fuentes, resultados, contradicciones, síntesis, comparaciones y preguntas abiertas.

### Schema

Reglas compactas que indican cómo mantener la wiki. Deben reflejarse, cuando sea oportuno, en `AGENTS.md`, `CLAUDE.md`, la misión activa y documentación mínima del wiki schema.

---

## 4. Índice y registro

Debe existir `index.md` o un equivalente funcional como catálogo orientado a contenido.

Debe existir `log.md` o un equivalente funcional como registro cronológico append-only.

`index.md` debe permitir encontrar rápidamente páginas, categorías, lineages, conceptos, fuentes, decisiones, riesgos y síntesis.

`log.md` debe registrar de forma compacta ingests, consultas importantes, lint passes, migraciones, cambios de schema, decisiones, cierres de lineages y consumo de splits.

---

## 5. Ingest

Cuando aparezca una nueva fuente, experimento, resultado o análisis de valor, el agente no debe limitarse a crear una nota aislada.

Debe decidir qué conocimiento durable merece integrarse y actualizar, cuando corresponda:

- página de la fuente;
- páginas conceptuales;
- página de la lineage;
- decisiones;
- riesgos;
- contradicciones;
- síntesis;
- `index.md`;
- `log.md`;
- `PROJECT_STATE.md`;
- enlaces entrantes y salientes.

Una fuente puede modificar varias páginas.

Evitar ruido, duplicación, copiar datasets, logs masivos, cada trial o chats completos.

---

## 6. Query y acumulación

Cuando una consulta produzca una comparación, síntesis, teoría, descubrimiento, contradicción, nuevo riesgo o decisión durable, el agente debe considerar archivarla como conocimiento wiki y enlazarla con las páginas relevantes.

Las respuestas valiosas no deben desaparecer en el historial del chat.

---

## 7. Wikilinks y grafo

Las relaciones deben expresarse mediante enlaces internos reales de Obsidian:

```markdown
[[PROJECT_STATE]]
[[Funding Carry]]
[[Lineage 007 - Funding Hysteresis]]
[[Liquidation Risk]]
```

Las menciones en texto plano, rutas o bloques de código no sustituyen los wikilinks.

El grafo debe surgir de relaciones semánticas reales. No enlazar todo con todo.

Hubs posibles:

- `[[index]]`;
- `[[PROJECT_STATE]]`;
- `[[Decisions]]`;
- `[[Missions]]`;
- `[[Lineages]]`;
- `[[Mechanisms]]`;
- `[[Risks]]`;
- `[[Datasets]]`;
- `[[Sources]]`;
- `[[Open Questions]]`.

Cada página durable debería enlazar mecanismo, arquitectura, riesgo, datos, lineage, decisión y estado cuando corresponda.

---

## 8. Lint

Deben existir lint passes periódicos o un mecanismo equivalente para detectar:

- páginas huérfanas;
- enlaces rotos;
- conceptos mencionados sin página;
- páginas duplicadas;
- claims contradictorios u obsoletos;
- decisiones sustituidas;
- fuentes sin integrar;
- páginas sin procedencia;
- rutas antiguas;
- notas del proyecto equivocado;
- gaps de conocimiento;
- páginas demasiado grandes;
- resúmenes desactualizados;
- estado inconsistente entre wiki, Git y artefactos.

El lint puede sugerir nuevas preguntas, fuentes, consolidaciones o archivos a archivar.

---

## 9. Procedencia y contradicciones

Las páginas deben distinguir entre:

- hecho observado;
- resultado experimental;
- inferencia;
- hipótesis;
- opinión;
- fuente externa;
- decisión;
- conocimiento sustituido.

Cuando nueva evidencia contradiga una página, debe actualizarse la síntesis, preservarse la procedencia, marcarse el claim sustituido y registrarse el cambio en `log.md`.

---

## 10. Integración con la investigación cuantitativa

La wiki debe representar de forma navegable:

- lineages abiertas y cerradas;
- mecanismos;
- datasets;
- splits consumidos;
- freezes;
- holdouts;
- resultados;
- motivos de cierre;
- riesgos;
- controles;
- operabilidad;
- capacidad;
- margen;
- ejecución;
- decisiones;
- preguntas abiertas;
- oportunidades.

Cada lineage debe enlazar mecanismo, datos, especificación, resultados, controles, decisión, riesgos y siguiente estado.

---

## 11. Ahorro de contexto

La wiki debe reducir tokens mediante una ruta focal:

```text
archivo de entrada
→ index
→ PROJECT_STATE
→ páginas focales
→ artefactos autoritativos
→ código estrictamente necesario
```

Los agentes no deben releer por defecto toda la bóveda, todo el repositorio, todas las misiones, todos los checkpoints, chats o raw sources.

---

## 12. Integración con skills, hooks y workflows

Los agentes pueden integrar la wiki con:

- skills;
- hooks;
- eval-driven loops;
- background work;
- colaboración Codex–Claude;
- lint automático;
- actualización de índice y log;
- validación de enlaces;
- detección de huérfanos.

La implementación pertenece a los agentes. No construir tooling complejo si una solución simple ofrece el mismo valor.

---

## 13. Compatibilidad con Git y Obsidian

La bóveda comparte raíz con el repositorio.

Debe preservarse:

- `.obsidian` local y fuera de Git;
- Markdown durable versionable;
- ausencia de secretos;
- ausencia de datasets pesados versionados;
- enlaces relativos estables;
- compatibilidad entre Codex y Claude Code.

---

## 14. Reparación del estado actual

La bóveda actual contiene nodos aislados y relaciones insuficientes.

Los agentes tienen autoridad para:

- auditar todos los `.md`;
- identificar páginas durables;
- crear páginas conceptuales;
- crear hubs;
- añadir wikilinks reales;
- fusionar duplicados;
- archivar backups;
- actualizar índices;
- crear `index.md`;
- crear `log.md`;
- reparar enlaces;
- añadir frontmatter;
- registrar procedencia;
- separar raw de síntesis;
- corregir páginas obsoletas;
- preservar evidencia.

No deben enlazar artificialmente todos los archivos.

---

## 15. Relación con el trabajo económico

La implementación de la wiki no debe bloquear innecesariamente DEVELOPMENT, SELECTION, CONFIRMATION, reproducción independiente, shadow, Demo u operación.

Puede desarrollarse incrementalmente.

No debe invalidar freezes vigentes.

---

## 16. Criterio de éxito

La misión se considera integrada cuando:

- existe índice funcional;
- existe log cronológico;
- los hubs principales están conectados;
- las lineages tienen páginas relacionadas;
- los conceptos importantes tienen páginas;
- decisiones y riesgos están enlazados;
- el grafo muestra relaciones semánticas;
- las páginas huérfanas importantes fueron resueltas;
- los agentes pueden reanudar con contexto focal;
- nuevos ingests actualizan múltiples páginas relevantes;
- las consultas valiosas pueden archivarse;
- existe lint periódico o equivalente;
- la wiki reduce relectura y tokens;
- Codex y Claude Code mantienen la wiki autónomamente.

---

## 17. Instrucción final

Construyan una wiki viva.

No una carpeta de Markdown.

Compilen conocimiento.

Conecten evidencia.

Mantengan procedencia.

Preserven contradicciones.

Actualicen síntesis.

Creen relaciones reales.

Eliminen ambigüedades.

Reduzcan relectura.

Ahorren tokens.

Usen Obsidian como IDE del conocimiento.

Mantengan autonomía total.

Continúen construyendo el sistema rentable y operable.
