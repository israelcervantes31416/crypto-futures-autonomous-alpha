# Protocolo económico y contratos normativos

**Versión:** `foundation-economic-spec-1.0`
**Misión:** `FOUNDATION-00`
**Agente primario:** `CODEX`
**Reproducción independiente entre agentes:** `PENDING`

Este documento es una especificación normativa, no una implementación. No autoriza replay, alpha research, apertura de SELECTION o CONFIRMATION, Demo, mainnet ni órdenes.

## 1. Jerarquía de verdad

1. Esta especificación económica congelada.
2. Fixtures y cálculos manuales.
3. Ledger de eventos inmutable.
4. Posiciones derivadas.
5. Equity derivada.
6. Métricas.
7. Reportes.

Una métrica o reporte que no reconcilia con el ledger es inválido. El replay legado B33 y sus resultados económicos son referencia histórica, no autoridad.

## 2. Separación de datos

Los splits son intervalos UTC semiabiertos:

- `DEVELOPMENT = [2021-12-01, 2024-01-01)`
- `SELECTION = [2024-01-01, 2025-07-01)`
- `CONFIRMATION = [2025-07-01, 2026-07-01)`

El engine recibe un descriptor de split y un lector que solo puede devolver eventos dentro de ese intervalo. No recibe una ruta global ni un flag para saltar el límite. Features con warm-up pueden consumir historia anterior declarada, nunca historia posterior. Un hash de la vista del split, del warm-up y del manifest se registra antes del replay.

SELECTION permanece sellado hasta congelar engine, oracle independiente, fixtures, candidatos, costos, métricas, floors y seeds usando solo DEVELOPMENT. CONFIRMATION permanece sellado y single-use. La presencia física y el checksum de un archivo no autorizan leer sus valores.

## 3. Tiempo, disponibilidad y orden total

- Timezone: UTC.
- Representación: entero de nanosegundos Unix; las fuentes con milisegundos se convierten exactamente, sin redondeo.
- Cada evento tiene `timestamp`, `available_at`, `source_sequence` y `event_id`. El orden total es `(available_at, timestamp, event_priority, source_sequence, event_id)`.
- Una barra de 5 minutos es `[open_time, close_time)`. OHLCV de la barra solo está disponible al terminarla. `BAR_OPEN` es un evento de precio distinto de la observación `BAR_CLOSE` que genera features.
- Una métrica con `create_time` se retrasa una barra completa. Mark y premium de barra se usan después de su cierre. Funding se usa en su instante oficial de settlement.
- `observation_at` es la máxima disponibilidad de todos los inputs usados; `decision.timestamp >= observation_at`; `submitted_at >= decision.timestamp`.
- Una orden solo puede usar un evento de mercado estrictamente posterior, por secuencia, a la información que produjo su decisión. Nunca se llena con ese mismo evento.

En un límite donde el cierre de una barra y la apertura posterior comparten timestamp de pared, son eventos distintos y el orden económico es:

1. settlement de funding sobre la posición que existía inmediatamente antes del límite;
2. liquidación o forced close ya programados para el límite;
3. publicación de la barra que acaba de cerrar y sus observaciones;
4. mark-to-market, decisiones, cancelaciones y nuevas órdenes;
5. evento de apertura de la barra posterior;
6. fills elegibles contra esa apertura, con reduce-only antes de nuevas entradas;
7. persistencia de ledger y estado.

Una orden creada en el paso 4 solo puede participar en el paso 6 cuando su `eligible_sequence` señala expresamente esa apertura posterior; nunca usa la observación del paso 3 como fill. Un cierre que llena en el timestamp de funding paga/recibe ese funding; una apertura en ese timestamp no.

`latency_bars = L`, con `L >= 1`, significa que una orden de mercado es elegible en la apertura del L-ésimo bar posterior a la barra observada. `L=1` es el primer evento posterior; `L=3` es el tercero. La elegibilidad se expresa también por secuencia para resolver el límite compartido entre un cierre y la siguiente apertura. Cambiar `L` debe cambiar el evento elegible y, si el precio cambia, el fill.

## 4. Reglas B33 congeladas

### 4.1 Datos y features

Se usan los diez símbolos, configuración, splits y seed `330033` inventariados en `DATA_CATALOG.json`. No hay labels entrenadas.

