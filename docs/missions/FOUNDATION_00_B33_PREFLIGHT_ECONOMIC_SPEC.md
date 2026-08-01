# FOUNDATION-00 — B33 Preflight, Economic Specification and Clean Repository Bootstrap

**Proyecto:** `crypto-futures-autonomous-alpha`  
**Agente activo:** Codex  
**Tipo:** primera misión fundacional  
**Resultado permitido:** `PASS` o `BLOCKED`  
**Investigación de alpha nueva:** prohibida durante esta misión  
**Replay completo:** fuera de alcance  
**Verificación cruzada con un segundo agente:** pendiente hasta autorización humana posterior

---

## 1. Rutas y repositorios vinculantes

### Repositorio nuevo

Ruta local prevista:

`C:\Users\israe\Desktop\crypto-futures-autonomous-alpha`

Remoto autorizado:

`https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha.git`

El repositorio GitHub ya existe, es privado y está vacío.

### Bóveda central de Obsidian

`C:\Users\israe\Desktop\Trading`

### Exportación autorizada del laboratorio legado

`C:\Users\israe\Desktop\Trading\artifacts\legacy_final_export`

Contenido esperado:

- `LEGACY_MANIFEST.json`
- `DATA_POINTERS.json`
- `KNOWN_ECONOMIC_FAILURES.md`
- `RUNTIME_CONTRACTS.json`
- `B33_FROZEN_BUNDLE`

### Nota focal del legado en Obsidian

`C:\Users\israe\Desktop\Trading\01_KNOWLEDGE\PROJECTS\crypto-futures-quant-lab\LEGACY_FINAL_STATE.md`

### Archivo de runtime heredado retirado

`C:\Users\israe\Documents\Trading_Runtime_Startup_Archive`

No restaurar, ejecutar ni reactivar automáticamente ningún archivo de esa ubicación.

---

## 2. Propósito de la misión

Crear y verificar un repositorio nuevo, limpio y físicamente independiente; comprobar la recuperabilidad legítima de los 12 candidatos congelados de B33; definir una especificación económica inicial suficientemente precisa; y diseñar fixtures manuales prioritarios para una fase posterior de dual replay.

La misión debe responder:

> ¿Existe evidencia suficiente para construir un replay causal nuevo y reproducir B33 sin copiar el replay defectuoso, inventar reglas, realizar retuning, contaminar datos sellados o heredar complejidad innecesaria?

Esta misión no debe determinar todavía si B33 es rentable.

---

## 3. Objetivo económico del proyecto

El proyecto busca construir un bot cuantitativo de futuros cripto que pueda convertirse en:

- rentable neto después de fees, spread, slippage, impacto y funding;
- robusto;
- autónomo;
- operativo 24/7;
- controlado en drawdown, Expected Shortfall y riesgo de ruina;
- estable por periodo, símbolo y régimen;
- ejecutable;
- verificable;
- comercializable.

La prioridad inicial del producto es:

- trading intradía;
- horizonte aproximado de 2 a 8 horas;
- atención central alrededor de 4 horas;
- cierre dentro del mismo día;
- sin posiciones overnight por defecto;
- decisiones `LONG`, `SHORT` y `FLAT`;
- baja o moderada frecuencia;
- no HFT.

En fases futuras Codex podrá demostrar que otro horizonte ofrece una ventaja económica superior. No debe cambiarse la prioridad por conveniencia técnica ni perseguir scalping, HFT o swing sin evidencia.

---

## 4. Principio rector

**Máxima libertad intelectual, mínima burocracia y máxima exigencia económica.**

Codex tiene autonomía intelectual y operativa máxima dentro del alcance de esta misión.

Puede:

- cuestionar supuestos;
- proponer una forma mejor de cumplir el objetivo;
- simplificar la estructura;
- eliminar trabajo innecesario;
- crear herramientas mínimas de inspección;
- identificar contradicciones no previstas;
- añadir fixtures cuando detecten un defecto económico real;
- detenerse con `BLOCKED` cuando continuar exigiría inventar información;
- tomar decisiones menores sin pedir autorización humana;
- ejecutar el flujo Git completo permitido;
- discrepar con instrucciones técnicas que produzcan una solución inferior, dejando evidencia clara.

