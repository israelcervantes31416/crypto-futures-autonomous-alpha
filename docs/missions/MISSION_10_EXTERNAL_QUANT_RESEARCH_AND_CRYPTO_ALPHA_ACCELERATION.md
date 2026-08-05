---
id: MISSION-10
name: External Quant Research Synthesis and Crypto Alpha Acceleration
status: ACTIVE
issued_by: USER
issued_at: 2026-08-05
project: crypto-futures-autonomous-alpha
canonical_root: C:\Users\israe\Desktop\crypto-futures-autonomous-alpha
canonical_vault_id: d9259a688e9cf941
extends:
  - MISSION-09
preserves:
  - causal_integrity
  - sealed_splits
  - human_gates
  - negative_results
  - prospective_evidence
  - economic_first
sources:
  - https://github.com/LechGrzelak/Computational-Finance-Course.git
  - https://github.com/wilsonfreitas/awesome-quant.git
  - https://github.com/stefan-jansen/machine-learning-for-trading.git
  - https://github.com/cantaro86/Financial-Models-Numerical-Methods.git
---

# MISSION-10 — ESTUDIO EXTERNO, EXPANSIÓN CUANTITATIVA Y ACELERACIÓN DE ALPHA CRIPTO

## 0. Mandato directo del usuario

Esta misión ordena estudiar en profundidad cuatro repositorios externos de finanzas cuantitativas, aprendizaje automático y métodos numéricos para extraer únicamente aquello que pueda mejorar de forma material la construcción del mejor bot posible de futuros cripto, principalmente en Binance.

Los repositorios externos no son autoridades canónicas, no constituyen verdad absoluta y no prueban rentabilidad. Claude Code y Codex deben cuestionar, verificar, adaptar, refutar o declinar cualquier contenido cuando:

- no sea causal;
- esté orientado a pricing y no a predicción;
- trabaje bajo una medida probabilística inadecuada;
- ignore costes o ejecución;
- dependa de acciones, Forex u opciones sin transferencia económica defendible;
- introduzca leakage, survivorship o selección retrospectiva;
- sea incompatible con futuros cripto;
- tenga una licencia incompatible;
- sea inferior a lo ya construido;
- produzca complejidad sin valor incremental;
- desvíe tiempo de la búsqueda de alpha neto.

El objetivo no es aprender por aprender, completar cursos, reproducir notebooks ni migrar el proyecto. El objetivo es ampliar el horizonte intelectual de los agentes y convertir conocimiento externo útil en:

- hipótesis económicas nuevas;
- mejores labels;
- mejores probabilidades;
- mejores estados de mercado;
- mejores modelos;
- mejores decisiones de holding, salida y sizing;
- mejores simulaciones de costes, saltos y liquidación;
- mejores herramientas de validación;
- nuevas oportunidades cripto operables.

MISSION-10 es **economic-first**, no academic-first ni architecture-first.

---

## 1. Objetivo económico vinculante

El objetivo final continúa siendo construir un bot autónomo de futuros cripto rentable, principalmente en Binance, que pueda operar long y short en minutos, horas o días y aprovechar movimientos grandes de precio, volatilidad, liquidez, funding, basis, open interest, order flow, squeezes, cascadas, breakouts, tendencias, reversión y cambios de régimen.

### 1.1 Cada minuto es una oportunidad

Cada minuto debe tratarse como una oportunidad para:

- observar;
- actualizar estados;
- recalcular probabilidades;
- revisar oportunidades existentes;
- detectar oportunidades nuevas;
- entrar, mantener, reducir, salir o permanecer `FLAT`.

Esto no significa que deba abrirse una operación cada minuto. Significa que el sistema no debe depender exclusivamente de una señal diaria, semanal, de warmups excesivos o de esperar días para volver a evaluar el mercado.

El sistema final debe incluir capacidad de reacción intradía y al menos una ruta que evalúe información a frecuencia de 1m, 5m o 15m cuando los datos, los costes y la liquidez lo permitan.