- Grid: 5 minutos, left-closed.
- `ret_w[i] = ln(close[i] / close[i-w])`.
- Open interest se retrasa un bar; `d_oi_w[i] = (oi[i] - oi[i-w]) / oi[i-w]` cuando el denominador es positivo.
- `rv_12d` es la desviación estándar poblacional móvil de retornos log de 5 minutos sobre 3,456 barras, con el valor actual incluido y al menos 90% de cobertura finita.
- `ret_w_norm = ret_w / (rv_12d * sqrt(w))` cuando `rv_12d > 0`.
- `funding_sum_3d` es la suma estricta de settlement rates asignados a las 864 barras terminadas más recientes; cualquier barra ausente en la ventana invalida una suma de una fuente que no sea funding. Una barra sin evento de funding aporta cero, no missing.
- Tradable requiere `open`, `close` y `quote_volume` finitos y `quote_volume > 0`.

Estados de posicionamiento, solo con inputs finitos y distintos de cero:

- retorno positivo y `d_oi` positivo: `NEW_LONGS`;
- retorno positivo y `d_oi` negativo: `SHORT_COVERING`;
- retorno negativo y `d_oi` positivo: `NEW_SHORTS`;
- retorno negativo y `d_oi` negativo: `LONG_LIQUIDATION`.

### 4.2 Señales y salidas

Todos los candidatos B33 congelados declaran `side = +1`, `unit_fraction = 0.10`, `allow_add = false`, `max_units = 1`, take profit deshabilitado y stop catastrófico de 12%.

Para familia `C_FUNDING_CROWDING` con threshold positivo `T` y `trigger_direction = -1`:

- entrada LONG cuando `funding_sum_3d <= -T`;
- estado activo mientras `funding_sum_3d <= -0.5*T`;
- flip cuando `funding_sum_3d >= T`.

Para familia `B_POSITIONING`, lookback `12h`, estado `NEW_LONGS`, sigma `3.0` y `d_oi` mínimo `0.005`:

- entrada LONG cuando el estado es `NEW_LONGS`, `abs(ret_12h_norm) >= 3.0` y `abs(d_oi_12h) >= 0.005`;
- estado activo mientras no aparezca `NEW_SHORTS`;
- flip cuando aparece `NEW_SHORTS` con `abs(ret_12h_norm) >= 3.0`.

Cuando está FLAT, una entrada válida crea una orden LONG. Con posición abierta, la prioridad es: liquidación, stop catastrófico, forced close, holding cap, flip habilitado, pérdida de estado activo, HOLD. `exit_on_state_flip = true` significa `CLOSE_TO_FLAT`; nunca abre el lado opuesto. Esta lectura queda fijada porque el nombre del parámetro, el `side=+1` y el screen que produjo los candidatos dicen “exit”, mientras la reversión del replay legado era contradictoria y no autoritativa. `exit_on_state_flip = false` no ignora la normalización: cierra cuando el estado deja de estar activo.

El holding cap cuenta barras desde el fill de entrada y genera una decisión de cierre cuando se alcanza. Candidatos con 864 y 2,016 barras conservan exactamente esos caps (72 horas y 7 días); no se adaptan a la prioridad futura de 2–8 horas.

## 5. Órdenes, fills y capacidad

### Market

Una orden market llena contra el primer evento elegible. Con datos de barra, el reference price es el open del bar elegible. Si el precio salta, se usa ese open, nunca el stop o cierre ideal. Puede haber partial fill por un límite de liquidez observable; el remainder persiste o se cancela según `time_in_force`.

Para B33, el notional llenable por orden es `min(remainder, 0.02 * known_quote_volume)`, donde `known_quote_volume` es el volumen del último bar cerrado antes del fill. Nunca se usa el volumen completo del bar que apenas abre. Si no es finito o es cero, no hay fill. Este proxy y su incertidumbre deben someterse a stress; no afirma conocer profundidad real.

### Limit y maker

Una limit no llena solo porque el OHLC toca el precio. Requiere un evento posterior que demuestre precio negociable, lado, volumen contra el nivel y, para maker, prioridad/cola conservadora. Sin esa evidencia queda `UNFILLED` o `EXPIRED`. B33 tiene `maker_allowed = false`; todos sus fills son taker. Los fixtures maker usan profundidad sintética explícita y no habilitan maker para B33.

