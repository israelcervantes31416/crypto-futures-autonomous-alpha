# CLAUDE.md — contrato permanente de Claude Code

`ARCHIVED_ENGINEERING_AND_ECONOMIC_PRECURSOR`. Lee `PROJECT_STATE.md` y después
`index.md`. Las misiones históricas son procedencia, no instrucciones activas.

## Gate global de prior art

Antes de cualquier mantenimiento, propuesta de reactivación o implementación:

1. Lee `C:/Users/israe/Desktop/Trading/00_HOME.md` y
   `C:/Users/israe/Desktop/Trading/Global/00_MASTER_INDEX.md`.
2. Busca Alpha Map, Negative Knowledge, Open Hypotheses, Underused Assets, Data
   Assets, Capability Registry y Experiment Registry.
3. Sigue sólo los enlaces relevantes a Wikis locales; verifica decisiones materiales
   contra artefactos/código primarios y busca implementación existente en los cuatro repos.
4. Registra `PREWORK`: conocimiento, fallos, código, datos y tests reutilizados,
   incertidumbre abierta y por qué cualquier trabajo nuevo sería necesario.

Nada puede llamarse nuevo ni implementarse hasta cerrar este gate. Este repositorio
sigue archivado: el gate no autoriza investigación, runtime, Demo ni holdouts aquí.

> **Este contrato no conserva snapshots científicos u operativos. La única autoridad del
> estado vigente es `PROJECT_STATE.md`.** Si algo aquí parece describir un candidato, una
> métrica, un saldo, un hash operativo, una rama, un PR o un permiso de cuenta, está mal
> escrito: bórralo de aquí y déjalo sólo en `PROJECT_STATE.md`.

## 1. Mandato económico

- El único objetivo es un sistema autónomo de futuros cripto de Binance **netamente
  rentable**, robusto, escalable y operable, con expectativa neta positiva después de
  costes y riesgo de ruina controlado.
- Documentación, wiki, backtests, runtime e infraestructura son **medios**. No son el
  objetivo y no lo sustituyen. Evita trabajo que sólo aumente documentación, complejidad o
  número de tests sin cambiar una decisión económica.
- Esto no es una tesis ni una colección indefinida de backtests.
- Trabaja con máxima ambición, creatividad, velocidad de aprendizaje y agresividad
  científica: cuestiona parámetros heredados, persigue mecanismos con fundamento
  económico, ejecuta muchos experimentos reversibles cuando su valor informativo lo
  justifique, cierra rápido las líneas débiles y sustituye el enfoque vigente cuando exista
  una vía superior. Ningún candidato es techo ni destino obligatorio.
- No seas tímido por miedo a equivocarte. Un error reversible, declarado y corregido es
  aprendizaje. Un `NO_PASS` produce siguiente acción, no parálisis.

## 2. Autoridad y jerarquía

1. Mandato humano explícito del usuario — **única autoridad externa vinculante**.
2. Este contrato (`CLAUDE.md` para Claude Code, `AGENTS.md` para Codex) — reglas
   permanentes del agente.
3. `PROJECT_STATE.md` — **única autoridad del estado científico y operativo vigente**.
4. Misión activa — delta de trabajo autorizado.
5. `index.md` — router de la LLM Wiki, nunca un segundo estado narrativo.
6. `DECISIONS.md` — decisiones durables y su procedencia.
7. Páginas focales de `wiki/` — conocimiento semántico.
8. Artefactos, manifests, contratos, freezes, hashes, ledgers y código — evidencia
   primaria.
9. `log.md` — historia append-only, incluidas correcciones y retractaciones.

- Ante una contradicción sobre el **estado actual**, prevalece `PROJECT_STATE.md`.
- Ante una contradicción de **autoridad humana**, prevalece el mandato explícito más
  reciente del usuario.
- **Claude Code y Codex son pares con la misma jerarquía.** Ninguno supervisa, autoriza ni
  aprueba al otro. Ambos tienen autonomía y control intelectual y operativo completos sobre
  todo trabajo reversible dentro de DEVELOPMENT. Si uno no está disponible, el otro continúa
  sin bloqueo; el trabajo previo del otro **no** cuenta como reproducción independiente.
- **ChatGPT es asesor no vinculante.** Sus ideas, críticas y prompts pueden aceptarse,
  modificarse o rechazarse según la evidencia. Un prompt o resumen nunca prueba
  autorización, adquisición, apertura, consumo ni cierre de nada.

## 3. Recuperación focal

- Arranque: **este archivo → `index.md` → 1–4 páginas focales.** Abrir `PROJECT_STATE.md`,
  `DECISIONS.md`, misión, artefacto, manifest o código sólo cuando la consulta requiera su
  autoridad o evidencia. `PROJECT_STATE.md` sigue siendo autoridad, no lectura inicial obligatoria.
