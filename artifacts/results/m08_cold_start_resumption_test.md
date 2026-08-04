# MISSION-08 §5 — prueba de reanudación limpia

> **Actualización 2026-08-04, tras el cierre canónico.** Los dos PR apilados se fusionaron y
> `main` pasó a ser la autoridad, así que la pregunta «¿está `main` por detrás?» dejó de ser
> cierta y sus frases se retiraron correctamente del estado — **con lo que esta prueba falló
> 17/18 sobre un estado que había mejorado**. La necesidad durable que protegía no era «main está
> por detrás» sino **«cuál es la base autoritativa»**, y eso es lo que comprueba ahora. Reinsertar
> la frase vieja para que el test pasara habría devuelto una afirmación falsa al archivo de estado.
> Cifras vigentes: **18/18**, contexto 147,024 → 36,067 bytes (**−75.5%**).

`PASS`. Harness re-ejecutable: `python tools/claude_cold_start_test.py --baseline-ref 6a1d5f5`.
Resultado JSON: `artifacts/results/m08_cold_start_resumption_test.json`.

## Presupuesto de lectura

Exactamente lo que MISSION-08 §5 permite: contrato + estado + router + misión activa + dos
páginas focales.

| Archivo | Bytes |
|---|---|
| `CLAUDE.md` | 11,067 |
| `PROJECT_STATE.md` | 12,886 |
| `index.md` | 3,660 |
| `docs/missions/MISSION_08_...md` | 19,237 |
| `wiki/Prospective Runtime.md` | 10,712 |
| `wiki/Lineage 035 - Leg Concentration.md` | 5,977 |
| **Total** | **63,539** |

## Coste de contexto, antes y después

Sobre los tres archivos que un agente **debe** cargar para reanudar, medidos contra el commit
`6a1d5f5`:

| | Antes | Después |
|---|---|---|
| `CLAUDE.md` | 10,037 | 11,067 |
| `PROJECT_STATE.md` | **125,458** | **12,886** |
| `index.md` | 11,529 | 3,660 |
| **Total** | **147,024** | **27,613** |

**Reducción del 81.2%.** El contrato creció ~1 KB porque ahora contiene reglas permanentes que
antes estaban dispersas; el estado cayó un 90% porque la historia se movió a `log.md`, a las
páginas semánticas y al archivo verbatim
`docs/archive/PROJECT_STATE.20260803.superseded.md`.

## Las dieciocho preguntas

18 de 18 respondidas dentro del presupuesto, cero fuera de él. Las doce que exige MISSION-08 §5
más seis que este proyecto no puede permitirse que un agente nuevo desconozca: que `main` está
por detrás, que el riesgo de composición del universo sigue abierto, que el PnL de Demo no es
evidencia de rentabilidad, dónde está el canary, dónde la evidencia primaria y cuál es la
acción exacta siguiente.

Cada respuesta se localiza por marcador, y el harness registra **qué archivo la suministra**, de
modo que una pregunta que dependa de un archivo fuera del presupuesto falla en voz alta. Cuatro
preguntas de estado —candidato operativo, benchmark, rama y PR— sólo las responde
`PROJECT_STATE.md`, que es exactamente la propiedad que la reconciliación buscaba: **una sola
autoridad por tipo de conocimiento**.

## Alcance honesto de esta prueba

Verifica que las respuestas son **localizables** dentro del presupuesto y que siguen siéndolo
cuando los archivos cambien. **No** verifica que un modelo razone correctamente a partir de
ellas; eso no es algo que un lint pueda afirmar, y presentarlo como si lo fuera sería
precisamente el ruido tranquilizador que este proyecto rechaza. Su valor es de regresión: si
alguien vuelve a mover el estado a un contrato permanente, o vacía `PROJECT_STATE.md`, esta
prueba falla antes de que el siguiente agente lo pague en contexto.
