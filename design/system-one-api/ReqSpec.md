# Especificación técnica para Codex — MySLM System One API

Versión 0.1 · 28 de diciembre de 2026 · Borrador implementable, con umbrales propuestos pendientes de aceptación

[PRD](PRD.md) · [Concepto y decisiones de alcance](../ideation/myslm-system-one-20261228/solution-concepts.md)

## 1. Instrucción para Codex y reglas de evidencia

Implementa el servicio y el arnés descritos en este documento dentro del repositorio existente. Lee primero sus instrucciones y convenciones; preserva el chat, su lanzador y sus pruebas. Entrega código ejecutable, pruebas, configuración reproducible, OpenAPI/contrato, scripts de evaluación y documentación. El perfil estricto debe fallar de forma explícita cuando no exista un calibrador aplicable y validado: no devolver 200 con valores simulados, uniformes o no calibrados etiquetados como calibrados.

No inventes etiquetas humanas, datos reales, aprobaciones, métricas, versiones de SDK ni compatibilidad. Distingue pruebas de software, evaluación sintética experimental y validación real por dominio. Completa lo que sea verificable sin intervención; para datos, revisiones humanas, umbrales o permisos ausentes, genera plantillas y comandos y registra el criterio como PENDIENTE con causa. El comando de aceptación global solo devuelve 0 si todos los criterios obligatorios de su perfil están aprobados; uno PENDIENTE o FALLIDO devuelve 1. No declares aptitud para producción con datos exclusivamente sintéticos.

El usuario solicita Qwen2.5-1.5B-Instruct Q4_K_M, contrato Noul/Choice/Score y probabilidades calibradas; el contexto local es limitado y documentado. Mantén el modelo y su hash. Si la memoria o calidad no se pueden cumplir, informa el bloqueo; no sustituyas el modelo ni reduzcas calidad ocultamente. Cambios de parámetros requieren repetir las pruebas y conservar los resultados anteriores.

## 2. Baseline, objetivos y dependencias

