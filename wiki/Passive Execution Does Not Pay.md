---
id: passive-execution-does-not-pay
type: focal
status: active
updated: 2026-08-06
sources:
  - artifacts/freezes/g002_passive_execution_contract.json
  - artifacts/results/g002_passive_execution.json
---

# La ejecución pasiva no paga, y la selección adversa es plana

Segunda lineage greenfield de MISSION-12, **cerrada `C1`**. Decisiones durables D-060 y D-061.
Antecedentes: [[Order Flow Has No Tradeable Drift]], [[Execution Cost At Size]].

## 1. El control era el estudio

Publicar una compra por debajo del mercado y llenarse **sólo** cuando el precio baja da mejor
entrada que el open para **cualquier** señal, incluida ninguna. Esa ganancia es el rebote de la
horquilla, no alpha. Así que el objeto primario fue el control `RANDOM`, y cada señal se lee como
**incremento sobre él** a idénticos parámetros.

Cuatro conservadurismos, declarados antes del primer número: fill sólo por **penetración
estricta** (sustituto de la posición en cola), toda salida no llenada **forzada a cierre taker**,
ambigüedad intrabarra resuelta **en contra**, y los no-fills **contados como cero** en vez de
descartados —descartarlos es como miente un backtest maker, porque los que no llenan son
justamente los que se escaparon al alza—.

## 2. `RANDOM` pierde en las nueve celdas

Neto en bp **por señal** para el control:

| k \ m | 0.25 | 0.5 | 1.0 |
| --- | --- | --- | --- |
| 0.25 | −17.56 | −13.75 | −9.47 |
| 0.5 | −12.43 | **−10.15** | −6.61 |
| 1.0 | −6.62 | −5.21 | −3.71 |

Ninguna positiva → **`C1`**. Tasa de fill 0.776 / 0.594 / 0.315 al alejar la orden 0.25σ, 0.5σ, 1σ.

## 3. La cifra que importa: ~17bp por fill, y **plana** en la distancia

`RANDOM` da **−17.08bp por operación llenada** con fees de sólo 4–8.5bp, así que el bruto de un
fill pasivo aleatorio es de **−9 a −13bp**. Eso es lo que cuesta conseguir un fill pasivo.

El gradiente del neto **por señal** invita a extrapolar hacia k grande. **No hay que hacerlo.** El
neto **por fill** apenas se mueve: **−17.71, −17.08, −16.52** con m=0.5 al pasar k de 0.25 a 1.0,
mientras el fill cae de 0.776 a 0.315. La mejora del neto por señal es **dilución por no operar**.
Alejar la orden no compra mejores fills; compra **menos** fills.

## 4. Las señales baten al control, y por eso no basta

`VACUUM_REVERSION` **+2.73bp** sobre `RANDOM`; `DISLOCATION_REVERSION` **+0.77bp**. La señal de
G001 es real y **reaparece de forma independiente** en un diseño distinto. Pero **+2.7bp contra
~17bp** es un cuarto de lo necesario: no falta precisión, falta un **orden de magnitud**.

## 5. El target apretado destruye valor

La cláusula P5 fuerza **todas** las salidas a cierre taker y sale **mejor** que el primario:
`RANDOM` **−6.34** contra **−10.15**. El target de 0.5σ **corta la cola favorable** y eso cuesta más
que los 4.5bp extra de fee — tras un fill pasivo el precio **sigue revirtiendo más allá** del
target. Coincide con el gradiente en m (−20.9 → −17.1 → −11.1 por fill) y confirma **D-048**: un
control de riesgo calibrado a comodidad destruye el mecanismo.

## 6. El sesgo del modelo de fill no tiene signo

- Exigir **penetración** sobre-selecciona fills adversos: una orden al frente de la cola también se
  llenaría cuando el precio sólo toca, y esos fills son **menos** adversos → cifra **pesimista**.
- Pero la **posición en cola** implica que penetrar **no garantiza** fill → cifra **optimista**.

Las dos direcciones existen y estos datos **no resuelven** cuál domina. La ruta se cierra **con esta
evidencia**; reabrirla exige **datos de libro**, no un supuesto más amable. Cambiar el supuesto tras
ver el resultado es precisamente lo que la predeclaración impide.

## 7. Dos defectos propios

La primera corrida devolvió **NaN en todo**: las operaciones cuya barra de salida no tenía precio
—símbolo deslistado a media posición— se puntuaban igual. Ahora se **excluyen y se cuentan**;
ponerlas a cero afirmaría un resultado plano para un deslistado.

Y peor: **la lógica de veredicto leyó ese NaN como aprobado**, porque `NaN <= base` es falso y la
cadena caía en «la señal bate al bounce» sobre un estudio que no había calculado nada. Ahora un
estadístico no finito es `VOID`, `aggregate()` levanta excepción, y un test construye la entrada
exacta que lo habría cazado.

## 8. Reproducir

```bash
python tools/claude_g002_passive_execution.py
```