### Parciales, cancelación y reversión

Cada fill aplica solo su delta. Fees y notional usan cantidad ejecutada. Una cancelación afecta únicamente el remainder. Una reversión genérica se normaliza en dos efectos contables bajo el mismo fill: primero reducción a cero y luego apertura del exceso; nunca se atribuye PnL realizado a la nueva posición.

## 6. Costos sin solapamiento

Para un fill con reference price `R`, signed side `s` (`+1` buy, `-1` sell), cantidad absoluta `q` y volumen causal conocido `V`:

- `reference_notional = q * R`;
- `participation = clamp(reference_notional / V, 0, 1)`;
- `impact_bps = 1.0 * 10 * sqrt(participation)`;
- `price_cost_bps = half_spread_bps + slippage_bps + impact_bps`;
- `fill_price = R * (1 + s * price_cost_bps * 1e-4)`;
- `executed_notional = q * fill_price`;
- `fee = abs(executed_notional) * fee_rate`.

Spread, slippage e impacto modifican el fill price. Sus columnas en el ledger son atribuciones diagnósticas no-cash y no vuelven a restarse. Fee, funding y liquidation fee son cargos cash separados. Maker fee/rebate solo se aplica si `liquidity_role = MAKER` está probado; un rebate es fee negativo.

La atribución por fill usa `q * R * component_bps * 1e-4`; la diferencia de redondeo frente al fill se conserva en `price_cost_residual` y debe estar dentro de tolerancia. El precio realizado ya contiene estas atribuciones.

Invariante para LONG y SHORT:

`flat_market_round_trip_net = -(entry_fee + exit_fee + spread_cost + slippage_cost + impact_cost + liquidation_cost)`

con cada componente cobrado exactamente una vez.

Escenarios B33 preservados:

| escenario | taker fee/side | half spread | slippage/side | latency bars |
|---|---:|---:|---:|---:|
| BASE | 5.0 bps | 0.5 bps | 0.5 bps | 1 |
| ADVERSE | 5.5 bps | 1.0 bps | 1.5 bps | 3 |
| SEVERE | 6.0 bps | 2.0 bps | 3.0 bps | 9 |
| PERTURBED | 5.5 bps | 1.5 bps | 2.0 bps | 4 |

## 7. Accounting y reconciliación

Cantidad signed: buy positiva, sell negativa. Para una adición en el mismo lado, average entry es el promedio ponderado por cantidad de fills. Para una reducción:

`realized_pnl = close_quantity * (exit_fill - average_entry) * sign(previous_quantity)`.

Una reducción no cambia el average entry del remanente. Una reversión realiza primero la cantidad cerrada y abre el exceso al precio del fill. Fees se registran por fill; funding por settlement; ambos exactamente una vez.

Por moneda de collateral:

`cash_balance = initial_collateral + cumulative_realized_pnl + cumulative_funding - cumulative_fees - cumulative_liquidation_cost`.

`unrealized_pnl = position_quantity * (mark - average_entry)`.

`equity = cash_balance + unrealized_pnl`.

`gross_exposure = sum(abs(quantity * mark))`; `net_exposure = sum(quantity * mark)`; `actual_leverage = gross_exposure / equity` si equity es positiva. Margin se deriva de reglas versionadas del instrumento y nunca se confunde con notional. B33 usa capital de referencia `100000`, gross cap `1.0`, cap por símbolo `0.25` y no permite leverage antes de CONFIRMATION.

Reconciliación por evento:

- suma de quantity del ledger = posición;
- balance anterior + deltas cash = balance actual;
- equity = cash + unrealized;
- suma por instrumento = cartera;
- cada `fill_id`, `funding_event_id` y cargo aparece una sola vez;
- `cash_net_pnl` y `mid_counterfactual_gross - price_costs - cash_costs` coinciden dentro de tolerancia.

## 8. Stops, gaps, intrabar y liquidación

El stop catastrófico se calcula desde average entry. Para LONG: `entry*(1-stop_fraction)`; para SHORT: `entry*(1+stop_fraction)`. El trigger no es un fill. Al dispararse se emite cierre reduce-only y llena en el primer precio ejecutable posterior. Un gap usa ese precio adverso.