No se debe fabricar frecuencia mediante señales débiles. La oportunidad debe ser netamente favorable.

### 1.2 Floor por oportunidad agresiva

Toda oportunidad agresiva promovida por el motor principal debe tener:

- target económico base de al menos **+10% neto sobre el margen asignado**;
- costes completos descontados;
- expectativa matemática neta positiva;
- probabilidad calibrada suficiente de alcanzar el target antes del stop o invalidación;
- pérdida potencial y cola adversa cuantificadas;
- riesgo de ruina controlado;
- liquidez y capacidad suficientes;
- leverage defendible por el mecanismo, no por el deseo de alcanzar el floor.

El +10% es un objetivo potencial mínimo por señal aceptada, no una garantía de resultado realizado. Habrá stops, cierres parciales, invalidaciones y pérdidas. El sistema debe reportar por separado:

1. target neto sobre margen;
2. retorno realizado sobre margen;
3. expectativa neta por trade;
4. distribución completa;
5. mediana;
6. hit rate del target de +10%;
7. payoff;
8. profit factor;
9. MAE/MFE;
10. drawdown;
11. Expected Shortfall;
12. riesgo de ruina.

Coberturas, cierres, reducción de riesgo, reconciliación y sleeves defensivos pueden estar exentos, pero no cuentan como cumplimiento del motor agresivo.

### 1.3 Objetivo anual

El usuario establece una ambición económica de al menos **1,000% anual sobre la inversión inicial** para el sistema completo.

El agente debe buscar deliberadamente arquitecturas con capacidad económica para crecimiento compuesto extraordinario y no convertir estrategias estructuralmente limitadas a retornos conservadores en el centro del proyecto.

Sin embargo:

- no se garantiza 1,000%;
- no se declara alcanzado mediante backtest aislado;
- no se permite multiplicar leverage para maquillar un edge débil;
- no se permite relajar validación, costes o riesgo;
- no se permite seleccionar retrospectivamente;
- no se permite ocultar el riesgo de ruina;
- no se puede afirmar cumplimiento sin evidencia causal, costed, estable y después prospectiva.

El 1,000% anual funciona como frontera económica que guía la búsqueda, no como permiso para fabricar resultados.

### 1.4 Apalancamiento

El sistema puede utilizar apalancamiento para amplificar alpha validado.

El leverage debe depender de:

- probabilidad calibrada;
- target y stop;
- payoff;
- incertidumbre;
- volatilidad y salto;
- profundidad y spread;
- slippage esperado y adverso;
- correlación;
- concentración;
- liquidación;
- pérdida beyond-stop;
- estado del portafolio;
- riesgo de ruina.

Debe probarse explícitamente si una oportunidad capaz de capturar un movimiento subyacente de aproximadamente 2% puede generar alrededor de 10% sobre margen con 5× después de costes, y qué pérdida produce el escenario adverso equivalente.

El leverage nunca sustituye alpha.

---

## 2. Fuentes obligatorias

### 2.1 Computational Finance Course

Fuente:

`https://github.com/LechGrzelak/Computational-Finance-Course.git`

Auditar de forma focal:

- procesos de salto;
- Poisson y Merton;
- affine jump diffusion;
- volatilidad estocástica;
- Heston y CIR;
- Monte Carlo;
- implied volatility;
- Bates;
- hedging bajo saltos;
- pathwise sensitivities;
- derivados path-dependent cuando aporten labels o stopping.

Preguntas prioritarias:

- ¿Puede mejorar el modelado de cascadas, squeezes o jump risk?
- ¿Puede mejorar target-before-stop?
- ¿Puede medir pérdida beyond-stop?
- ¿Puede mejorar leverage y riesgo de liquidación?
- ¿Puede aportar intensidad de salto condicionada al estado?
- ¿Puede utilizarse como simulador de escenarios, no como predictor direccional?
- ¿Qué conceptos deben extenderse hacia Hawkes, marked point processes o jump clustering?

No asumir que un modelo de pricing bajo `Q` produce probabilidades reales bajo `P`.