La misión define objetivos, límites y evidencia exigida. No obliga a una implementación mecánica.

La autonomía no permite:

- abrir CONFIRMATION;
- retuning retrospectivo;
- ocultar resultados negativos;
- modificar candidatos B33;
- copiar el replay legado;
- inventar fills o semánticas;
- usar leverage para rescatar expectativa negativa;
- activar Demo o mainnet;
- usar credenciales;
- operar capital;
- ejecutar cambios destructivos o irreversibles;
- declarar rentabilidad sin evidencia.

---

## 5. Jerarquía de objetivos

Mantener este orden:

1. preservar la verdad económica;
2. evitar pérdida o contaminación de datos;
3. construir una base causal y reconciliable;
4. preparar la búsqueda de expectativa neta positiva;
5. controlar drawdown, Expected Shortfall y riesgo de ruina;
6. demostrar estabilidad fuera de muestra;
7. comprobar ejecución y capacidad;
8. automatizar y operar;
9. comercializar o escalar.

No priorizar por encima de esta jerarquía:

- cobertura de código;
- cantidad de modelos;
- cantidad de trials;
- cantidad de documentación;
- sofisticación matemática;
- complejidad de arquitectura;
- velocidad de ejecución;
- cantidad de archivos.

---

## 6. Estado definitivo del legado

`crypto-futures-quant-lab` está cerrado.

Cierre confirmado:

- misión: `LEGACY_FINAL_FREEZE_AND_EXPORT`
- resultado: `PASS`
- PR: `#102`
- commit: `1a687d537c4918d778fff52f0a5f574d428ab6fb`
- merge commit: `776d1054aa30bec9580a6d27c4e0774ee8d77a2c`
- tag: `legacy-final-freeze-2026-07-31`
- PR de alineación pública: `#103`
- merge de alineación: `e83672afdf3d83b5abd34ed8aaf70b2d227b9270`

Estado científico:

- `profitable_strategy_demonstrated = false`
- B27: `NO_PASS`
- B31: `NO_PASS`
- B32: `NO_PASS`
- B33: `INCONCLUSIVE_REPLAY_DEFECTS`

El legado solo puede consultarse como:

- archivo científico;
- evidencia histórica;
- referencia de datos;
- catálogo de fallos;
- reserva de contratos operativos futuros.

No modificarlo.

No continuar:

- campañas;
- estrategias;
- B34 o sucesoras;
- reparaciones extensivas;
- alpha research;
- shadow;
- Demo;
- mainnet.

---

## 7. Separación física obligatoria

Antes de crear archivos, verificar:

1. que `C:\Users\israe\Desktop\crypto-futures-autonomous-alpha` no está dentro de `C:\Users\israe\Desktop\Trading`;
2. que no pertenece al repositorio `crypto-futures-quant-lab`;
3. que ninguna carpeta superior aporta un `.git` heredado;
4. que el remoto es exactamente el repositorio nuevo;
5. que no se copiarán carpetas históricas completas;
6. que los datasets permanecerán fuera de Git;
7. que Obsidian enlazará ambos proyectos sin mezclar historiales, código o artefactos.

Si la ruta local no existe, clonarla desde el remoto autorizado.

Si existe y contiene un `.git` distinto, un remoto incorrecto o evidencia de herencia, detenerse con `BLOCKED`.

---

## 8. Alcance incluido

