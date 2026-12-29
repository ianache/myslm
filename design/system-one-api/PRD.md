# PRD — MySLM System One API

Versión 0.1 · 28 de diciembre de 2026 · Borrador para revisión y desarrollo con Codex

[Especificación técnica](ReqSpec.md) · [Concepto de origen](../ideation/myslm-system-one-20261228/solution-concepts.md)

## 1. Resumen y objetivo

Crear un servicio HTTP local que utilice Qwen2.5-1.5B-Instruct GGUF Q4_K_M para responder preguntas Noul, Choice y Score sobre un mismo estado. El resultado debe respetar el contrato acordado con la referencia APIMaster/TypeSafe y contener probabilidades numéricas calibradas para el dominio y la configuración que hayan sido evaluados. El servicio completo, desde el arranque hasta el cierre de todos sus procesos, debe caber en **2.000.000.000 bytes de RAM**, sin swap; el sistema operativo queda fuera.

El resultado es una función de decisión para software de automatización. No ejecuta acciones por sí mismo. Una respuesta numéricamente válida no implica que sea correcta. La compatibilidad de contrato no implica equivalencia de calidad, latencia, paralelismo, entrenamiento ni calibración con Jev.

## 2. Antecedentes y evidencia

El repositorio ya contiene un chat en C++/llama.cpp y el modelo de 1,5 B. En tres pruebas del chat el mayor pico fue 1.917.231.104 bytes; su evaluación básica alcanzó 4/5. Esa evidencia corresponde al chat, no a este servicio. El margen observado es de unos 83 MB y la memoria atribuida incluye caché cuyo estado era desconocido. El código actual no expone API, puntuación de candidatos ni calibración. [README del MVP](../../README.md) · [Evidencias](../../evidence/).