### 2.2 Awesome Quant

Fuente:

`https://github.com/wilsonfreitas/awesome-quant.git`

Tratarlo únicamente como radar de descubrimiento.

No auditar todos sus enlaces. Buscar candidatos solo para cuellos concretos del proyecto, especialmente:

- purged temporal validation;
- CPCV, PBO y DSR;
- survivorship y point-in-time universe;
- microestructura;
- order book;
- event-driven trading;
- Binance/perpetual futures;
- execution simulation;
- margin y liquidación;
- transaction-cost analysis;
- dynamic portfolio risk;
- time-series storage;
- online learning;
- drift;
- calibrated probability;
- first-passage;
- volatility and jump modeling.

Para cada candidato:

- abrir el repositorio primario;
- verificar mantenimiento;
- verificar licencia;
- verificar tests;
- verificar claims;
- verificar compatibilidad;
- comparar con lo que ya existe;
- adoptar, adaptar o descartar.

Aparecer en una lista “awesome” no constituye validación.

### 2.3 Machine Learning for Trading

Fuente:

`https://github.com/stefan-jansen/machine-learning-for-trading.git`

Es la fuente de mayor prioridad inmediata.

Auditar de forma focal:

- definición de la tarea de aprendizaje;
- event-based sampling;
- triple barriers;
- first-passage;
- target-before-stop;
- MFE/MAE;
- temporal splits;
- purging y embargo;
- leakage controls;
- múltiples pruebas;
- modelos lineales;
- gradient boosting;
- LightGBM;
- XGBoost;
- CatBoost;
- learning-to-rank;
- calibración;
- reliability;
- conformal prediction;
- uncertainty;
- modelos temporales;
- TCN;
- PatchTST;
- iTransformer;
- TFT;
- Mamba;
- causal ML;
- costes;
- sizing;
- risk management;
- strategy synthesis;
- live monitoring;
- drift;
- champion/challenger;
- caso de futuros perpetuos cripto.

Prioridad práctica:

1. labels;
2. calibración;
3. modelos tabulares fuertes;
4. incertidumbre;
5. costes y sizing;
6. modelos temporales solo si agregan información;
7. modelos más complejos solo con evidencia incremental.

No migrar el proyecto a las librerías del repositorio ni reproducir sus capítulos completos.

### 2.4 Financial Models and Numerical Methods

Fuente:

`https://github.com/cantaro86/Financial-Models-Numerical-Methods.git`

Auditar de forma focal:

- Kalman filter;
- dynamic regression;
- dynamic AR(1);
- volatility tracking;
- GARCH;
- Ornstein–Uhlenbeck;
- hitting times;
- Merton;
- Variance Gamma;
- Normal Inverse Gaussian;
- Heston;
- Lévy processes;
- transaction-cost control;
- American options como optimal stopping;
- Longstaff–Schwartz;
- Monte Carlo.

Preguntas prioritarias:

- ¿Puede reemplazar thresholds rígidos por estados dinámicos?
- ¿Puede modelar tendencia, reversión y volatilidad latentes?
- ¿Puede estimar duración?
- ¿Puede mejorar holding y salida?
- ¿Puede estimar target-before-stop?
- ¿Puede representar colas y jump-to-liquidation?
- ¿Puede mejorar sizing y leverage?
- ¿Puede aportar no-trade bands o hysteresis dinámicos?

El repositorio utiliza AGPL-3.0. No copiar, enlazar ni incorporar código AGPL al núcleo privado del proyecto. Estudiar conceptos y realizar implementaciones independientes cuando tengan valor.

---

## 3. Principio de escepticismo activo

El agente debe tratar cada idea externa como una hipótesis adversarial.

Para cada concepto o implementación, preguntar:

1. ¿Cuál es el mecanismo económico?
2. ¿Qué variable predice?
3. ¿En qué horizonte?
4. ¿Bajo qué medida probabilística?
5. ¿Es causal?
6. ¿Es point-in-time?
7. ¿Sobrevive costes?
8. ¿Es compatible con Binance futures?
9. ¿Requiere datos que no tenemos?
10. ¿Tiene suficiente muestra?
11. ¿Agrega información frente al control?
12. ¿Mejora PnL, calibración, riesgo o ejecución?
13. ¿Es estable?
14. ¿Es escalable?
15. ¿Su licencia permite usarlo?
16. ¿Es más simple reimplementarlo?
17. ¿Vale el tiempo que consume?
18. ¿Eleva el techo económico o solo la sofisticación estética?

Una idea puede clasificarse como:

- `ADOPT`;
- `ADAPT`;
- `REIMPLEMENT`;
- `REFERENCE_ONLY`;
- `DEFER`;
- `REJECT`.

El rechazo fundamentado es un resultado válido.

---

## 4. Protocolo de estudio

### 4.1 Adquisición externa

Los repositorios pueden clonarse en un directorio temporal o externo al repositorio canónico.

No:

- vendorizar;
- copiar repositorios completos;
- incluir `.git`;
- introducir datasets ajenos;
- instalar dependencias masivamente;
- modificar el entorno principal sin necesidad;
- ejecutar código no inspeccionado con secretos presentes.

Registrar:

- URL;
- commit SHA auditado;
- fecha;
- licencia;
- partes estudiadas;
- procedencia de ideas adaptadas.

### 4.2 Lectura progresiva

No leer todos los archivos de forma indiscriminada.

Empezar por:

- README;
- licencia;
- estructura;
- capítulos o notebooks prioritarios;
- tests;
- código focal;
- issues relevantes;
- documentación de limitaciones.

Usar búsqueda por conceptos antes de abrir carpetas completas.

### 4.3 Seguridad de ejecución

Antes de ejecutar código externo:

- inspeccionar scripts;
- verificar que no usan credenciales;
- verificar network calls;
- verificar paths destructivos;
- usar entorno aislado cuando proceda;
- no suministrar secretos;
- no ejecutar órdenes;
- no conectar mainnet;
- no publicar datos privados.

---

## 5. Entregable de síntesis

Crear un registro compacto, no una enciclopedia.

Debe contener como mínimo, para cada fuente:

- propósito;
- commit auditado;
- licencia;
- módulos/notebooks relevantes;
- conceptos útiles;
- límites;
- riesgos;
- transferibilidad a cripto;
- valor económico esperado;
- decisión;
- hipótesis que desbloquea;
- implementación propuesta;
- evidencia requerida.

Crear una matriz de oportunidades con campos como:

| Campo | Contenido |
|---|---|
| source | repositorio y archivo |
| concept | concepto |
| bottleneck | cuello actual |
| crypto mechanism | mecanismo cripto |
| expected value | alto/medio/bajo |
| effort | bajo/medio/alto |
| evidence | qué lo promovería |
| license | licencia |
| decision | adoptar/adaptar/etc. |
| lineage | lineage asociada |

La documentación debe vivir en páginas focales y artefactos, no inflar `PROJECT_STATE.md`.

---

## 6. Conversión a investigación económica

La misión no termina con el estudio.

El agente debe elegir autónomamente los conceptos con mayor valor esperado y convertirlos en vertical slices mínimos:

`fuente externa → hipótesis económica → implementación independiente → contrato predeclarado → test causal → costes → riesgo → verdict`

### 6.1 Prioridades sugeridas, no obligatorias

#### Ruta A — Probabilidad calibrada

- target-before-stop;
- triple barrier;
- event sampling;
- logistic baseline;
- LightGBM/CatBoost;
- calibración out-of-fold;
- conformal lower bound;
- expected utility;
- floor de +10%.

#### Ruta B — Estados dinámicos

- Kalman;
- dynamic AR;
- volatility tracking;
- change point;
- continuation vs reversion;
- incertidumbre del estado.

#### Ruta C — Saltos y colas

- jump intensity;
- Hawkes o marked events;
- Merton/VG/NIG como stress;
- jump-through-stop;
- slippage condicionado al evento;
- liquidation risk.