1. Clonar o verificar el repositorio nuevo.
2. Establecer la estructura mínima necesaria.
3. Verificar separación física y Git.
4. Inspeccionar la exportación del legado mediante allowlist.
5. Leer focalmente la nota final de Obsidian.
6. Verificar los 12 candidatos congelados de B33.
7. Inventariar dependencias.
8. Clasificar recuperabilidad.
9. identificar ambigüedades materiales.
10. definir reconstrucciones legítimas sin retuning;
11. definir la especificación económica inicial;
12. diseñar fixtures sintéticos y resultados manuales;
13. definir contratos de entrada y salida para dos replays futuros;
14. proponer las métricas y el procedimiento para congelar floors antes de SELECTION;
15. actualizar un estado compacto en Obsidian;
16. ejecutar validaciones focales;
17. realizar el flujo Git completo;
18. emitir `PASS` o `BLOCKED`.

---

## 9. Fuera de alcance

- investigación de alpha nueva;
- trials nuevos;
- entrenamiento de modelos;
- optimización;
- replay completo;
- oracle completo;
- ejecución de los 12 candidatos;
- retuning B33;
- apertura de CONFIRMATION;
- cambio de features;
- cambio de thresholds;
- cambio de símbolos;
- cambio de horizonte;
- cambio de splits;
- retirada de periodos adversos;
- relajación de costos;
- copia del replay legado;
- migración del runtime;
- integración de Binance;
- Demo;
- mainnet;
- credenciales;
- capital;
- UI;
- marketplace;
- copy trading;
- sistema multiusuario;
- misión sucesora.

---

## 10. Orden mínimo de lectura

No releer todo el legado ni toda la bóveda.

Orden:

1. esta misión;
2. estado Git y árbol superficial del repositorio nuevo;
3. `LEGACY_MANIFEST.json`;
4. `DATA_POINTERS.json`;
5. `KNOWN_ECONOMIC_FAILURES.md`;
6. `RUNTIME_CONTRACTS.json`;
7. manifests e índices de `B33_FROZEN_BUNDLE`;
8. `LEGACY_FINAL_STATE.md`;
9. solo después, archivos concretos referenciados por manifests.

Usar:

- `rg`;
- manifests;
- checksums;
- allowlists;
- búsquedas por identificador;
- lectura focal;
- scripts pequeños de inspección.

No usar subagentes por defecto.

No recorrer indiscriminadamente el repositorio legado.

---

## 11. Preflight de B33

### 11.1 Verificación por candidato

Para cada uno de los 12 candidatos, verificar cuando aplique:

- identificador;
- familia;
- configuración;
- parámetros;
- features;
- transforms;
- labels;
- thresholds;
- reglas direccionales;
- universo;
- símbolos;
- horizonte;
- frecuencia;
- ventanas;
- splits;
- seeds;
- entrada;
- salida;
- sizing;
- abstención;
- costos;
- funding;
- forced close;
- datos;
- rutas;
- checksums;
- artefactos históricos;
- hash nativo;
- identidad reconstruible.

### 11.2 Clasificación obligatoria

Cada componente debe recibir uno de estos estados:

#### `AVAILABLE`

Existe y puede verificarse mediante contenido, checksum, manifest o procedencia suficiente.

#### `RECONSTRUCTIBLE_WITHOUT_RETUNING`

Puede derivarse de manera determinista a partir de evidencia congelada sin:

- observar nuevos resultados;
- escoger alternativas;
- modificar parámetros;
- cambiar la política;
- consultar CONFIRMATION.

La reconstrucción debe documentar inputs, algoritmo y hash resultante.

#### `MISSING`

No existe evidencia suficiente para recuperarlo sin inventar información.

#### `AMBIGUOUS`

Existen varias interpretaciones materialmente posibles y la evidencia no permite escoger una sin juicio retrospectivo.

### 11.3 Materialidad

Para cada elemento `MISSING` o `AMBIGUOUS`, indicar si puede alterar:

- señal;
- timestamp;
- side;
- entrada;
- salida;
- holding;
- fill;
- notional;
- fee;
- funding;
- forced close;
- PnL;
- identidad del candidato;
- elegibilidad.

Usar:

- `NON_MATERIAL`
- `MATERIAL`
- `UNKNOWN_MATERIALITY`

Toda ambigüedad material debe bloquear la reproducción o recibir una resolución determinista y defendible.

No elegir la interpretación más rentable.