- Motor: llama.cpp commit 74d4f5b041ad837153b0e90fc864b8290e01d8d5, CPU. Modelo: archivo y SHA-256 en models/manifest.json; hash esperado 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e. Comprueba ambos antes de evaluar. No guardes pesos ni código de terceros en Git.
- Linux x86-64 con cgroup v2, 2.000.000.000 bytes para API, motor, supervisados y descendientes, swap cero; sistema operativo y supervisor de medición externo quedan fuera. El límite efectivo es el múltiplo de página no superior al valor solicitado.
- Configuración inicial de inferencia: n_ctx=2048, n_batch=128, dos hilos, una secuencia, CPU, un modelo residente y una inferencia activa. La puntuación no necesita emitir texto; el límite comprende la plantilla, el estado, la pregunta y cada candidato completo con delimitador/terminación.
- El pico de 1.917.231.104 bytes y 84–154 s hasta primer token en contexto máximo corresponden al chat previo, no prueban la API. Registrar estado de caché de archivo como desconocido si no puede demostrarse.
- Compatibilidad: fijar antes de publicar una instantánea verificable de la descripción contractual y una versión exacta del cliente/SDK de prueba, con origen, fecha y hash o revisión. Las fuentes primarias son [APIMaster](https://apimaster.ai/docs/en/api/systemone), [TypeSafe API](https://docs.typesafe.ai/api/system-one), [Noul](https://docs.typesafe.ai/primitives/noul), [Choice](https://docs.typesafe.ai/primitives/choice), [Score](https://docs.typesafe.ai/primitives/score) y [confidence](https://docs.typesafe.ai/confidence), consultadas el 28-12-2026. Si no se puede obtener un cliente o contrato verificable, dejar CT-06 PENDIENTE. Respetar las licencias de cualquier fixture; no guardar secretos.

## 3. Diseño de componentes

Preferir una implementación C++17 de bajo overhead, integrada mediante la API C/C++ fijada de llama.cpp. Usar una biblioteca HTTP/JSON mantenida y con versión, origen y licencia fijados; no incorporar un servidor no revisado ni iniciar un nuevo proceso de modelo por petición. Una decisión distinta de lenguaje o proceso es admisible solo si sus dependencias completas se miden dentro de los mismos 2 GB. Diseñar las fronteras para pruebas:

1. Lanzador: establece o verifica el cgroup antes de iniciar el servidor; aborta si no puede garantizar límite y swap. Admite una opción documentada para verificar un cgroup ya restringido, sin degradar el comportamiento de fallo cerrado.
2. HTTP/validación: escucha solo en 127.0.0.1 en el perfil por defecto; decodifica JSON sin duplicados, valida esquema, perfil, presupuesto y límites antes de encolar. Rechaza tipos que no soporte.
3. Planificador: una instancia de modelo y una evaluación activa; cola acotada, vencimiento y cancelación. No permitir que solicitudes simultáneas compartan contextos mutables, caché KV ni contenido.
4. Evaluador: construye cada pregunta independientemente a partir del mismo estado; puntúa todos los candidatos con inferencia real, reutilizando prefijo solo si los tokens coinciden exactamente. Limpia la caché entre preguntas/solicitudes.
5. Calibración: carga perfiles versionados y verificados; transforma las puntuaciones solo dentro del ámbito evaluado; deriva Noul, Choice y Score. No expone datos de entrenamiento ni umbrales secretos en logs.
6. Respuesta y observabilidad: verifica el contrato completo antes de escribir un éxito; registra identificadores aleatorios, versión, tamaño, latencia y códigos, sin contenido de estado ni instrucciones por defecto.

La secuencialidad es deliberada; no se promete la ejecución paralela ni la latencia de Jev. Para varias preguntas, los fallos de validación o inferencia hacen fallar toda la solicitud; no emitir respuestas parciales como éxito. Confirmar esta semántica y los errores con el contrato de referencia fijado; cualquier divergencia no autorizada mantiene CT-06 PENDIENTE/FALLIDO.

## 4. Contrato HTTP local

### 4.1 Petición

POST /v1/systemone; Content-Type application/json UTF-8. Campos principales: model, state y questions. El valor local de model identifica el modelo real, por ejemplo myslm-1.5b-q4; no hacerse pasar por jev-latest. Aceptar state como string, objeto o arreglo JSON; instructions y descripciones de criterios como string, objeto o arreglo conforme a la referencia fijada. Serializar determinísticamente estructuras anidadas como JSON UTF-8, con claves de objetos ordenadas por código Unicode y separadores compactos, sin normalizar el contenido de strings; preservar el orden de listas y conservar por separado el orden recibido de las opciones Choice para índices y desempates. Aceptar JSON null solo donde el contrato de referencia lo permita. Rechazar claves duplicadas y números no finitos. Las claves de questions solo identifican los resultados; no introducirlas en el prompt de evaluación si la referencia no lo hace.

Cada question contiene type e instructions:

- noul: criteria opcional con descripciones true/false conforme al contrato fijado; dos candidatos semánticos sí/no.
- choice: criteria es un mapa de claves de opción a descripciones; las claves de salida coinciden exactamente con las recibidas. Soportar las cardinalidades de la referencia, incluido el límite documentado de 255, siempre que quepan en el contexto y límites locales declarados. El mínimo y criterios null se fijarán con fixtures observables de la referencia; si no se pueden verificar, no declarar compatibilidad estricta para ese caso.
- score: criteria es una lista ordenada de 2 a 10 descripciones; índices 0 a n−1. Preserve orden y contenido en legend.

Aceptar varias preguntas y mezclas de tipos. Validar todas antes de iniciar inferencia; para cada pregunta, estado serializado + plantilla + instrucciones + criterios + cada continuación candidata y terminación deben caber en 2.048 tokens. Usar el tokenizador real y contar exactamente las secuencias completas; no truncar ni resumir. No imponer límites arbitrarios por debajo de la referencia salvo límites locales explicitados y aceptados. Un límite adicional de cuerpo/cola debe documentarse y probarse como diferencia de compatibilidad; no llamarlo compatibilidad integral si no fue aceptado.

Se propone inicialmente un cuerpo máximo de 64 KiB, un trabajador activo y hasta cuatro solicitudes en espera, configurables con cotas máximas seguras. Son **valores de diseño pendientes de confirmación**: validar su impacto en compatibilidad y memoria antes de promocionarlos. La cola no debe reservar memoria proporcional a cargas no acotadas. Para saturation, body demasiado grande y timeout devolver errores JSON y el código fijado por el perfil local; registrar explícitamente cualquier diferencia respecto de la referencia. No construir una respuesta parcial exitosa.

### 4.2 Respuesta exitosa

El cuerpo incluye model real, answers con exactamente las mismas claves y usage con input_tokens y output_tokens enteros no negativos. Definir input_tokens como el número acumulado de tokens evaluados por llama.cpp en prefijos y continuaciones, incluidas reevaluaciones y reintentos; output_tokens cuenta tokens efectivamente generados, no candidatos evaluados con teacher forcing. Para el método sin generación es 0. Documentar que esta contabilización no equivale necesariamente a usage ni a la facturación de la referencia y verificar que el SDK fijado acepte los enteros; no simular tokens de salida. Verificar con el cliente fijado que la semántica aceptada es interoperable.

- Noul: {type: noul, noul: p_yes}, con p_yes finito en [0,1] y sin confidence adicional.
- Choice: {type: choice, choice, probabilities, confidence}; probabilities tiene todas y solo las claves del mapa; choice es la primera clave de probabilidad máxima según el orden acordado.
- Score: {type: score, score, legend, probabilities, confidence}; legend y probabilities usan índices JSON como strings; score = Σ(i*p_i).

Todas las probabilidades son finitas y están en [0,1]. La suma debe satisfacer |Σp−1| ≤ 1e−6. Se rechaza un perfil o salida con NaN, infinito, valores negativos, claves faltantes o adicionales, suma inválida o dimensiones distintas; no corregir silenciosamente una salida corrupta. Calcular en doble precisión y validar antes de serializar. Si se redondea, verificar de nuevo suma y coherencia; definir formato y tolerancias con fixtures.

Para Choice con n ≥ 2 y pmax=max(p), confidence=(pmax−1/n)/(1−1/n). Para Score con n ≥ 2, m=primer índice máximo, MAD_uniforme=(1/n)*Σ|i−(n−1)/2|, confidence=max(0,1−Σ(p_i*|i−m|)/MAD_uniforme). Probar distribuciones uniforme, unitaria, adyacente, extremos y empates con los ejemplos de [confidence](https://docs.typesafe.ai/confidence). Ninguna fórmula convierte automáticamente una distribución en empíricamente calibrada.

Ejemplo sintético coherente, no resultado medido: Noul 0,86; Choice {facturacion: 0,82, soporte: 0,18}, choice facturacion, confidence 0,64; Score {0: 0,1, 1: 0,7, 2: 0,2}, score 1,1, confidence 0,55.

### 4.3 Fallos, salud y privacidad

Ofrecer /healthz para vida del proceso y /readyz para modelo cargado y perfil requerido disponible. Sin cgroup válido el proceso no escucha. Sin perfil aplicable, responder error estructurado CALIBRATION_UNAVAILABLE, sin probabilities, noul ni score fingidos; mientras el contrato de errores no esté fijado, un 503 es valor provisional explícitamente documentado, no una afirmación de equivalencia con el proveedor. Error 400/422 para estructura inválida, 413 para cuerpo excesivo, 429 o 503 para cola llena, y 504 para plazo vencido son propuestas sujetas a pruebas del contrato de referencia y aceptación de diferencias. No volcar estado, opciones ni prompt en respuestas o logs; request_id aleatorio no debe derivarse de datos. Evitar endpoints que guarden historial o ejecuten acciones.

Los datos de entrada son no confiables: preservar la separación entre instrucciones de sistema, especificación de la pregunta y estado serializado. Los delimitadores no son garantía contra prompt injection; probar ataques y restricciones, y nunca ejecutar comandos o solicitudes externas por salida de modelo. Por defecto solo loopback, sin telemetría ni conexiones salientes, con límites por flujo. Exposición remota, autenticación y TLS quedan fuera hasta aprobación y diseño específicos; no declarar seguro un despliegue remoto sin ellos.

## 5. Puntuación real y calibración

### 5.1 Puntuación de candidatos

Para el primer experimento usar una plantilla versionada que instruya al modelo a seleccionar un índice decimal y trate el estado serializado como dato. Incluir la instrucción del usuario, el estado y una lista de candidatos con su índice, clave y descripción; no incluir la clave de identificación de la pregunta. Noul asigna 0 a falso y 1 a verdadero; Choice asigna índices al orden recibido del mapa de criterios, que el parser debe conservar, y Score al orden de su lista. Cada candidato completo es el índice decimal seguido del delimitador de nueva línea. No interpolar texto de estado fuera de su representación JSON escapada. Versionar exactamente el formato de mensajes del modelo y el delimitador; este método es una hipótesis que debe compararse con alternativas y congelarse antes de calibrar. La representación de cada candidato y su delimitador de terminación deben ser idénticos entre evaluación y servicio. Tokenizar la concatenación completa de plantilla y candidato; no suponer que tokenizar por separado conserva los límites de BPE. Si los tokens del prefijo cambian, recomputar desde el prefijo común real. Reutilizar KV solo si los tokens y posiciones son idénticos, eliminar el sufijo anterior y comprobar el resultado frente a una versión sin caché. El estado de una pregunta nunca puede contaminar otra.

Para cada candidato j, obtener del modelo la suma en doble precisión de log P(token_t | prefijo y tokens anteriores), incluyendo el delimitador de terminación especificado por la plantilla. Hacer log-softmax estable a partir de logits, sin reservar innecesariamente buffers grandes; normalizar entre candidatos con log-sum-exp. Definir y versionar el tratamiento de longitud y variantes de verbalización antes de elegir el método, y medir sesgo de orden, forma y tokenización. Si se comparan alternativas, seleccionarlas solo en desarrollo y congelar el método antes de calibrar. Este vector es una puntuación relativa condicional del modelo; **no es evidencia de calibración**.

Para Noul derivar el par sí/no; para Choice y Score calcular una puntuación por opción o nivel. Para 255 opciones, operar de forma iterativa en la misma instancia sin guardar todos los contextos; medir memoria y tiempo. Ante overflow, fallo o cancelación, limpiar el contexto y no devolver 200. Registrar métricas agregadas sin contenido. El modo con logits falsos se limita a pruebas unitarias explícitas; en producción y aceptación integrar pesos reales.

### 5.2 Datos y perfiles

Proporcionar formato versionado legible y documentado para ejemplos con: id, family_id, tipo, state sintético o referencia autorizada, instructions, criteria, etiqueta o distribución humana, origen, versión de generador, revisores seudónimos, adjudicación y partición. Evitar PII. No inventar identidades, marcas de revisión, etiquetas reales ni ejemplos humanos para superar gates. La generación sintética y los fixtures deterministas no sustituyen anotación independiente.

Separar por familia de escenario antes de producir variantes, asegurando cero intersección de familias y duplicados normalizados entre desarrollo, calibración y prueba. Al menos dos revisiones humanas independientes y ciegas para cada caso de los conjuntos utilizados en el informe de calidad; guardar acuerdo y adjudicación de desacuerdos. Casos intrínsecamente ambiguos pueden registrar distribución humana o exclusión razonada, sin forzar verdad falsa. Congelar por hash datos, plantilla, tokenizador, pesos, cuantización, método de puntuación y calibrador antes de evaluar el conjunto de prueba. Los tests unitarios con fixtures sintéticos pueden usar etiquetas explícitas sin presentarlas como revisión humana.

El perfil de calibración contiene id/versión, tipo, dominio y cobertura exacta, identificador de esquema/pregunta y criterios, hash de modelo, motor, tokenizador, plantilla, método de puntuación, orden de candidatos, parámetros de calibración, fecha, hash de datasets y reporte de validación. El matching debe impedir aplicar un perfil a una pregunta, opciones, versión o distribución fuera de su cobertura. Un hash de esquema por sí solo no detecta drift de estado: documentar distribución cubierta, vigilancia y revisión de drift; el sistema no garantiza detectar toda entrada fuera de distribución. Sin coincidencia válida, fallar cerrado. No guardar secretos ni texto personal en perfiles.

Ajustar un calibrador adecuado por primitiva/dominio y comparar al menos contra probabilidades sin calibrar y un baseline de frecuencia ajustado sin usar el test. Noul binario: Brier y log-loss; Choice/Score multiclase: Brier y log-loss multiclase, fiabilidad global y por clase, macro-F1, matriz de confusión; Score además MAE ordinal y, si es aplicable, kappa ponderado. Definir clipping solo para cálculo de log-loss, no para alterar silenciosamente la respuesta. Medir calibración con conjuntos independientes, curva de fiabilidad y ECE, e intervalos por bootstrap agrupado por family_id.

**Umbrales iniciales propuestos para revisión, no hechos ni aprobación:** por perfil, al menos 300 casos adjudicados en prueba independiente y 30 por clase/nivel; 10 bins de probabilidad de igual ancho, reportando soporte por bin y ECE no fiable cuando haya bins insuficientes; límite superior del IC bootstrap del 95 % para ECE ≤ 0,10; macro-F1 ≥ 0,70 y recall por clase ≥ 0,60; Brier no peor que el baseline de frecuencia por más de 0,01. Para Score fijar además un umbral de MAE según coste de error antes de evaluar. Estos números pueden ser inadecuados para el dominio o para 255 clases; el responsable debe revisarlos antes de congelar datasets. Sin umbrales aceptados, muestra suficiente o cobertura válida, CAL-05 y CAL-06 permanecen PENDIENTES.

La calificación sintética se marca experimental incluso si supera esos umbrales. La habilitación para producción exige un conjunto real independiente, representativo y autorizado, revisiones humanas, criterios de riesgo aceptados, y monitoreo/recalibración. No extrapolar un calibrador a cualquier pregunta arbitraria.

## 6. Pruebas y criterios verificables

Cada prueba genera identificador, fecha, versión y hashes, comandos, resultado, evidencia y motivo de PENDIENTE. No usar respuestas inventadas para aprobar inferencia, calibración o memoria.

### CT · Contrato

- CT-01: petición mixta con estado string, objeto y arreglo y una pregunta de cada tipo; answers conserva claves, type y shape exactos; criterios estructurados y null solo cuando la referencia fijada los admite.
- CT-02: Noul devuelve solo type y noul numérico de [0,1]; probar criterios true/false presentes y ausentes.
- CT-03: Choice conserva todas las claves, elige primera máxima, suma 1 ±1e−6, confidence correcto y soporta hasta 255 opciones cuando los datos caben en los límites locales.
- CT-04: Score 2–10 niveles conserva legend ordenada por índice, devuelve distribución, media ponderada y confidence correctos.
- CT-05: múltiples preguntas aisladas; comparar resultados de la misma pregunta sola y con otras en la misma solicitud en condiciones deterministas, sin contaminación de KV. Probar que orden de preguntas no cambia respuestas salvo límites/redondeo declarados; medir coste, no exigir paralelismo.
- CT-06: ejecutar los fixtures y el cliente/SDK de referencia fijados contra el endpoint; registrar versión exacta y casos. Si el SDK o esquema no está fijado/disponible, PENDIENTE. Registrar cada diferencia local de contexto, límites, modelo, errores y funcionalidad; no declarar compatibilidad estricta fuera del alcance acordado.

### NUM · Matemática y robustez

- NUM-01: distribución finita, no negativa, completa y suma uno ±1e−6; rechazar claves duplicadas, NaN, infinito, suma inválida y número de clases erróneo.
- NUM-02: Noul p_yes coincide con su perfil binario calibrado; no tratar confidence como probabilidad de acierto.
- NUM-03: Choice uniforme → confidence 0, unitaria → 1; empates, pmax y n=2/255.
- NUM-04: Score uniforme, adyacentes, extremos, empates y n=2/10; comprobar suma ponderada y fórmula de confidence con tolerancia 1e−6.
- NUM-05: comparar puntuaciones por secuencia y resultados cache/no-cache, incluyendo tokens multibyte, cambio de frontera BPE, terminador y permutaciones de orden; cuantificar diferencias y justificar tolerancia. No aprobar solo con logits simulados.

### CAL · Datos y calibración

- CAL-01: validar esquema/procedencia y revisión de ejemplos; cero filtraciones de familia/duplicados entre particiones y sin PII conocida.
- CAL-02: generar puntajes reales con modelo y plantilla fijados; pruebas unitarias usan dobles explícitos separados del pipeline productivo.
- CAL-03: ajuste separado del test, calibrador versionado, matching de perfil, hash de todos los componentes y fallo cerrado ante ausencias o alteraciones.
- CAL-04: test sintético independiente revisado por humanos; producir por tipo/perfil métricas e intervalos, tamaños y decisiones. Ausencia de etiquetas humanas o muestras mínimas: PENDIENTE.
- CAL-05: objetivos por perfil aprobados antes del test; superar umbrales congelados y documentar límites. Sin aceptación humana de objetivos: PENDIENTE.
- CAL-06: test real independiente y representativo con uso autorizado, revisión humana y objetivos de riesgo aceptados. Sin datos reales o aprobación: PENDIENTE; no habilitar producción.

### MEM · Memoria

MEM-01: tres ejecuciones independientes, secuenciales y con cgroups v2 nuevos. El supervisor externo crea cada grupo y verifica memory.max ≤2.000.000.000 y memory.swap.max=0 **antes** de iniciar el lanzador/servicio, sin ventana de carga fuera del grupo. El supervisor suministra peticiones y espera hasta que el grupo quede vacío; entonces lee memory.peak, memory.events (max, oom, oom_kill), contadores de swap y elimina el grupo. Si no hay memory.peak o permisos, PENDIENTE. Incluir el grupo entero, caché atribuida y descendientes; RSS o tamaño GGUF no bastan.

Cada sesión incluye arranque/carga, una solicitud mixta con los tres tipos, candidatos de cardinalidad máxima que quepan, límites exactos de tokens y un token de exceso, mínimo 30 solicitudes secuenciales, carga de cola/saturación, cancelación, cierre ordenado y, si existe generación, estrés de 256 tokens con fin anticipado desactivado. Si el diseño es puntuación sin generación, sustituir esa última por la peor carga real de evaluación de candidatos y documentar la equivalencia; no fingir tokens generados. Exigir peak ≤ límite, swap cero, sin incremento oom/oom_kill, sin fallos ni procesos huérfanos; anotar max y estado de caché. Reportar los tres picos, límites efectivos, tiempos y resultado.

### SEC, OPS, REP y REG

- SEC-01: trazar llamadas de red del servicio y todos sus descendientes desde arranque a cierre con red externa bloqueada. Permitir bind/listen/accept y tráfico loopback necesario de la API; fallar ante resolución DNS o intentos de conexión saliente fuera de loopback. El cliente de pruebas debe estar fuera del grupo medido; registrar comandos, traza y limitaciones. Repetir con inputs de inyección y verificar que no se ejecutan instrucciones externas. No confundir bloqueo de red con ausencia de intentos.
- OPS-01: sin cgroup o swap habilitado, no escucha ni carga modelo; probar tanto cgroup delegado como cgroup heredado. Pruebas negativas no usan privilegios de administrador para ejecutar el servicio.
- OPS-02: modelo ausente/corrupto, perfil ausente/fuera de cobertura, JSON inválido, duplicados, tipos, opción extra, contexto exacto/exceso y cuerpo grande producen códigos documentados y nunca 200 engañoso; tras fallo el servidor sigue respondiendo correctamente.
- OPS-03: cola llena, vencimiento, desconexión, limpieza KV y parada bajo carga; ninguna mezcla de estado entre clientes ni procesos huérfanos. Comprobar memory.events y cgroup vacío.
- OPS-04: monitoreo sin estado/instrucciones ni datos sensibles en logs, errores y métricas; request_id no determinista. Probar mensajes con secretos sintéticos y no exponerlos.
- REP-01: generar un JSON por ejecución y resumen Markdown con fecha, CPU, RAM de referencia, kernel, commit de código y motor, hash de modelo y plantilla, perfiles/calibradores, dataset y particiones, parámetros, límites, picos/eventos de memoria, resultados por ID, p50/p95, tiempo a primer token cuando corresponda y throughput. Guardar outputs sintéticos autorizados y resultados de revisión; nunca afirmar aprobado si faltan artefactos o hash no coincide.
- REG-01: compilar y ejecutar pruebas unitarias y de integración del chat existente, incluyendo límite de memoria previamente documentado si el entorno permite; preservar CLI, /reset, /exit y respuestas. No sobrescribir la evidencia histórica.

## 7. Automatización, entregables y salida

Proporcionar desde la raíz, mediante Make u otros wrappers documentados y equivalentes:

    make build
    make test
    make api-build
    make api-test
    make api-evaluate DATASET=./datasets/<perfil> PROFILE=./profiles/<perfil>
    make api-acceptance MODEL=./models/qwen2.5-1.5b-instruct-q4_k_m.gguf

Añadir modo explícito de instalación/preparación separado de la ejecución offline. No descargar pesos, perfiles ni datos durante la operación; un modelo o perfil local puede verificarse contra su manifiesto. Asegurar configuración por CLI o variables documentadas, con valores máximos seguros y sin secretos en argumentos. Los comandos de evaluación nunca alteran el test reservado ni sobreescriben informes previos sin indicarlo; repetir una evaluación para reproducibilidad no autoriza ajustar el modelo o umbral contra ese test. Entregar como mínimo: servidor, integración llama.cpp, contrato/OpenAPI y fixtures, scripts de generación y revisión sintética, formato de perfiles y pipeline de calibración, tests, lanzador/cgroup, documentación y reportes; usar directorios nuevos sin romper bin/chat. Mantener perfiles/datasets sin aprobación separados de producción y evitar datos reales en Git.

El endpoint estricto solo se declara implementado para un perfil de calibración si CT, NUM y CAL-01–05 pasan, con la excepción sintética claramente limitada a investigación. El hito técnico además exige MEM-01, SEC, OPS, REP y REG aprobados. Producción exige CAL-06 y aprobación de riesgo por responsable. Si faltan datos humanos, umbrales o versión contractual, mantener perfil no listo, informar CALIBRATION_UNAVAILABLE y entregar el resto con criterios pendientes. La compatibilidad declarada cubre Noul/Choice/Score y límite local publicado; no implica 64k tokens, visión, paralelismo ni equivalencia de Jev.

## 8. Orden de ejecución para Codex

1. Inventariar código, pruebas y memoria actuales; fijar manifiestos, versión de referencia/SDK y fixtures sin alterar el chat. Si la referencia no está disponible, registrar CT-06 pendiente.
2. Diseñar y probar evaluación secuencial de candidatos reales, cómputo estable y aislamiento de KV; comparar con una ruta sin caché y ejecutar NUM.
3. Implementar servidor, validador, cola y lanzador con fallo cerrado. Comprobar contrato, errores, red y memoria del conjunto antes de invertir en optimización adicional.
4. Crear el pipeline sintético y las plantillas de revisión; validar separación, trazabilidad y calibración sin inventar revisiones. Usar perfiles aprobados solamente cuando existan.
5. Ejecutar regresión, tres sesiones de memoria y evaluación de calidad; producir informe con APROBADO/FALLIDO/PENDIENTE. Corregir solo con evidencia y repetir pruebas afectadas.
6. Entregar documentación y cambios locales para revisión. Publicar, crear commits o actualizar GitHub únicamente si el usuario lo autoriza para esta nueva entrega.