Si OHLC de una misma barra permite stop y take profit pero no revela secuencia, se aplica el resultado económicamente más adverso, incluyendo costos. No se usa una ruta intrabar inventada. Si ninguno puede demostrarse causalmente, se difiere a un evento más granular o se marca no evaluable.

Forced close de split/sesión se agenda ex ante. Para latencia L se presenta a tiempo para llenar, como máximo, en el último bar open dentro del split. Nuevas entradas se bloquean cuando ya no existe una secuencia causal de entrada y cierre dentro del split. Reason codes: `STOP`, `TAKE_PROFIT`, `STATE_INACTIVE`, `STATE_FLIP`, `MAX_HOLD`, `SPLIT_END`, `SESSION_END`, `LIQUIDATION`, `RISK_VETO`, `DATA_INVALID`.

Liquidación se evalúa con mark y reglas de margin versionadas antes de decisiones discrecionales. El fill usa primer precio ejecutable y liquidation fee separado. Si faltan tiers o reglas históricas, la liquidación es `MISSING/MATERIAL` y el replay no puede declarar elegibilidad.

## 9. Funding

En settlement con rate `r`, mark `m` y cantidad preevento `q`:

`funding_cashflow = -q * m * r`.

Así, rate positivo cobra a LONG y paga a SHORT; rate negativo hace lo contrario. El notional es `abs(q*m)` inmediatamente antes del evento. Funding antes de abrir no afecta la posición; funding en el timestamp de un cierre se aplica antes del fill. Cada settlement genera un evento ledger enlazado al `funding_event_id` original.

## 10. Contratos compartidos

Los dos replays futuros compartirán solo estos formatos y fixtures, no código económico.

### Market event

Campos requeridos: `event_id`, `timestamp`, `available_at`, `source_sequence`, `instrument`, `event_type`, `open`, `high`, `low`, `close`, `mark`, `bid`, `ask`, `price`, `base_volume`, `quote_volume`, `funding_rate`, `data_hash`. Campos no aplicables son `null`, no cero.

### Decision

`decision_id`, `timestamp`, `observation_at`, `instrument`, `action` (`LONG|SHORT|FLAT|HOLD|CLOSE|REVERSE`), `target_exposure` o `quantity`, `reason_code`, `candidate_id`, `candidate_hash`, `split`.

### Order

`order_id`, `decision_id`, `submitted_at`, `eligible_at`, `eligible_sequence`, `side`, `order_type`, `quantity`, `limit_price`, `reduce_only`, `time_in_force`, `status`.

### Fill

`fill_id`, `order_id`, `timestamp`, `source_event_id`, `quantity`, `reference_price`, `price`, `liquidity_role`, `fee`, `fee_rate`, `spread_cost`, `slippage_cost`, `impact_cost`, `price_cost_residual`, `executed_notional`.

### Ledger

`event_id`, `source_event_id`, `timestamp`, `instrument`, `event_type`, `quantity`, `price`, `notional`, `fee`, `spread_cost`, `slippage_cost`, `impact_cost`, `funding`, `liquidation_cost`, `realized_pnl`, `unrealized_pnl`, `cash_balance`, `position_quantity`, `average_entry`, `margin`, `equity`, `forced_close_reason`, `candidate_id`, `candidate_hash`, `data_hash`, `engine_version`, `split`.

IDs, timestamps, enums, hashes, reason codes, order/fill linkage, quantities enteras por lot size y secuencia de eventos requieren igualdad exacta. Precios, cantidades fraccionales, PnL, costos, margin y equity usan decimal en la interfaz serializada; cada engine puede calcular con decimal o float64, pero la comparación acepta `abs_error <= 1e-8 USDT` o `relative_error <= 1e-10`, el mayor. Ninguna tolerancia puede ocultar un tick, step size o cargo omitido. Los fixtures pueden declarar tolerancia cero para valores racionales exactos.

## 11. Métricas obligatorias