---

## 12. Artefacto principal

Crear:

`artifacts/preflight/b33_recoverability.json`

Campos mínimos:

```json
{
  "schema_version": "1.0",
  "mission": "FOUNDATION-00",
  "generated_at_utc": null,
  "legacy_export_root": null,
  "candidate_count_expected": 12,
  "candidate_count_found": 0,
  "candidates": [],
  "global_dependencies": [],
  "material_ambiguities": [],
  "allowed_reconstructions": [],
  "foundation_preflight_status": "PASS | BLOCKED",
  "blocking_reasons": []
}
```

Cada dependencia debe incluir:

- `candidate_id`;
- `element`;
- `location`;
- `status`;
- `evidence`;
- `checksum_expected`;
- `checksum_observed`;
- `ambiguity`;
- `materiality`;
- `economic_impact`;
- `reconstruction_allowed`;
- `reconstruction_method`;
- `recommended_action`.

Usar `null` cuando el dato no exista. No inventar valores.

---

## 13. Especificación económica inicial

La jerarquía de verdad será:

1. especificación económica;
2. fixtures y cálculos manuales;
3. ledger de eventos;
4. posiciones derivadas;
5. equity derivada;
6. métricas;
7. reportes.

Las métricas no tienen autoridad sobre el ledger.

### 13.1 Semántica temporal

Definir:

- timezone;
- precisión temporal;
- orden de eventos;
- apertura y cierre de barra;
- timestamp de observación;
- timestamp de disponibilidad;
- timestamp de decisión;
- emisión de orden;
- latencia;
- primer evento elegible para fill;
- prioridad de eventos con el mismo timestamp;
- funding;
- fills;
- partial fills;
- cancelaciones;
- stops;
- take profit;
- mark-to-market;
- margen;
- liquidación;
- forced close;
- cierre de split;
- cierre de sesión.

Regla obligatoria:

> Una señal no puede llenarse utilizando el mismo evento que aportó la información necesaria para generarla.

La latencia declarada debe cambiar realmente la elegibilidad temporal y el fill cuando el mercado cambie.

### 13.2 Costos sin solapamiento

Definir:

- maker fee;
- taker fee;
- spread;
- slippage;
- impacto;
- funding;
- costo de liquidación cuando aplique.

Aclarar qué componente modifica el precio de fill y cuál se registra como cargo separado.

Invariante:

> Mercado plano + round trip = pérdida exactamente igual a los costos aplicables, cobrados una sola vez.

Debe cumplirse para LONG y SHORT.

### 13.3 Órdenes y fills

Definir:

- market;
- limit;
- maker;
- taker;
- fill completo;
- partial fill;
- cancelación;
- expiración;
- orden no llenada;
- política intrabar adversa cuando el orden real sea desconocido;
- notional ejecutado.

No asumir fills favorables sin evidencia.

### 13.4 Accounting

Definir:

- signed quantity;
- average entry;
- realized PnL;
- unrealized PnL;
- fees;
- funding;
- collateral;
- margin;
- equity;
- leverage real;
- exposición;
- reducción;
- cierre;
- reversión;
- reconciliación.

La equity debe derivarse del ledger bajo tolerancias explícitas.

### 13.5 Stops, gaps y forced close

Definir:

- trigger;
- precio solicitado;
- primer precio ejecutable;
- gap;
- slippage;
- stop catastrófico;
- take profit;
- forced close por split;
- forced close por sesión;
- liquidación;
- reason codes.

Un stop con gap no se llena automáticamente al precio ideal.

### 13.6 Funding

Definir:

- timestamp;
- elegibilidad;
- notional;
- signo LONG/SHORT;
- prioridad frente a fills concurrentes;
- registro en ledger.

### 13.7 Separación de datos

Mantener estrictamente:

- `DEVELOPMENT`
- `SELECTION`
- `CONFIRMATION`

La misión debe definir el procedimiento para congelar reglas y floors antes de abrir SELECTION.

CONFIRMATION permanece sellado.