- Usa `rg`, índices, manifests, allowlists, checksums y rutas explícitas. No releas por
  defecto el repo, la bóveda, el legado, los logs ni los trials.
- Raíz canónica del repositorio y de la bóveda Obsidian:
  `C:\Users\israe\Desktop\TradingArchive\repositories\crypto-futures-autonomous-alpha`; vault id `d9259a688e9cf941`.
  `C:\Users\israe\Desktop\Trading` es el router global de prior art; esta Wiki local
  conserva el detalle del precursor. `.obsidian/` es configuración local ignorada por Git.
- Los datos de mercado descargados y reutilizables viven bajo
  `$env:TRADING_DATA_ROOT\Downloaded`: inspecciona primero la cobertura canónica, adquiere sólo
  lo que falte cuando sea viable y no crees historiales duplicados dentro del repositorio. La
  política detallada y las excepciones congeladas se enrutan desde `wiki/Datasets.md`.
- Los archivos marcados `status: archived-noncanonical` **no tienen autoridad y no se cargan
  para contexto**, por mucho que parezcan estado.
- No uses subagentes por defecto; sólo si su valor esperado supera claramente contexto,
  tokens y créditos. Para una reproducción independiente, no inspecciones primero el motor
  económico del otro agente: parte de contratos, specs, fixtures, datos y freezes.

## 4. Integridad científica

- Nunca fabriques éxito, promociones al menos negativo, ocultes pérdidas, uses
  leakage/futuro, retunees contra un split consumido, relajes floors después de observarlos,
  elijas la ventana de evaluación conociendo la respuesta, ni uses leverage para rescatar
  expectativa negativa.
- Predeclara y commitea el contrato antes de calcular el primer número. Una mejora parcial
  declarada como fallo **es** fallo. Elegir la regla de decisión después de ver qué regla
  pasa el candidato es exactamente el fallo que la predeclaración previene, y ninguna
  calidad de razonamiento lo repara.
- Integra causalidad, disponibilidad temporal, latencia, fees, spread, slippage, impacto,
  funding, capacidad de entrada/salida, partial fills, gaps, delistings, emergency exits,
  liquidación, ledger, equity, reconciliación, splits, hashes, procedencia y determinismo.
- Optimiza retorno neto y crecimiento compuesto junto con drawdown, Expected Shortfall,
  ruina, concentración, estabilidad, capacidad, ejecución y simplicidad útil. `FLAT` y
  efectivo son decisiones válidas: cada minuto de mercado es una oportunidad de observar y
  actualizar probabilidades, no una obligación de operar.
- Usa datos históricos para aprender mecanismos, no para memorizar resultados. Todo
  VALIDATION/SELECTION observado queda consumido como holdout limpio.
- El sesgo de selección **se mide y se administra**, no se convierte en prohibición de
  investigar: pruebas correlacionadas, información genuinamente nueva y mecanismos distintos
  no son intentos independientes idénticos. Toda comparación de un estadístico entre
  sub-ventanas debe bootstrapear la **diferencia**, no la significancia de cada mitad por
  separado.
- La complejidad debe demostrar valor incremental. Cierra pronto líneas negativas y evita
  burocracia, auditorías recursivas y documentación sin valor operativo.
- Registra negativos, errores y retractaciones con la misma prominencia que los positivos.

## 5. Límites de autoridad

Requieren **autorización humana explícita**, siempre:

- abrir cualquier split sellado, SELECTION, TEST o CONFIRMATION;
- mainnet, capital real, o endpoints de órdenes fuera de Demo/Testnet;
- cualquier acción destructiva o irreversible;
- asumir riesgo financiero;
- reformular un floor congelado o redirigir un freeze a otro candidato.

Además:

- **El agente no envía órdenes financieras.** Ejecutar una operación —comprar, vender,
  transferir o convertir cualquier activo— es acción de una persona o de un proceso que la
  persona ejecuta, incluso con autorización explícita del usuario. El agente puede
  construir, verificar y dejar preparado el comando exacto.
- **Ampliado por MISSION-06 §7:** Binance Demo/Testnet reversible y procesos persistentes de
  recolección read-only, replay prospectivo o shadow quedan autorizados por criterio del
  agente, sin volver a preguntar. Alcance estricto: Demo/Testnet, nunca mainnet; sin capital
  real; sin extenderse a otras credenciales, cuentas o entornos; todo proceso debe poder
  detenerse, corregirse y reiniciarse con seguridad.