#### Ruta D — Holding y salida

- hitting times;
- first passage;
- optimal stopping;
- dynamic target;
- trailing condicionado;
- invalidación económica.

#### Ruta E — Microestructura

Desde Awesome Quant, solo cuando exista un candidato sólido:

- order book imbalance;
- microprice;
- CVD;
- depth;
- spread;
- queue/fill probability;
- liquidation flow;
- event-time models.

Estas rutas son opciones. El agente puede encontrar una mejor.

### 6.2 No sobrearquitectura

No construir primero:

- una plataforma universal;
- un feature store completo;
- un model registry general;
- un router para mecanismos inexistentes;
- múltiples modelos profundos;
- migraciones de framework.

Cada componente nuevo debe desbloquear un experimento o una capacidad operativa concreta dentro del mismo ciclo.

---

## 7. Diseño de experimentos

Antes de cada campaña material, congelar:

- hipótesis;
- mecanismo;
- datos;
- universo;
- frecuencia;
- horizonte;
- label;
- feature set;
- modelos;
- search space;
- costes;
- control;
- criterios de promoción;
- criterios de cierre;
- multiple-testing accounting;
- siguiente acción por verdict.

No ajustar después de ver resultados salvo que se cree una nueva lineage con nuevo contrato.

Usar, cuando proceda:

- temporal holdout;
- purging;
- embargo;
- walk-forward;
- multiple origins;
- ablations;
- placebo;
- sign inversion;
- random matched events;
- DSR;
- PBO;
- Reality Check;
- cost stress;
- liquidity stress;
- jump stress;
- regime stability;
- symbol concentration;
- capacity;
- risk of ruin.

No abrir splits sellados sin gate humano.

---

## 8. Frecuencia y oportunidad

El agente debe estudiar si el sistema puede elevar simultáneamente:

- calidad de señal;
- magnitud;
- frecuencia de oportunidad;
- independencia de apuestas.

No confundir más barras con más evidencia.

Medir:

- oportunidades por día;
- trades por día;
- días sin señal;
- tiempo entre señales;
- duración;
- solapamiento;
- correlación;
- coste por frecuencia;
- capacidad;
- missed opportunities;
- false positives.

El bot no debe quedar limitado a esperar semanas para una oportunidad. Si un mecanismo es escaso, puede mantenerse como sleeve, pero la arquitectura completa debe buscar otros sleeves de mayor frecuencia.

La ausencia de edge implica `FLAT`, no una entrada forzada.

---

## 9. Criterios económicos de promoción

Una adaptación externa solo se promueve si:

- resuelve un cuello real;
- supera el control;
- es causal;
- es neta de costes;
- sobrevive stress;
- mantiene estabilidad;
- no depende de un periodo o símbolo;
- tiene suficiente oportunidad;
- tiene calibración adecuada cuando usa probabilidades;
- respeta el floor de +10% neto potencial sobre margen;
- tiene riesgo de ruina aceptable;
- puede integrarse al runtime;
- tiene valor incremental frente a sleeves existentes.

Un concepto puede ser útil para riesgo aunque no genere alpha. Debe clasificarse correctamente y no presentarse como estrategia.

---

## 10. Integración con el proyecto

Actualizar solo lo necesario:

- misión activa;
- `PROJECT_STATE.md`;
- `DECISIONS.md`;
- `log.md`;
- páginas focales de conocimiento externo;
- bibliografía/procedencia;
- data catalog si se adquieren datos;
- artifacts de experimentos;
- tests;
- lint.

No duplicar contenido dinámico en `AGENTS.md` o `CLAUDE.md`.

Codex y Claude Code deben poder recuperar:

- qué fuentes se estudiaron;
- qué commit;
- qué se adoptó;
- qué se rechazó;
- por qué;
- qué código fue reimplementado;
- qué licencia aplica;
- qué experimentos siguen activos.

---

## 11. Autoridad y libertad

Claude Code y Codex conservan libertad total sobre DEVELOPMENT reversible.