No usar datos sellados para modificar:

- features;
- thresholds;
- símbolos;
- horizontes;
- costos;
- entradas;
- salidas;
- seeds;
- hipótesis.

---

## 14. Floors de promoción

FOUNDATION-00 debe:

- definir métricas obligatorias;
- definir cómo se calcularán;
- proponer criterios y rangos justificados;
- identificar qué información falta para fijar valores definitivos;
- definir el procedimiento de congelación previo a SELECTION.

No fijar números arbitrarios sin fundamento.

Un candidato futuro no avanzará únicamente por PnL positivo. Deberá superar simultáneamente floors de:

- expectativa neta;
- profit factor;
- drawdown;
- Expected Shortfall;
- riesgo de ruina;
- estabilidad cronológica;
- estabilidad transversal;
- estabilidad por régimen;
- dependencia de mejores periodos;
- costos adversos;
- capacidad;
- reconciliación;
- ausencia de contaminación;
- ejecución defendible.

---

## 15. Contratos para replays futuros

Definir formatos compartidos, no implementación compartida.

Como mínimo:

### Market event

- `event_id`
- `timestamp`
- `available_at`
- `instrument`
- `event_type`
- campos de precio y volumen

### Decision

- `decision_id`
- `timestamp`
- `instrument`
- `action`
- `target_exposure` o cantidad
- `reason_code`
- `candidate_id`

### Order

- `order_id`
- `decision_id`
- `submitted_at`
- `eligible_at`
- `side`
- `order_type`
- `quantity`
- `limit_price`
- `reduce_only`

### Fill

- `fill_id`
- `order_id`
- `timestamp`
- `quantity`
- `price`
- `liquidity_role`
- costos

### Ledger

- `event_id`
- `timestamp`
- `instrument`
- `event_type`
- `quantity`
- `price`
- `notional`
- `fee`
- `spread_cost`
- `slippage_cost`
- `impact_cost`
- `funding`
- `realized_pnl`
- `unrealized_pnl`
- `position_quantity`
- `average_entry`
- `margin`
- `equity`
- `forced_close_reason`
- `candidate_id`
- `candidate_hash`
- `data_hash`
- `engine_version`

Definir campos de igualdad exacta y tolerancias numéricas.

---

## 16. Independencia futura entre agentes

Actualmente Codex es el único agente activo.

Codex debe preparar especificación, contratos, fixtures, supuestos y artefactos para que una segunda implementación independiente pueda realizarse posteriormente sin consultar su código económico.

Durante esta misión:

- no afirmar que existe verificación independiente entre agentes;
- no simular independencia nominal;
- registrar claramente:
  - `primary_agent = CODEX`
  - `independent_cross_agent_reproduction = PENDING`
- preservar una frontera clara entre especificación normativa e implementación futura.

Cuando el usuario notifique que Claude Code vuelve a estar disponible, el segundo agente podrá implementar desde:

- especificación congelada;
- fixtures;
- resultados manuales;
- inputs;
- contratos.

No deberá consultar inicialmente el código económico de Codex.

---

## 17. Fixtures manuales prioritarios

Esta misión diseña fixtures y resultados esperados. No implementa el replay completo.

Cada fixture debe incluir:

- propósito;
- inputs;
- secuencia temporal;
- supuestos;
- órdenes esperadas;
- fills esperados;
- ledger esperado;
- posición esperada;
- equity esperada;
- cálculo manual;
- tolerancia;
- defecto detectado.

Fixtures mínimos:

