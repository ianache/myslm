---
type: SOL
ideation_stage: concept
id: MYSLM-SOL-001
title: "MySLM Decision API: decisiones locales tipadas"
description: "Opciones exploratorias para un servicio de decisiones basado en el modelo local de 1,5 B."
version: "0.1.0"
status: draft
owner: "role:por-definir"
classification: internal
tags: [ideation, api, local-ai, decisions]
product: "MySLM"
pack: solution-ideation
skill: solution-concept-architect
generated:
  by: "solution-concept-architect/0.4.0"
  at: "2026-12-28T01:53:33Z"
sources:
  - id: typesafe-system-one
    resource: https://typesafe.ai/blog/introducing-system-one-models-and-jev
    title: "Introducing System One Models & Jev"
  - id: typesafe-docs
    resource: https://docs.typesafe.ai/introduction
    title: "TypeSafe: Introduction"
  - id: apimaster-system-one
    resource: https://apimaster.ai/docs/en/api/systemone
    title: "APIMaster: Jev / TypeSafe System One API"
  - id: typesafe-noul
    resource: https://docs.typesafe.ai/primitives/noul
    title: "TypeSafe: Noul"
  - id: typesafe-score
    resource: https://docs.typesafe.ai/primitives/score
    title: "TypeSafe: Score"
  - id: typesafe-choice
    resource: https://docs.typesafe.ai/primitives/choice
    title: "TypeSafe: Choice"
  - id: typesafe-api
    resource: https://docs.typesafe.ai/api/system-one
    title: "TypeSafe: referencia System One"
  - id: typesafe-confidence
    resource: https://docs.typesafe.ai/confidence
    title: "TypeSafe: confidence"
  - id: my-documented-mvp
    resource: README.md
    title: "MySLM: asistente local en español"
  - id: my-memory-evidence
    resource: evidence/cert-session-1.json
    title: "Medición de la primera sesión del MVP de chat"
related: []
---
# MySLM Decision API

## Justificación y alcance de esta exploración

Propuesta original para evolucionar el repositorio existente hacia una API de decisiones tipadas; no es una reproducción de Jev ni una afirmación de compatibilidad con su contrato. Se ejecuta como exploración aislada: no se han realizado entrevistas, gates previos ni validaciones de negocio. El público inicial propuesto son desarrolladores de automatizaciones que procesan texto en español. El alcance solicitado incluye Noul, Choice y Score, con compatibilidad estricta del contrato y probabilidades numéricas calibradas como objetivo de lanzamiento, bajo un límite local de contexto documentado. Se empezará con datos sintéticos revisados por personas; el dominio, los usuarios y el responsable siguen pendientes.

## Contexto: hechos e hipótesis