- Expectativa neta: media de PnL neto por campaña cerrada, incluyendo fees, costos de precio, funding y liquidación; reportar intervalo bootstrap 95%.
- Profit factor: suma de campañas netas positivas dividida por valor absoluto de las negativas; sin pérdidas se reporta `null/infinite_with_sample_warning`, no un pase automático.
- Drawdown: caída máxima de equity reconciliada desde un high-water mark, en USDT y fracción del capital inicial.
- Expected Shortfall 97.5% diario: media de los peores 2.5% de retornos netos por día UTC, incluyendo días cero; reportar magnitud positiva de pérdida.
- Riesgo de ruina anual: moving-block bootstrap de retornos diarios reconciliados, 10,000 paths de 365 días; block length es `max(1, ceil(max_holding_minutes/1440))`; seed se deriva del candidate hash. Ruina es equity <= 50% del capital inicial, margin breach o equity no positiva.
- Estabilidad cronológica: ambas mitades positivas y fracción de trimestres completos positivos.
- Estabilidad transversal: PnL por símbolo y leave-one-symbol-out; especialización solo si fue preregistrada.
- Estabilidad por régimen: resultados en bins de volatilidad, dirección y funding definidos y hasheados usando DEVELOPMENT antes de SELECTION.
- Concentración: leave-best-trade/day/week/month y share del mejor mes.
- Cost stress: BASE, ADVERSE, SEVERE y PERTURBED con latencia efectiva.
- Capacidad: participación, partial/no-fill, impacto, notional máximo y PnL al capital objetivo.
- Integridad: reconciliación, causalidad, cobertura, contaminación, hashes y count de excepciones.

Las métricas se reportan globales y por símbolo, lado, periodo, régimen y reason code cuando el sample lo permite. Un sample insuficiente produce `INSUFFICIENT_EVIDENCE`, no cero ni pase.

## 12. Floors y congelación

Para la reproducción B33 se preserva el floor histórico inmutable: adverse net PnL y expectancy estrictamente positivos; PF >= 1.15; 60 campañas excepcional/100 preferido; ambas mitades positivas; 5 de 6 trimestres; drawdown <= 20%; ES97.5 diaria <= 2.5%; riesgo de ruina < 1%; leave-best trade/day/week/month positivo; mejor mes <= 35%; sin dependencia oculta de símbolo; DSR probability >= 0.95; causalidad/integridad y perturbación de costos aprobadas. No se relaja aunque ningún candidato pase.

Para futuros candidatos, rangos provisionales a justificar antes de SELECTION:

- PF adverso: 1.15–1.30;
- drawdown: 10–20% del capital;
- ES97.5 diaria: 1–2.5%;
- riesgo de ruina anual: 0.1–1%;
- al menos 75–80% de periodos completos positivos;
- mejor mes no mayor de 25–35% del neto;
- participación por orden no mayor de 1–2% del volumen causal conocido;
- net expectancy y su límite bootstrap inferior estrictamente positivos bajo costos adversos.

No son floors finales. Faltan: capital y pérdida tolerable del usuario, tier de fees, distribución observada de spread/slippage, venue e instrumentos autorizados, lot/tick/margin históricos, número de hipótesis, universo, duración esperada, frecuencia y sample alcanzable. Fijar números sin esos inputs sería arbitrario.

Procedimiento de congelación:

1. Usar solo DEVELOPMENT para definir métricas, regímenes, sample mínimo, costos, capital, riesgo y ranges.
2. Ejecutar fixtures en dos implementaciones y reconciliar outputs; discrepancias quedan cerradas antes de datos económicos.
3. Serializar candidatos, specification version, floors, seeds, hashes de datos y engines en JSON canónico.
4. Registrar SHA-256, commit y timestamp; escribir una entrada append-only en el registry.
5. Bloquear cambios; cualquier cambio crea nueva identidad y vuelve a cerrar SELECTION.
6. Revelar SELECTION una vez y evaluar todos los floors simultáneamente, sin waiver.
7. Si ninguno pasa, detenerse. CONFIRMATION no se abre.

## 13. Frontera de independencia

La implementación primaria futura deberá construirse desde este documento y los fixtures. La segunda implementación recibirá las mismas autoridades congeladas, pero no consultará inicialmente el código económico ni outputs internos de la primera. Solo después de producir ledgers propios se compararán contratos. Actualmente no existe verificación independiente: `independent_cross_agent_reproduction = PENDING`.