1. LONG round trip en mercado plano.
2. SHORT round trip en mercado plano.
3. Maker round trip.
4. Taker round trip.
5. Fees diferentes en entrada y salida.
6. Spread sin doble conteo.
7. Slippage sin doble conteo.
8. Impacto dependiente de notional.
9. Latencia mínima causal.
10. Mayor latencia que produce otro fill.
11. Señal al cierre que no llena en ese cierre.
12. Orden límite no llenada.
13. Partial fill.
14. Partial fill seguido de cancelación.
15. Funding antes de abrir.
16. Funding después de abrir.
17. Funding LONG.
18. Funding SHORT.
19. Stop sin gap.
20. Stop con gap adverso.
21. Take profit.
22. Stop y take profit posibles en la misma barra con regla adversa.
23. Forced close de split.
24. Orden impedida por frontera de split.
25. Liquidación.
26. Dos posiciones simultáneas.
27. Reversión.
28. Fees sobre notional ejecutado.
29. Reconciliación de cartera.
30. Equity derivada exactamente del ledger.

Añadir otros solo si previenen un defecto económico real.

Ubicación sugerida:

- `fixtures/economic/manifest.json`
- `fixtures/economic/<fixture_id>.json`

No crear un documento narrativo por fixture.

---

## 18. Estructura mínima permitida

Crear solo lo necesario:

```text
README.md
EXPERIMENT_PROTOCOL.md
DECISIONS.md
DATA_CATALOG.json
docs/missions/FOUNDATION_00_B33_PREFLIGHT_ECONOMIC_SPEC.md
experiment_registry/registry.jsonl
artifacts/preflight/b33_recoverability.json
fixtures/economic/
```

No crear arquitectura de producción.

No crear código de replay.

No copiar datasets.

No crear validadores documentales.

---

## 19. Obsidian

Crear o actualizar:

`C:\Users\israe\Desktop\Trading\01_KNOWLEDGE\PROJECTS\crypto-futures-autonomous-alpha\PROJECT_STATE.md`

Debe responder de forma compacta:

- qué se intentó;
- qué se demostró;
- qué se refutó;
- qué cambió;
- qué permanece incierto;
- qué artefactos son autoritativos;
- cuál es el bloqueo económico actual;
- qué no debe repetirse;
- cuál es el punto de entrada para reanudar.

Debe enlazar al repositorio nuevo mediante ruta explícita.

No duplicar:

- código;
- JSON;
- manifests;
- fixtures;
- logs;
- misión completa.

---

## 20. Presupuesto de complejidad

Toda pieza nueva debe responder al menos una pregunta:

- ¿reduce incertidumbre económica?
- ¿evita contaminación?
- ¿mejora reconciliación?
- ¿protege capital?
- ¿permite probar una hipótesis?
- ¿acerca un candidato a operación?

Si no cumple ninguna, no construirla.

Preferir:

- núcleo pequeño;
- contratos explícitos;
- componentes reemplazables;
- artefactos estructurados;
- pruebas focales;
- implementación mínima suficiente.

---

## 21. Seguridad local

Estado confirmado antes de esta misión:

- no hay GitHub Actions runners activos;
- no hay servicios de runners;
- no hay procesos de trading heredados;
- no hay tareas programadas del proyecto;
- no existe collector, shadow o runtime legado iniciándose con Windows;
- los antiguos archivos B21 fueron retirados de Startup.

No reactivar:

`C:\Users\israe\Documents\Trading_Runtime_Startup_Archive`

No instalar persistencia, servicios, tareas o autoarranque.

---

## 22. Validaciones focales

Antes del commit:

1. confirmar separación física;
2. confirmar remoto exacto;
3. validar todos los JSON;
4. confirmar 12 candidatos o registrar bloqueo;
5. verificar checksums disponibles;
6. verificar clasificación de cada dependencia;
7. revisar ambigüedades materiales;
8. verificar resultados esperados de fixtures;
9. confirmar que no se copió replay;
10. confirmar que no se añadieron datasets grandes;
11. revisar secretos;
12. confirmar que el legado no fue modificado;
13. revisar diff completo;
14. confirmar que CONFIRMATION no fue abierto;
15. confirmar que no se inició ninguna operación.

No crear una suite extensa para documentación.

---

## 23. Resultado permitido

### `PASS`

Solo cuando:

- el repositorio está correctamente aislado;
- el remoto es correcto;
- se localizaron los 12 candidatos;
- todas las dependencias materiales son `AVAILABLE` o `RECONSTRUCTIBLE_WITHOUT_RETUNING`;
- las reconstrucciones son deterministas;
- no se necesita retuning;
- la especificación es suficiente para implementaciones futuras independientes;
- los fixtures cubren los fallos centrales;
- los contratos están definidos;
- no existen bloqueos materiales.

`PASS` no afirma rentabilidad ni autoriza alpha research automáticamente.

### `BLOCKED`

Cuando:

- falta un candidato;
- falta una dependencia material;
- existe ambigüedad material irresoluble;
- no se pueden verificar datos;
- una reconstrucción exigiría escoger variantes;
- cambiaría la identidad del candidato;
- no puede congelarse la especificación;
- la ruta o el remoto no son seguros;
- continuar requeriría inspección indiscriminada o invención.

No usar `NO_PASS` en FOUNDATION-00.

---

## 24. Stop-loss

Detener con `BLOCKED` si:

- continuar requiere releer todo el legado;
- solo pueden recuperarse elementos mediante suposiciones;
- sería necesario observar resultados para escoger semántica;
- aparecen versiones incompatibles;
- no puede identificarse el dataset congelado;
- la tarea deriva hacia replay completo;
- comienza a generarse infraestructura o documentación sin valor económico.

No iniciar una misión sucesora.

---

## 25. Flujo Git

Rama:

`foundation/f00-b33-preflight-economic-spec`

Codex debe encargarse de:

1. verificar o clonar el repositorio;
2. registrar HEAD, remoto y status inicial;
3. crear la rama;
4. realizar cambios;
5. ejecutar validaciones;
6. revisar diff;
7. hacer commits;
8. push;
9. crear PR hacia `main`;
10. revisar checks;
11. hacer merge solo si el estado es `PASS` y no existen defectos críticos;
12. sincronizar `main`;
13. eliminar la rama temporal local y remota;
14. dejar working tree limpio.

Si el resultado es `BLOCKED`:

- preservar evidencia útil en rama y PR;
- no hacer merge automático;
- reportar la acción humana necesaria.

No crear tag.

Prohibido:

- `git clean`;
- `git reset --hard`;
- force push;
- rebase destructivo;
- reescritura de historial;
- borrado de ramas históricas;
- pérdida de evidencia.

---

## 26. Definición de éxito de FOUNDATION-00

La misión no tiene éxito por crear muchos archivos.

Debe terminar con:

- repositorio correctamente aislado;
- estructura mínima;
- remoto verificado;
- Obsidian conectado como memoria externa;
- legado accesible solo por referencias;
- preflight completo de B33;
- inventario exacto;
- especificación económica inicial;
- fixtures manuales prioritarios;
- contratos para replays futuros;
- procedimiento de floors;
- ningún trial nuevo;
- ningún replay copiado;
- ningún dato sellado abierto;
- ninguna operación iniciada;
- ningún runtime reactivado.

---

## 27. Reporte final

Entregar un reporte breve con:

- veredicto: `PASS` o `BLOCKED`;
- ruta;
- remoto;
- rama;
- HEAD;
- PR;
- merge;
- working tree;
- candidatos esperados y encontrados;
- resumen de estados;
- ambigüedades materiales;
- reconstrucciones permitidas;
- checksums;
- especificación;
- fixtures;
- contratos;
- artefactos;
- estado de Obsidian;
- archivos creados o modificados;
- validaciones;
- riesgos;
- condiciones para continuar;
- confirmación de que no se inició alpha research;
- `independent_cross_agent_reproduction = PENDING`.

No prometer rentabilidad.

No presentar resultados provisionales como definitivos.

No crear ni ejecutar una misión sucesora.

---

## 28. Estado canónico final

Al terminar, actualizar el estado compacto para responder:

- qué se intentó;
- qué se demostró;
- qué se refutó;
- qué cambió;
- qué permanece incierto;
- qué artefactos son autoritativos;
- cuál es el siguiente bloqueo económico;
- qué no debe repetirse.

La siguiente decisión corresponde al usuario.