APIMaster documenta POST /v1/systemone con state y questions nombradas; Noul devuelve probabilidad de sí, Choice una opción y distribución, y Score una posición sobre niveles ordenados. La referencia ofrece un contexto considerablemente mayor. Se ha acordado compatibilidad del contrato de estas tres primitivas con **límite local documentado**; no se exige igualar sus límites de tokens ni implementar Box/visión. [Referencia APIMaster](https://apimaster.ai/docs/en/api/systemone) · [API TypeSafe](https://docs.typesafe.ai/api/system-one).

## 3. Usuarios y problemas

- **Integrador de software:** necesita enviar estado y preguntas y recibir respuestas numéricas que respeten tipos y claves, sin parsear prosa libre.
- **Responsable de evaluación:** necesita preparar datos sintéticos, organizar revisión humana, medir calibración y saber para qué preguntas y dominio es válida.
- **Operador local:** necesita verificar que el servicio es privado, está listo y cumple el presupuesto de memoria, y diagnosticar errores sin registrar contenido sensible.
- **Revisor humano:** necesita etiquetar ejemplos de forma ciega, adjudicar discrepancias y revisar casos que no sean aptos para automatización.

El primer dominio y los responsables concretos aún no están definidos. Los ejemplos de soporte son ilustrativos, no datos de validación.

## 4. Alcance del MVP

**Obligatorio:**

1. POST /v1/systemone acepta un estado de texto o estructura JSON y preguntas Noul, Choice y Score nombradas, incluso mezcladas en una solicitud; devuelve answers por las mismas claves, model y usage, según el perfil de [ReqSpec](ReqSpec.md).
2. Noul devuelve la probabilidad de sí; Choice devuelve clave, probabilidades y confidence; Score devuelve score, legend, probabilidades y confidence. Las distribuciones, los rangos y las fórmulas son coherentes y se validan antes de responder.
3. Una única instancia residente del modelo procesa preguntas de forma independiente y secuencial. El estado se trata como dato no confiable. La puntuación de candidatos se basa en inferencia real; queda prohibido usar respuestas fijas, hashes o simulaciones en producción.
4. Se preparan datos sintéticos trazables y una interfaz de intercambio para revisión humana. Los calibradores se ajustan con datos separados del conjunto de prueba y están ligados a versión del modelo, cuantización, tokenizador, plantilla, primitiva y cobertura de pregunta/catálogo.
5. El servicio falla de forma explícita si falta un perfil de calibración aprobado para la configuración solicitada; nunca fabrica probabilidades ni presenta una distribución no calibrada como calibrada. La evaluación con datos sintéticos se identifica como experimental y no habilita producción.
6. Un lanzador aplica y verifica el límite de cgroup v2 y swap cero antes de cargar el servicio. La API, sus bibliotecas, motor, modelo y descendientes se incluyen en el mismo presupuesto. El servicio no se expone fuera de loopback ni realiza conexiones de red salientes en el perfil inicial.
7. Se entregan pruebas reproducibles de contrato, memoria, calidad y calibración, observabilidad sin contenido sensible, instrucciones para ejecutar y un informe que diferencie aprobado, fallido y pendiente.

**Fuera de alcance inicial:** Box/visión, igualar el contexto de referencia, inferencia paralela de preguntas, múltiples modelos residentes, entrenamiento desde cero, acciones externas y exposición remota. La afinación del modelo es una alternativa futura si el método inicial no cumple; no se sustituirá silenciosamente el modelo de 1,5 B.

## 5. Casos de uso

- **UC-01 · Noul:** un integrador pregunta si un mensaje solicita atención urgente; recibe la probabilidad de sí si existe un perfil aplicable y validado.
- **UC-02 · Choice:** el integrador proporciona un mapa de equipos y descripciones; recibe todas las probabilidades, la opción máxima y su confidence.
- **UC-03 · Score:** el integrador proporciona niveles ordenados; recibe la distribución, la leyenda y el promedio ponderado de índices, que puede ser fraccionario.
- **UC-04 · Solicitud mixta:** un cliente envía las tres preguntas sobre el mismo estado. El servicio prevalida la solicitud completa, evalúa cada pregunta de forma independiente y entrega todas las respuestas o un error explícito, sin confundir parciales con un éxito.
- **UC-05 · Preparación:** evaluadores generan ejemplos sintéticos, los dividen por familias y personas independientes revisan y adjudican etiquetas antes de ajustar y evaluar calibradores.
- **UC-06 · Operación:** si el límite no puede imponerse, el modelo falla, una entrada excede contexto o no existe calibración aplicable, el cliente recibe un diagnóstico estructurado y ninguna probabilidad inventada.

## 6. Requisitos y aceptación

| ID | Requisito de producto | Evidencia mínima |
|---|---|---|
| PR-01 | Aceptar solicitudes y producir las tres primitivas con claves y tipos del contrato acordado. | CT-01 a CT-06 y pruebas del cliente de referencia fijado. |
| PR-02 | Devolver probabilidades y resultados matemáticamente válidos y coherentes. | NUM-01 a NUM-05. |
| PR-03 | No declarar calibración sin perfil, dominio, muestras y evaluación independientes. | CAL-01 a CAL-06, manifiesto e informe. |
| PR-04 | Mantener el servicio completo por debajo de 2 GB y sin swap. | MEM-01: tres sesiones independientes y métricas cgroup. |
| PR-05 | Operar localmente, sin red saliente ni persistencia de contenido por defecto. | SEC-01 y trazas de ambos modos operativos. |
| PR-06 | Gestionar límites, saturación, fallos y parada sin respuestas falsas ni procesos huérfanos. | OPS-01 a OPS-04. |
| PR-07 | Permitir reproducir modelo, configuración, resultados y decisiones de aceptación. | REP-01: manifiestos, datos permitidos, métricas y revisión vinculados por hash. |
| PR-08 | Proteger el chat existente y su flujo de uso. | REG-01: pruebas existentes y nuevas sin degradación no documentada. |

Los criterios técnicos concretos y los valores iniciales propuestos se detallan en ReqSpec. Los umbrales estadísticos, tamaños de muestra y límites operativos propuestos son valores de trabajo; deben quedar aceptados antes de declarar el servicio apto para el dominio. Si no existe evidencia suficiente, el resultado es **pendiente**, no aprobado.

## 7. Datos, calibración y uso responsable

Se parte sin datos etiquetados. Crear ejemplos sintéticos diversos para cada primitiva, con generación reproducible y sin datos personales. Separar por familia de escenario **antes** de producir variantes para evitar fugas. Etiquetadores independientes y ciegos a las predicciones revisan cada ejemplo; se conserva acuerdo y adjudicación. Desarrollo, calibración y prueba final son conjuntos independientes. El modelo, la plantilla, el orden de candidatos y el calibrador se congelan antes de evaluar la prueba final.

La calibración sobre sintéticos solo permite una conclusión sobre esa distribución experimental. Para habilitar producción se requiere un conjunto independiente de datos reales representativos y autorizados, revisión humana, evaluación de deriva y aceptación de umbrales por el responsable. Sin ello se permite desarrollo y evaluación local claramente etiquetados, no una garantía de calibración en tráfico real. Las métricas incluyen Brier, log-loss y fiabilidad con intervalos, además de precisión/F1 y error ordinal según el tipo.

## 8. Restricciones y decisiones abiertas

- Presupuesto: 2 GB decimales para todos los procesos de la aplicación; Linux x86-64/cgroup v2 como referencia. El requisito no cubre la RAM total del equipo ni equivale a una garantía en otra plataforma.
- Modelo: revisión y SHA-256 del manifiesto existente. Contexto inicial de 2.048 tokens por evaluación, incluyendo plantilla y candidato; el límite útil se calcula con el tokenizador real.
- Una ejecución activa; cola acotada y sin promesa de p95, throughput ni tiempo de respuesta hasta medir la API.
- Exposición inicial: loopback. Acceso remoto, TLS, autorización multiusuario y operación multiinquilino requieren alcance y diseño posteriores.
- Preguntas abiertas: dominio y propietario; versión exacta del contrato/SDK y sus fixtures; criterios y umbrales de calibración aceptados; tamaño de datasets; límites locales de cuerpo/cola; disponibilidad de ejemplos reales y revisores. Las decisiones por defecto propuestas para desarrollo no son aceptación humana ni evidencia de calidad.

## 9. Criterios de lanzamiento

**MVP técnico:** PR-01, PR-02, PR-04 a PR-08 y CAL-01 a CAL-05 pasan con evidencia para al menos un perfil sintético revisado; sus limitaciones se etiquetan claramente y ninguna salida sin perfil válido se presenta como calibrada. Sin revisiones humanas o umbrales aceptados, la aceptación técnica queda pendiente aunque el código pueda ejecutarse en modo de pruebas. **Producción para un dominio:** además, PR-03 pasa en datos reales representativos, umbrales y riesgo aceptados por el responsable, y se verifica de nuevo la memoria para la configuración exacta. Si un gate no puede medirse, registrar motivo, reproducción y estado pendiente; no usar el certificado del chat para aprobar la API.

## 10. Fuentes y trazabilidad

Fuentes: [Concepto](../ideation/myslm-system-one-20261228/solution-concepts.md), [APIMaster System One](https://apimaster.ai/docs/en/api/systemone), [TypeSafe API](https://docs.typesafe.ai/api/system-one), [Noul](https://docs.typesafe.ai/primitives/noul), [Choice](https://docs.typesafe.ai/primitives/choice), [Score](https://docs.typesafe.ai/primitives/score) y [confidence](https://docs.typesafe.ai/confidence). Consultadas el 28-12-2026. La página de APIMaster es una integración de terceros; la compatibilidad debe verificarse contra una instantánea y versión de SDK fijadas, no inferirse de estos documentos.