- **Referencia externa:** TypeSafe describe Jev como un sistema para preguntas tipadas sobre un estado, con salidas estructuradas; distingue su arquitectura y muestreo paralelo de la generación secuencial de un LLM. Para sus primitivas expone distintos tipos de respuesta; no todas producen los mismos campos. [Artículo](https://typesafe.ai/blog/introducing-system-one-models-and-jev), [documentación](https://docs.typesafe.ai/introduction).
- **Contrato de referencia:** APIMaster documenta POST /v1/systemone con model, state y questions nombradas; state admite texto, objeto o arreglo. Noul devuelve una probabilidad entre 0 y 1; Choice devuelve opción, distribución y confianza; Score devuelve posición, leyenda, distribución y confianza. Es un servicio independiente de terceros y esta propuesta no presupone compatibilidad. [APIMaster](https://apimaster.ai/docs/en/api/systemone).
- **Base existente:** MySLM usa Qwen2.5-1.5B-Instruct GGUF Q4_K_M con llama.cpp, CPU, 2.048 tokens y un usuario. La implementación disponible es un chat CLI en C++, no una API ni un clasificador calibrado. En la prueba del chat el mayor pico fue 1.917.231.104 bytes en un cgroup de 1.999.998.976 bytes; los tiempos hasta el primer token para entrada máxima fueron 84–154 s. Esa evidencia no cubre el servicio API ni otros equipos. [README](../../../README.md), [sesión 1](../../../evidence/cert-session-1.json), [sesión 2](../../../evidence/cert-session-2.json), [sesión 3](../../../evidence/cert-session-3.json).
- **Hipótesis de valor:** un endpoint privado que convierta textos en etiquetas de un catálogo acordado puede simplificar flujos de clasificación y reducir exposición de datos frente a un servicio externo. Debe contrastarse con usuarios, tareas y medidas reales.

## Opciones comparables

| Opción | Enfoque | Ventaja esperada | Limitación y decisión exploratoria |
|---|---|---|---|
| A. API probabilística local | Modelo existente + puntuación de candidatos + calibración + contrato compatible. | Reutiliza el modelo para probar las tres primitivas. | Inferencia secuencial, calibración y límite total por demostrar; **recomendada para el primer experimento**. |
| B. Reglas con respaldo del modelo | Reglas deterministas primero y modelo solo para los casos ambiguos; ambos pueden devolver revisión. | Puede reducir llamadas y facilitar auditoría. | Depende de reglas y ejemplos reales; evaluar como comparación, no asumir que supera A. |
| C. Modelo especializado entrenado | Adaptar o destilar un clasificador y calibrarlo con datos representativos. | Puede mejorar latencia y métricas del dominio. | Requiere datos etiquetados, recursos de entrenamiento y nueva evaluación de licencia, calidad y memoria; fase posterior, no prerrequisito del prototipo. |

Una envoltura que solo pida JSON por prompt no garantiza distribuciones calibradas ni compatibilidad. La compatibilidad debe probarse contra la versión elegida de API y SDK, sin afirmar resultados antes de medirlos.

## Concepto recomendado: MySLM System One API

**Objetivo solicitado:** ofrecer, para Noul, Choice y Score, compatibilidad estricta con el contrato y las probabilidades numéricas de la referencia, usando Qwen2.5-1.5B-Instruct como motor. La calibración y las pruebas de compatibilidad son requisitos de lanzamiento. Todavía no se han demostrado para este modelo. Se definirá y fijará una versión concreta de la API de referencia y del SDK; no se anunciará compatibilidad estricta hasta que el mismo cliente y las pruebas de contrato pasen sin adaptaciones no documentadas.

La solicitud objetivo usa POST /v1/systemone con model, state y questions nombradas; APIMaster es la referencia funcional solicitada y la versión observable debe fijarse en las pruebas. El estado puede ser string, objeto o arreglo; las instrucciones y criterios estructurados se aceptarán según el contrato fijado. Las respuestas mantienen los nombres de preguntas y el tipo correspondiente. Se incluyen los recuentos de uso con semántica documentada y sin afirmar facturación equivalente.

| Primitiva | Entrada | Salida objetivo compatible |
|---|---|---|
| Noul | Proposición binaria; criterios true/false opcionales. | noul numérico entre 0 y 1: probabilidad de sí; no lleva confidence independiente. |
| Choice | Mapa de claves de opción y descripciones. | choice, probabilities para todas las opciones y confidence. |
| Score | Lista ordenada de niveles descriptivos. | probabilities por índice, legend, score numérico y confidence. El score es la media ponderada de los índices y puede ser fraccionario. |

Las distribuciones deben ser finitas, no negativas y sumar 1 dentro de una tolerancia definida; choice debe corresponder a una opción de máxima probabilidad y score debe concordar con su distribución. Los índices de Score empiezan en cero; la documentación de referencia admite de dos a diez niveles. Los límites propios deben probarse y documentarse, no copiarse como si ya estuvieran soportados. Referencias: [Noul](https://docs.typesafe.ai/primitives/noul), [Choice](https://docs.typesafe.ai/primitives/choice), [Score](https://docs.typesafe.ai/primitives/score), [confidence](https://docs.typesafe.ai/confidence).

### Ejemplo de contrato objetivo

Los valores numéricos siguientes son **ficticios y coherentes entre sí**, no una salida medida ni una demostración de calibración:

    POST /v1/systemone
    {
      "model": "myslm-1.5b-q4",
      "state": "Mi pago falló tres veces y necesito ayuda hoy.",
      "questions": {
        "urgente": {"type": "noul", "instructions": "¿Solicita atención urgente?"},
        "equipo": {
          "type": "choice", "instructions": "Selecciona el equipo responsable",
          "criteria": {"facturacion": "Problemas de pago", "soporte": "Problemas técnicos"}
        },
        "impacto": {
          "type": "score", "instructions": "Evalúa el impacto descrito",
          "criteria": ["Sin bloqueo", "Bloqueo parcial", "Bloqueo total"]
        }
      }
    }

    {
      "model": "myslm-1.5b-q4",
      "answers": {
        "urgente": {"type": "noul", "noul": 0.86},
        "equipo": {"type": "choice", "choice": "facturacion", "probabilities": {"facturacion": 0.82, "soporte": 0.18}, "confidence": 0.64},
        "impacto": {"type": "score", "score": 1.1, "legend": {"0": "Sin bloqueo", "1": "Bloqueo parcial", "2": "Bloqueo total"}, "probabilities": {"0": 0.1, "1": 0.7, "2": 0.2}, "confidence": 0.55}
      },
      "usage": {"input_tokens": 123, "output_tokens": 12}
    }

El contrato objetivo no debe sustituir un valor no disponible por null, 0.5, una distribución uniforme ni una etiqueta discreta y llamarlo compatible. Hasta aprobar calibración y contrato, mantener el servicio en evaluación interna y, si se solicita el perfil estricto, informar explícitamente que no está disponible; el código HTTP y el cuerpo exactos se definirán frente a la referencia versionada.

### Reglas numéricas para la prueba de compatibilidad

En el perfil objetivo, una distribución debe contener todas las alternativas, tener valores finitos en [0, 1] y sumar uno dentro de una tolerancia fijada en el contrato. Para Choice con n ≥ 2, la referencia define confidence como (p_max − 1/n) / (1 − 1/n). Para Score define score = suma(i × p_i) y confidence = max(0, 1 − suma(p_i × |i − m|) / MAD_uniforme), donde m es el índice más probable y MAD_uniforme = suma(|i − (n−1)/2|)/n. En caso de empate la referencia de su ejemplo de código usa el primer máximo; verificar ese comportamiento y la serialización contra la versión fijada. Noul entrega únicamente la probabilidad de sí, sin confidence adicional. Estas fórmulas resumen la distribución; no demuestran por sí mismas que esté calibrada. [Fórmulas de la referencia](https://docs.typesafe.ai/confidence).

El campo usage debe contar tokens realmente procesados por el servicio, documentando cómo se agregan cuando hay varias evaluaciones secuenciales o reintentos. Esos conteos no equivalen automáticamente a los recuentos ni a la facturación de Jev. Los límites, códigos de error, encabezados y convenciones de uso se probarán como parte del contrato, sin declarar interoperabilidad hasta pasar las pruebas.

### Bloqueos de compatibilidad completa

La referencia de APIMaster documenta hasta 64.000 tokens para la solicitud y 32.000 para estado más pregunta más larga; el proyecto existente usa un contexto total de 2.048. Por tanto, con la configuración actual **no se puede afirmar compatibilidad integral** con todos los límites de referencia; esta diferencia queda expresamente fuera del alcance acordado. Tampoco se implementa Box/visión. El alcance acordado es la compatibilidad del contrato de las tres primitivas dentro de un límite local publicado: no se exige igualar los límites de tokens ni Box/visión. Se documentarán de forma explícita las diferencias de capacidad, identificador de modelo, errores de límite, latencia y ausencia de paralelismo. Dividir, resumir o truncar no preserva automáticamente el significado ni constituye equivalencia.

Jev afirma usar una arquitectura y muestreo paralelo propios; Qwen es autoregresivo. Aunque se logre una forma de mensaje equivalente, la latencia, paralelismo, precisión, calibración y comportamiento de Jev no se heredan. Evaluar cada pregunta contra el mismo estado, aislar sus respuestas y ejecutar secuencialmente bajo una única instancia de modelo; medir el coste adicional. [Referencia APIMaster](https://apimaster.ai/docs/en/api/systemone), [referencia TypeSafe](https://docs.typesafe.ai/api/system-one).

### Ruta técnica para probabilidades

1. Comparar puntuación de secuencias completas de candidatos con alternativas viables sobre llama.cpp; controlar tokenización, longitud, plantilla, orden, variantes verbales y el evento de terminación. Un softmax de puntuaciones es una distribución del modelo, no calibración empírica.
2. Para Noul estimar las dos alternativas sí/no; para Choice, todas las claves/criterios; para Score, los niveles ordenados. Asegurar soporte completo, suma uno, desempates deterministas y validar cada respuesta antes de serializar. Evaluar el coste por número de candidatos y preguntas.
3. Ajustar calibradores con conjuntos de calibración separados para tipos y dominios cubiertos, conservar versión, alcance y datos de evaluación. Para Choice y Score comparar calibración multiclase; para Score comprobar también que el orden y la media preservan la semántica. No extrapolar calibración de un catálogo o dominio a preguntas arbitrarias.
4. Derivar confidence usando la fórmula publicada para cada tipo compatible, no equipararla a la probabilidad de acierto. Verificar casos límite y desempates con pruebas contra la referencia y el SDK elegido. Noul no incluye confidence separado.
5. Aplicar la política de revisión o abstención mediante el flujo o los errores definidos en el contrato. Las salidas numéricas solo se habilitan para configuraciones evaluadas; ante ausencia de calibración, fallar explícitamente en lugar de fabricar probabilidades.

**Comportamiento multipregunta propuesto:** validar toda la solicitud y el presupuesto de cada evaluación antes de comenzar; limitar explícitamente preguntas y tiempo total. Evaluar de forma independiente y secuencial, sin usar las respuestas anteriores como contexto. Ante fallo o plazo agotado, no presentar resultados parciales como completos. La política de atomicidad, los errores y cancelaciones se contrastarán con la versión objetivo antes de declararlos compatibles.

## Experiencia y blueprint ligero

1. Un integrador define una o varias preguntas Noul, Choice o Score y ejemplos con etiquetas esperadas.
2. El cliente envía estado y preguntas delimitados como datos; el servicio valida estructura por tipo, límites de cantidad, criterios y presupuesto real de tokens. Texto, objeto o arreglo se serializan de forma determinista; la política exacta debe especificarse.
3. Un único trabajador puntúa candidatos de cada pregunta de manera independiente y secuencial, aplica el calibrador versionado y deriva el resultado exigido por el contrato. El servicio valida tipo, distribución, rango y esquema; ante fallo informa error o revisión. No se promete paralelismo ni latencia constante al añadir preguntas.
4. El cliente enruta a revisión y registra el resultado humano cuando corresponda. Con suficientes datos separados se evalúan precisión, calibración y umbrales antes de habilitar automatización.

| Capa | Responsabilidad propuesta | Situación actual |
|---|---|---|
| Consumidor | Presentar estado y ejecutar o revisar la decisión. | Integración desconocida. |
| API | Contrato versionado, validación, identificación, límites de entrada, errores y métricas. | Nueva capacidad. |
| Orquestación | Cola acotada, una inferencia a la vez, plazos y política de revisión. | Nueva capacidad. |
| Inferencia | Integrar llama.cpp y Qwen 1,5 B con puntuación de candidatos y calibración. | El CLI actual usa generación secuencial y caché; no expone probabilidades calibradas ni esta interfaz. |
| Evaluación | Dataset, etiquetas, métricas, calibración y seguimiento. | No hay evaluación de clasificación específica. |
| Aislamiento | cgroup v2 para API, motor y descendientes; sin swap; sin red saliente por defecto. | Existe para el chat; hay que volver a medir el conjunto completo. |

Ruta preliminar: cliente → API local → validación → cola de capacidad 1 → motor residente → validación de salida → decisión o revisión. Se propone un solo modelo cargado y una ejecución activa; no arrancar un proceso con el modelo por petición. La frontera entre API y motor, el lenguaje y la arquitectura de procesos se decidirán tras medir memoria, no son una decisión aprobada.

## Memoria, latencia y seguridad

El límite de 2.000.000.000 bytes se aplica a **todo el servicio**, incluida la API, sus bibliotecas, cola, motor y procesos hijos; no se puede dar por cumplido a partir del chat. El margen observado en aquel entorno es de solo unos 83 MB y la caché de archivos era desconocida. Probar primero una API mínima y un motor residente dentro de un único cgroup con memory.max y memory.swap.max=0; leer memory.peak y memory.events desde el arranque hasta que termine el último proceso, con cargas, entradas límite y repeticiones. Si falla con el modelo de 1,5 B, reducir primero contexto o sobrecarga y volver a verificar calidad; si no cumple, informar que el objetivo no es viable con esa configuración. Otro modelo solo sería una alternativa de comparación, no un reemplazo silencioso del modelo solicitado. Sin datos, no se promete concurrencia ni un SLA.

Aplicar el máximo local configurado de 2.048 tokens por evaluación al total de estado serializado, instrucciones, criterios, plantilla y candidatos o salida reservada. Recalcularlo con el tokenizador real para cada pregunta y método de puntuación; el presupuesto útil concreto dependerá de la implementación y deberá medirse. Rechazar el exceso antes de inferir; no truncar silenciosamente. Definir tope de bytes, número y longitud de opciones y tamaño total de respuesta tras medir. La primera prueba mide CPU de referencia, p50/p95 de latencia total, tiempo a primer token, tokens/s, throughput y pico bajo carga; los 84–154 s anteriores corresponden a la entrada máxima del chat y no son latencia medida de esta API.

La exposición inicial propuesta es loopback sin red saliente; si se abre a otros equipos, añadir autenticación, autorización y TLS antes de exponerla. No registrar contenido ni datos personales por defecto. Tratar el estado como entrada no confiable y probar instrucciones maliciosas; los delimitadores y los esquemas no garantizan resistencia a prompt injection. Evitar que una respuesta del modelo ejecute comandos. Definir controles de acceso, retención, auditoría sin texto sensible y respuesta a errores antes de un piloto.

## Datos sintéticos y validación humana

Se parte sin dataset etiquetado. Los ejemplos sintéticos son un arranque para diseñar y depurar, no una prueba de calibración en el mundo real.

1. Elegir un dominio piloto y redactar instrucciones y criterios inequívocos para Noul, Choice y Score. Definir qué significan ambigüedad, falta de información y casos fuera de catálogo; para Score, describir niveles ordenados y reglas para empates.
2. Generar un inventario sintético diverso, con positivos, negativos, clases desbalanceadas, niveles ordinales, reformulaciones, contradicciones e intentos de alterar las instrucciones. Conservar origen, generador, versión, plantilla y procedencia; evitar información personal.
3. Separar por familias de escenarios antes de generar variaciones, de modo que versiones de un mismo caso no aparezcan entre conjuntos. Reservar desarrollo, calibración y prueba; no ajustar prompts, calibradores o umbrales con la prueba final.
4. Obtener etiquetas humanas independientes y ciegas a las predicciones; medir acuerdo, registrar desacuerdos y adjudicar con una guía explícita. Para tareas intrínsecamente ambiguas, registrar incertidumbre o distribución de anotadores en vez de forzar un falso consenso. Definir acceso y auditoría de las etiquetas.
5. Ajustar en desarrollo; calibrar únicamente en el conjunto de calibración; congelar versión de modelo, prompt, tokenizador y calibrador; evaluar una sola vez en prueba reservada. Medir Brier, log-loss y curvas de fiabilidad por primitiva, clase y segmento, con intervalos de confianza; complementar con exactitud/F1 y métricas ordinales de Score.
6. Antes de habilitar uso productivo o declarar calibración para un dominio, incorporar un conjunto independiente de ejemplos reales representativos y autorizados, con revisión humana y controles de privacidad. Medir deriva y recalibrar cuando cambien distribución, modelo, cuantización, plantilla o criterios. Datos sintéticos exclusivamente no justifican garantías sobre tráfico real.

Los tamaños de muestra, umbrales, costes de error y criterios de aceptación deben acordarse antes del experimento; no hay valores validados todavía. Si la calibración o la cobertura no alcanzan esos objetivos, el resultado es no apto para lanzamiento estricto, no una probabilidad de reemplazo.

## Evaluación y criterios de decisión propuestos

- Construir un conjunto etiquetado para cada primitiva y dominio real, con particiones de desarrollo, calibración y prueba independientes; incluir clases difíciles, abstención, datos fuera de distribución y entradas adversariales. Medir Noul como binario, Choice por clase y Score también con error ordinal (por ejemplo, MAE o kappa ponderado).
- Comparar contra reglas simples y, cuando existan, decisiones humanas. Medir exactitud y F1 por clase, matriz de confusión, cobertura, tasa de revisión y coste del error; medir p50/p95, fallos de esquema y memoria del proceso completo. Los objetivos numéricos se acordarán con el dueño del caso de uso.
- No interpretar la probabilidad de un token, el softmax entre etiquetas ni una confianza expresada por el modelo como probabilidad calibrada por defecto. Si se necesita automatización probabilística, evaluar un método sobre opciones completas y aplicar calibración con datos separados; medir Brier, log-loss y curvas de fiabilidad con intervalos y monitoreo de deriva.
- Activar decisiones automáticas solo para un caso, umbral y coste de error aceptados tras validación; de lo contrario devolver revisión. La calibración no elimina el error ni hace que la etiqueta sea verdadera.
- Probar el contrato ante opciones duplicadas, valores no permitidos, JSON inválido, contexto lleno, saturación, cancelación, caída del motor, límites de tiempo y prompt injection. Ninguna prueba de chat existente valida por sí sola esta API.

## Handoff, preguntas y trazabilidad

| Elemento | Resultado o estado |
|---|---|
| Oportunidad → problema | Decisiones estructuradas locales; ahorro operativo y privacidad aún por validar. |
| Ideas → concepto | Opción A como experimento inicial; B y C permanecen abiertas. |
| Hipótesis → evidencia | Aún no hay benchmark de clasificación, API, calibración ni memoria total del servicio. |
| Decisión → handoff | Recomendación preliminar; antes de implementar, acordar caso y convertir el concepto en requisitos y contrato. |

Preguntas: ¿cuál es el primer flujo y quién decide su uso? ¿Los 2 GB cubren servicio y procesos, como en el chat, o el dispositivo completo? ¿Qué latencia, volumen, lenguas y coste por error son aceptables? ¿Cómo se incorporarán casos reales autorizados después del arranque sintético, y quién revisará y adjudicará las etiquetas? ¿Qué versión concreta de API y, si aplica, SDK se fijará para las pruebas de compatibilidad de las tres primitivas? ¿Dónde se ejecutará y quién operará el servicio?