Pueden:

- cuestionar la misión;
- elegir el orden;
- rechazar ideas;
- estudiar fuentes adicionales descubiertas;
- abandonar líneas;
- cambiar modelos;
- crear lineages;
- adquirir datos públicos;
- construir herramientas;
- usar métodos simples o avanzados;
- reemplazar arquitecturas;
- elegir la siguiente acción de mayor valor esperado.

No deben:

- tomar repositorios externos como autoridad;
- copiar sin verificar;
- convertir la misión en un curso;
- esperar otra instrucción después de un resultado negativo;
- regresar por decisiones reversibles menores.

---

## 12. Gates humanos

Requieren autorización humana explícita:

- abrir splits sellados;
- mainnet;
- capital real;
- nuevas credenciales;
- publicación del repositorio;
- incorporar código con licencia problemática al núcleo;
- acciones irreversibles;
- riesgo financiero real.

Demo y shadow continúan bajo los gates canónicos vigentes.

---

## 13. Git

El agente realiza:

1. verificar estado y rama canónica;
2. preservar trabajo existente;
3. crear rama neutral si procede;
4. registrar la misión;
5. commits por contratos, resultados y retractaciones;
6. pruebas;
7. lint;
8. secret scan;
9. push;
10. PR;
11. merge cuando esté autorizado y limpio;
12. estado durable.

No hacer commit de clones externos, caches, datasets masivos, entornos o notebooks ejecutados voluminosos.

---

## 14. Entregables mínimos

MISSION-10 debe producir:

1. auditoría focal de los cuatro repositorios;
2. commit SHA y licencia de cada fuente;
3. matriz `ADOPT/ADAPT/REIMPLEMENT/REFERENCE_ONLY/DEFER/REJECT`;
4. síntesis de conocimiento útil;
5. lista de claims rechazados o no transferibles;
6. al menos tres hipótesis económicas nuevas o mejoradas;
7. selección autónoma de la hipótesis de mayor valor;
8. al menos una vertical slice implementada y evaluada;
9. comparación contra controles;
10. costes y riesgo completos;
11. verdict reproducible;
12. procedencia durable;
13. documentación compacta;
14. tests y lint;
15. Git completo;
16. continuación autónoma después del primer verdict.

No es obligatorio adoptar contenido de los cuatro repositorios. Sí es obligatorio estudiar seriamente y justificar las decisiones.

---

## 15. Condiciones de retorno

No volver por:

- lectura terminada;
- lista de ideas;
- clonación;
- instalación;
- resultados preliminares;
- decisión de modelo;
- rechazo de una fuente;
- experimento negativo;
- necesidad de elegir entre rutas reversibles.

Volver solo ante:

- salto económico material;
- nueva lineage que cambie el techo;
- evidencia prospectiva relevante;
- descubrimiento externo que obligue a cambiar el paradigma;
- riesgo crítico;
- licencia que requiera decisión humana;
- canary;
- split sellado;
- mainnet;
- capital real;
- otro gate humano auténtico.

---

## 16. Definición de PASS

MISSION-10 es `PASS` cuando:

- los cuatro repositorios fueron auditados con escepticismo;
- las licencias y commits quedaron registrados;
- se separó pricing de predicción;
- se separó P de Q;
- se rechazó contenido no transferible;
- al menos una idea de alto valor se convirtió en experimento económico;
- el experimento fue causal, costed y falsificable;
- se preservaron resultados negativos;
- la documentación quedó disponible para Claude Code y Codex;
- Git, tests, lint y seguridad quedaron completos;
- el agente continuó hacia la siguiente acción de mayor valor esperado.

No es `PASS` por escribir un informe o reproducir notebooks.

---

## 17. Principio rector

> Estudiar ampliamente, creer poco, probar rápido, medir honestamente y conservar únicamente lo que eleve la probabilidad de construir un bot cripto extraordinariamente rentable sin destruir el capital.

Los repositorios externos expanden el espacio de ideas.

La evidencia del proyecto decide qué sobrevive.
