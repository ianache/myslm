# MySLM: asistente local en español

MVP para CPU, sin conexión y con un máximo de **2.000.000.000 bytes** para el grupo de procesos de la aplicación; el sistema operativo no está incluido. El modelo seleccionado es Qwen2.5-1.5B-Instruct GGUF Q4_K_M. Usa una ventana de 2.048 tokens, reserva 256 para la respuesta, lote 128, dos hilos y selección codiciosa. El modelo puede inventar información o fallar instrucciones.

En Linux x86-64 con Docker Desktop/WSL2 se realizaron tres sesiones independientes con 30 turnos, entrada máxima, recorte, reinicio y estrés de 256 tokens. El mayor pico observado fue **1.917.231.104 bytes**, sin swap ni eventos OOM. La caché de archivos era desconocida; el margen observado es de unos 83 MB, por lo que no se garantiza el mismo resultado con otro modelo, compilación o carga. La evaluación básica obtuvo 4/5. Las evidencias sintéticas están en evidence/ y los informes generados localmente en reports/.

## Preparación

Requiere Linux x86-64, Git, Python 3, CMake, compilador C++17 y cgroup v2 con controlador de memoria. Los pesos y el código de terceros no se incluyen en Git. Con conexión, desde la raíz:

    git clone --branch b5046 --depth 1 https://github.com/ggml-org/llama.cpp.git vendor/llama.cpp
    git -C vendor/llama.cpp rev-parse HEAD
    mkdir -p models
    curl -L --fail -o models/qwen2.5-1.5b-instruct-q4_k_m.gguf https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/91cad51170dc346986eccefdc2dd33a9da36ead9/qwen2.5-1.5b-instruct-q4_k_m.gguf
    sha256sum models/qwen2.5-1.5b-instruct-q4_k_m.gguf
    make build
    make test

El commit esperado de llama.cpp es 74d4f5b041ad837153b0e90fc864b8290e01d8d5 y el SHA-256 del GGUF es 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e. No continúe si no coinciden. Las fuentes, revisiones y licencias de motor y modelo figuran en models/manifest.json. El chat no descarga datos.

## Ejecución con cgroup delegado

Con un cgroup v2 delegado al usuario y el controlador de memoria habilitado, defina su ruta y ejecute:

    export MYLLM_CGROUP_PARENT=/ruta/al/cgroup/delegado
    ./bin/chat --model ./models/qwen2.5-1.5b-instruct-q4_k_m.gguf
    ./bin/chat --model ./models/qwen2.5-1.5b-instruct-q4_k_m.gguf --prompt '¿Cuánto es 7 más 8?'

El lanzador crea un grupo hijo, impone el límite y desactiva swap antes de cargar el motor. Falla si no puede imponerlos. La delegación depende de la distribución; no es necesario ejecutar el chat como administrador. El historial vive solo en memoria. Use /reset y /exit. Las líneas de más de 64 KiB y las entradas que exceden el presupuesto de tokens se rechazan; cuando hace falta se eliminan turnos completos y se avisa. En consulta única stdout contiene la respuesta y stderr los diagnósticos.

## Docker Desktop en Windows

Para construir la imagen de herramientas de auditoría y compilar Linux en el proyecto montado en D:

    docker build -f scripts/audit.Dockerfile -t myllm-audit:local scripts
    docker run --rm --mount 'type=bind,source=D:\02-PERSONAL\01-PROJECTS\45-MyLLM,target=/work' --workdir /work myllm-audit:local cmake -S . -B build-linux -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF
    docker run --rm --mount 'type=bind,source=D:\02-PERSONAL\01-PROJECTS\45-MyLLM,target=/work' --workdir /work myllm-audit:local cmake --build build-linux -j 2

El siguiente comando impone el límite antes de iniciar el lanzador. Este verifica el cgroup heredado y falla si no está limitado; el chat corre sin privilegios y sin red:

    docker run --rm -it --network none --memory 2000000000 --memory-swap 2000000000 --user 1000:1000 -e MYLLM_USE_CURRENT_CGROUP=1 -e MYLLM_ENGINE_PATH=/work/build-linux/chat-engine --mount 'type=bind,source=D:\02-PERSONAL\01-PROJECTS\45-MyLLM,target=/work,readonly' --workdir /work myllm-audit:local python3 bin/chat --model /work/models/qwen2.5-1.5b-instruct-q4_k_m.gguf

Ajuste la ruta de montaje si el proyecto está en otro lugar. No habilite MYLLM_USE_CURRENT_CGROUP si el entorno no impone previamente el límite y swap cero.

## Reproducir la aceptación

La especificación completa está en raw_content/ReqSpec.md. Desde el contenedor de auditoría, ejecute de forma **secuencial**, cada vez con un contenedor nuevo, red desactivada y las opciones de memoria anteriores, python3 scripts/cert_session.py 1, luego 2 y luego 3. Esas sesiones registran el pico y eventos cgroup, entrada de 1.792 tokens, rechazo de 1.793, 30 turnos, recorte, reinicio y 256 tokens de estrés. La entrada máxima puede tardar varios minutos en CPU.

En contenedores limitados y sin red, ejecute también scripts/cache_validation.py, scripts/functional_check.py, scripts/quality_check.py, scripts/network_check.py y scripts/prompt_inspect.py. El último usa GDB para inspeccionar únicamente mensajes sintéticos. Ejecute scripts/launcher_check.py en un contenedor sin límite para verificar que el lanzador se niega a iniciar; esta prueba no carga el modelo. Revise manualmente el resumen y la cortesía y registre sus respuestas en reports/quality-review.json. Ejecute scripts/environment_report.py con el repositorio limpio y un commit para registrar CPU, memoria disponible en la VM, kernel, revisiones y hashes. Los scripts de contenedor usan la ruta /work y escriben evidencias en reports/.

Finalmente, desde la raíz:

    make acceptance MODEL=./models/qwen2.5-1.5b-instruct-q4_k_m.gguf

El comando solo devuelve éxito si todos los criterios están aprobados con evidencias ligadas al modelo, ejecutable y lanzador actuales. Los informes de ejecución se excluyen de Git; evidence/ conserva una instantánea de las pruebas sintéticas. La certificación se limita a la configuración y plataforma medidas.

## API System One

La API de decisiones está en desarrollo. Consulta [su guía](docs/system-one-api.md) para compilarla, preparar revisión humana y consultar los criterios pendientes. Las mediciones históricas del chat no certifican la API.