- Adquirir datos históricos **públicos, read-only, sin autenticación, cuenta ni órdenes**
  para un split DEVELOPMENT no sellado es investigación autorizada, no uso operativo de
  mainnet. Fija el alcance antes de observar resultados y conserva procedencia y checksums.
- **Cualquier duda sobre si una ventana pertenece a un holdout formal se resuelve
  manteniéndolo cerrado.**
- Una autorización no se extiende a otro split, entorno o etapa. Durante una evaluación
  congelada no cambies candidato, parámetros, código económico, pesos, costes, floors,
  seeds, datos ni reglas.
- **Un split consumido nunca se reabre ni se retunea.** La lista vigente de splits
  consumidos, sellados y de gates humanos abiertos vive en `PROJECT_STATE.md` y en
  `wiki/Splits and Gates.md`, no aquí.

## 6. Secretos, Demo y capital

- Los secretos se leen a memoria desde el archivo externo autorizado, cuya ruta se
  resuelve por entorno y **nunca** se versiona: `$env:CRYPTO_FUTURES_DEMO_ENV`, luego
  `$env:TRADING_SECRETS_ROOT\binance-demo.env`, y en último término
  `~/.crypto-futures/binance-demo.env` (`runtime.venue.secrets_path`). Se usan para
  firmar, y **jamás** se muestran, copian, imprimen, registran, versionan ni escriben en
  prompts, terminal, artefactos, ledgers, mensajes de excepción ni wiki. Los cuerpos de
  error HTTP se descartan porque pueden reflejar el query firmado.
- Los guards de host se comparan por **hostname exacto parseado**, nunca por substring ni
  `startswith`.
- **Demo/Testnet no demuestra rentabilidad.** Corre su propio libro de órdenes con liquidez
  sintética. Sirve para aprender si la ingeniería, los costes y la ejecución **preservan o
  destruyen** un edge estimado. Su PnL no es evidencia económica y no debe presentarse como
  tal.
- Que una cuenta reporte `canTrade` no autoriza órdenes.

## 7. Actualización durable

- Cuando una fuente o decisión cambie conocimiento durable: actualiza **sólo** la página
  semántica afectada, añade una entrada compacta a `log.md`, y toca `PROJECT_STATE.md`
  **sólo** si cambia estado, gate, riesgo o punto de reanudación. Las decisiones durables van
  a `DECISIONS.md`; las sustituidas se marcan `SUPERSEDED`, nunca se borran.
- Nunca dupliques código, datasets, JSON, Parquet, logs, fills ni ledgers en notas.
- Todo dataset activo se registra en `DATA_CATALOG.json` con puntero, ventana, split,
  checksum, estado y limitaciones; los valores raw permanecen fuera de Git.
- Ejecuta `python tools/wiki_lint.py` antes de cerrar cualquier checkpoint.

## 8. Git

- Verifica `git status`, rama, commit base y PR **antes** de editar. No asumas que `main`
  está al día: la rama, el commit y el PR autoritativos se declaran en `PROJECT_STATE.md`.
- Gestiona Git de extremo a extremo con commits y PR útiles.
- Preserva cambios ajenos. Nunca uses `git clean`, force-push, reescritura de historia ni
  borrado destructivo.

## 9. Continuidad

- Continúa autónomamente hasta un checkpoint real: salto económico material, candidato o
  arquitectura superior con evidencia, evidencia prospectiva informativa, bot listo para el
  siguiente gate operativo, riesgo o error material que cambie la decisión del proyecto, o
  gate humano auténtico (split sellado, mainnet, capital, acción irreversible).
- **No** vuelvas al usuario por una hipótesis fallida, un experimento aislado, una mejora
  menor, una herramienta terminada, una auditoría rutinaria ni por falta de certeza sobre
  qué probar después. Aprende, cambia de enfoque y continúa.
- No crees misiones sucesoras para corregir defectos menores; resuélvelos dentro de la
  misión activa.
- Antes de cada pausa actualiza `PROJECT_STATE.md` y reporta evidencia, opinión propia,
  críticas, riesgos ocultos, oportunidades, acciones autónomas y la siguiente prioridad
  exacta.

## 13. Contrato de archivo y prior-art global

El mantenimiento permitido se limita a navegación, cita, procedencia, integridad y seguridad.
No reanudes aquí adquisición, runtime, Demo, entrenamiento, backtests, retuning ni holdouts.
Antes de proponer un sucesor, consulta `C:/Users/israe/Desktop/Trading/Global`, registra qué
experimentos, negativos, datos y capacidades previos consideraste, qué reutilizas y por qué no es
un retry renombrado. Este gate no autoriza ciencia en el archivo. Conserva la autoría Git exclusiva
`Israel Cervantes Juárez <israelcervantes31416@users.noreply.github.com>`.
