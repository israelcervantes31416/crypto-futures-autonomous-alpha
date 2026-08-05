---
id: wiki-thin-stratum-replication
type: focal
status: active
updated: 2026-08-05
sources:
  - artifacts/freezes/m09_lineage_044_thin_stratum_cascade_development_contract.json
  - artifacts/results/m09_lineage_044_thin_stratum_cascade.json
  - artifacts/results/m09_thin_stratum_acquisition_manifest.json
---

# Thin Stratum Replication — el mecanismo generaliza; mi estrato elegido no era el que creía

Lineage-044 llevó la regla de [[Cascade Exhaustion]] a **166 símbolos que este proyecto nunca había
visto** a 15 minutos. Dos resultados independientes, y el segundo es una crítica a mi propio diseño.

## 1. La adquisición: point-in-time, y la supervivencia conservada a propósito

Regla mensual, evaluada con datos **estrictamente anteriores** al inicio de cada mes: 90 días de
historia de listado, impresión en los últimos 5 días, mediana rezagada de 30 días ≥ 5M USDT/día, y
ranking por esa **mediana rezagada de volumen**. Volumen y nada más — nunca un retorno, nunca un
Sharpe, nunca un resultado. Estrato declarado: **rangos 21–60**. Unión sobre meses, menos los 40 ya
en poder del proyecto.

**Sin filtro de supervivencia de ningún tipo.** No hay mínimo de días vivos ni requisito de estar
vivo al final de la ventana — ese es exactamente el defecto que sesgó la extensión previa de 80
nombres, ya registrado en `DATA_CATALOG.json`. **20 nombres se deslistan dentro de la ventana y los
20 se conservan.**

Verificado en los datos, no sólo declarado: BZRXUSDT termina 2021-12, BTTUSDT 2022-01, DODOUSDT
2022-05, HNTUSDT 2024-05, mientras los vivos llegan a 2024-12. Fechas de listado igualmente reales:
ARBUSDT arranca 2023-03, SUIUSDT 2023-05.

**5,473 objetos verificados por checksum, 0 mismatches**, 0.64 GB. Los 4,487 «absent» son meses
anteriores al listado de cada símbolo, que es el resultado correcto. Panel 1827 × 166 × 96, cobertura
de barras 0.539, **0 símbolos sin datos**.

## 2. A2 `PASS` — replicación en una prueba que podía refutar L042

Regla de L042 **congelada en todos sus aspectos**, porque la pregunta era generalidad y retocar algo
habría respondido una pregunta más débil.

| Corte | Estrato nuevo | Panel congelado |
| --- | --- | --- |
| Z=4 | +0.094% | +0.11% |
| Z=6 | +0.811% | +0.85% |
| Z=8 | **+2.503%** | +2.00% |

Gradiente monótono; t agrupada por día **+1.03 / +3.58 / +5.41**; control de barra aleatoria:
observado con gate **+2.218%** contra el **máximo** de 200 sorteos, **+0.342%**; `SIGN_FLIPPED`
pierde (−5.50%).

**El mecanismo no es específico de la composición del panel congelado.** Esa era la vía por la que
este lineage podía tumbar mi propio resultado anterior, y el contrato ya declaraba que un fallo se
reportaría como negativo decisivo. No falló.

**Hallazgo nuevo sobre D-042: la decadencia monótona está AUSENTE aquí.**

| Año | Majors | Estrato 21–60 |
| --- | --- | --- |
| 2021 | +26.9% | +6.8% |
| 2022 | +12.8% | +5.0% |
| 2023 | +2.2% | +5.2% |
| 2024 | +1.8% | +3.9% |

Los majors cayeron un factor 15; este estrato es plano. Es **consistente con la lectura de prima por
liquidez** de D-042 —los libros más competidos se comprimen primero— y es evidencia nueva sobre ella,
no una repetición.

## 3. A1 `FAIL` — y la causa es mi elección de estrato, no el mercado

El propósito declarado de la adquisición era comprar los positivos que la cláusula F3 necesita. Falló
y no por poco: **0.61×** los positivos totales y **0.24×** los que pasan el gate, contra un umbral
declarado de **3×**.

**Sospecha descartada antes de escribir la conclusión:** que mi filtro de liquidez sobre la **suma**
de volumen de 15m subestimara el volumen diario donde la cobertura es parcial. Medido, el cociente
suma-15m sobre diario-verdadero tiene mediana **1.000**, p10 1.000, p90 1.000, y **cero** symbol-days
se pierden por ahí. **El fallo es propiedad del estrato, no del filtro.**

**Causa 1 — la banda es más estrecha en symbol-days que el propio panel congelado.**

| | symbol-days elegibles |
| --- | --- |
| 40 congelados | **65,272** |
| 166 del estrato 21–60 | **36,168** |

**45% menos, con cuatro veces los símbolos.** Los rangos 21–60 exigen ≥60 nombres elegibles para
llenarse y hubo meses con **3**, así que la banda va medio vacía: media real **19.83 huecos de 40**,
y cada símbolo pasa por ella brevemente.

**Causa 2 — el estrato no es delgado.** Volumen diario mediano rezagado **$70M**, p05 **$19M**. Los
rangos 21–60 de todos los perpetuos USDT son el **segundo escalón de majors**, no nombres delgados.
El argumento de mecanismo del contrato apuntaba a libros poco profundos; los de esta banda son
profundos. Por eso **el coste escalado por liquidez que construí y corregí nunca mordió**: el suelo
de 42bp aplicó al **94.5%** de los symbol-days.

**Consecuencia:** los positivos escalan con **symbol-days elegibles**, no con delgadez. El conteo no
se compra bajando de liquidez; exige una banda **más ancha** o **tiempo prospectivo**. Eso es un
argumento de potencia, no de mecanismo, y **ensanchar exige contrato nuevo** — el de L044 lo prohíbe
expresamente después de verlo fallar.

## 4. A3 `FAIL`, y de hecho impotente

Sobre el subconjunto con gate quedan **n=129 con 1 positivo**. No se calibra nada con un positivo;
el AUC de 0.2344 es ruido. F3 aquí no falló, **fue impotente**. Ver
[[Calibrated Event Probability]].

## 5. A4 `PASS` en sus propios términos, sin promover nada

+4.16% anual, Sharpe 0.746, p95 bootstrap DD 7.55%, ambas mitades positivas (+3.91% / +4.52%), alpha
t **+1.91** sobre **40 operaciones**. Insuficiente por potencia, y no se busca promoción: L042 sigue
bloqueado por multiple testing y por D-042 con independencia de esto.

## 6. Marcador de mis predicciones: 1 de 3

- **«A1 pasa casi mecánicamente» — MAL.** Y era comprobable **antes** de adquirir: la propia corrida
  de selección ya imprimió «elegibles/mes, mínimo 3», lo que implicaba una banda vacía al principio.
  No uní esos dos hechos.
- **«A2 replica» — BIEN.**
- **«A4 falla o es marginal porque la capacidad muerde» — MAL en ambos.** A4 pasó y la capacidad
  **nunca** mordió: **0 de 40** operaciones topadas por participación, porque una cascada llega
  **con** shock de volumen, así que el 2% de la barra de entrada es generoso justo cuando se opera.
  **La capacidad de este mecanismo debe medirse en barras de evento, no en barras medias**, y medirla
  en barras medias la habría subestimado. El mecanismo que invalidó mi predicción es en sí un
  hallazgo, y corrige el techo de capacidad que [[Cascade Exhaustion]] §5 dedujo de profundidad media.
