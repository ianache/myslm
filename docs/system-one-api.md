# System One API — implementación en curso

El servicio local ofrece POST /v1/systemone para Noul, Choice y Score. Carga el modelo Qwen2.5-1.5B-Instruct Q4_K_M una sola vez, verifica su SHA-256 y exige cgroup v2 con memory.max ≤ 2.000.000.000 bytes y memory.swap.max = 0 antes de cargarlo. Solo escucha en 127.0.0.1. El chat previo permanece disponible.

**Estado:** sin un perfil revisado y validado, /readyz devuelve 503 y el endpoint estricto devuelve CALIBRATION_UNAVAILABLE. No existen aún etiquetas humanas ni evidencia de calibración para producción. Las pruebas de contrato cubren la validación y fórmulas en forma parcial; la compatibilidad con un SDK de referencia y la certificación completa de memoria están pendientes. Los perfiles sintéticos, aunque pasen sus pruebas, solo se admiten con --experimental y llevan la cabecera synthetic-reviewed-experimental; no demuestran calibración en tráfico real.

## Compilar

En Linux con OpenSSL de desarrollo y el motor instalado según el README principal:

    make api-build
    make api-test

En Docker Desktop, construir la imagen desde scripts/audit.Dockerfile y ejecutar el CMake documentado en el README. Para el ejecutable Linux resultante build-linux/system-one-api, una ejecución local controlada es:

    docker run --rm -it --network none --memory 2000000000 --memory-swap 2000000000 --user 1000:1000 -e MYLLM_USE_CURRENT_CGROUP=1 -e MYLLM_API_ENGINE_PATH=/work/build-linux/system-one-api --mount 'type=bind,source=D:\02-PERSONAL\01-PROJECTS\45-MyLLM,target=/work,readonly' --workdir /work myllm-dev:local python3 bin/system-one --model /work/models/qwen2.5-1.5b-instruct-q4_k_m.gguf

El contenedor no publica puertos al host; para consumo desde el host se necesita un diseño de red explícito, manteniendo el servicio y la conectividad dentro de los límites y controles del despliegue. El servidor no tiene autenticación ni TLS y no debe exponerse a una red compartida. El OpenAPI preliminar está en api/openapi.yaml. La cola se limita a cuatro conexiones pendientes y el motor rechaza una segunda inferencia activa; bajo saturación de la cola HTTP la biblioteca puede cerrar conexiones sin error JSON, por lo que OPS-03 sigue pendiente.

## Preparar y puntuar datos

Las semillas locales en datasets/system-one-seed-v2/ contienen 120 ejemplos por primitiva, SIN etiquetas ni revisiones; son un punto de partida y no alcanzan los tamaños propuestos de validación. Para crear un nuevo lote sin sobrescribir:

    python3 scripts/api_generate_synthetic.py --output datasets/nuevo --families 400 --variants 3

Los ejemplos son plantillas sintéticas repetitivas; revisa su diversidad y fugas semánticas antes de usarlos. En cada ejemplo, dos personas diferentes deben aportar sus propias anotaciones ciegas en annotations: [{"reviewer":"human:seudonimo1","label":0}, {"reviewer":"human:seudonimo2","label":0}]. Registrar label adjudicado, adjudicated=true y adjudicated_by="human:seudonimo". Noul usa 0 para falso y 1 para verdadero; Choice usa el orden de las claves; Score usa el índice de la lista. El archivo de ejemplo examples/system-one-dataset.template.json no tiene etiquetas.

La puntuación de investigación usa el mismo motor real, sin convertir logits en probabilidades certificadas. Debe ejecutarse en un cgroup limitado, con bin/system-one configurado; produce datos sensibles en el archivo de salida, que no debe compartirse sin revisión:

    python3 scripts/api_score_dataset.py --dataset datasets/nuevo/noul.json --model models/qwen2.5-1.5b-instruct-q4_k_m.gguf --engine build/system-one-api --output datasets/noul-scored.json

Se usa un solo proceso residente para todas las filas. El modo --experimental --research-score solo devuelve raw_log_scores etiquetados uncalibrated_research_only; --experimental --research-http habilita una ruta interna de investigación equivalente en loopback. No son endpoints compatibles ni calibrados y permanecen desactivados en el servidor normal. Para uso del lanzador heredado dentro del contenedor defina MYLLM_USE_CURRENT_CGROUP=1; fuera de Docker use MYLLM_CGROUP_PARENT delegado.

## Calibración y perfil

Copiar examples/system-one-threshold-decision.template.json a una ubicación local, revisar y completar la decisión de umbrales, alcance, procedencia, control de datos y hash del archivo puntuado. La decisión debe ser humana y previa a evaluar el test; el programa registra declaraciones, pero no autentica la identidad de quienes firman. Con datos revisados suficientes:

    python3 scripts/api_calibrate.py --scored datasets/noul-scored.json --output profiles/noul-v1 --decision datasets/decision.json --engine build/system-one-api

El pipeline separa familias, impide duplicados exactos entre particiones, ajusta temperatura solo en calibración y calcula métricas e intervalos en test. No garantiza detectar duplicados semánticos ni drift: se requiere revisión humana independiente. Un perfil queda ligado al hash del ejecutable, modelo, plantilla y pregunta; las evidencias se verifican por hash en el arranque. Los archivos de datos y perfiles son locales y están excluidos de Git. No modificar perfiles arbitrariamente ni tratarlos como prueba de identidad autenticada.

Cargar perfiles explícitamente con --profile profiles/noul-v1/profile.json; para perfiles sintéticos añadir --experimental. Cada pregunta necesita un perfil aplicable; si alguna no lo tiene se rechaza la solicitud completa. La puntuación de candidatos, las fórmulas y la estrategia de perfiles aún requieren evaluación del dominio y comparación contra SDK de referencia.

## Estado de pruebas

Las pruebas unitarias de esquema, fórmulas y fallo cerrado se ejecutan con make api-test. scripts/api_probe.py y scripts/api_memory_session.py miden cargas de investigación reales en cgroup; son evidencia parcial porque no hay un perfil humano válido ni una respuesta estricta calibrada. scripts/api_acceptance.py produce el estado de criterios y devuelve 1 mientras falte evidencia. El resultado anterior del chat no certifica este servidor. La ruta de carga HTTP interna no debe habilitarse en producción.


La prueba estructural opcional usa TypeSafe SDK 0.7.6 instalado de forma aislada en .tools/typesafe-sdk. Primero ejecutar scripts/api_unit_report.py dentro del entorno Linux de compilación para generar un fixture sintético; después ejecutar python scripts/api_sdk_check.py en el entorno donde se instaló el SDK. El informe reports/api-sdk.json demuestra únicamente que el SDK acepta la estructura de Noul, Choice y Score, no una respuesta HTTP calibrada.

La prueba scripts/api_token_check.py comprueba que un contexto muy superior al límite es rechazado y que una solicitud corta posterior se procesa; no comprueba el valor exacto de la frontera de 2.048 tokens. Los informes parciales de memoria no son equivalentes a MEM-01: el supervisor corre dentro del cgroup, las entradas no cubren el máximo, el estado de caché no está controlado y el endpoint medido es de investigación.
