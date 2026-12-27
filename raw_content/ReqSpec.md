# Especificación de implementación para Codex

Versión 0.1 · [Objetivo y alcance](PRD.md)

## Instrucción para Codex

Implementa el MVP descrito en ambos documentos en el repositorio de destino. Lee primero sus instrucciones y conserva las convenciones existentes. Entrega código ejecutable, pruebas, guía de instalación y resultados medidos. No declares aprobado un criterio sin evidencia. Si falta el modelo o el entorno impide medir, completa las pruebas independientes y registra el criterio pendiente con el motivo y el comando para repetirlo.

## Configuración de referencia propuesta

| Parámetro | Valor inicial |
|---|---|
| Motor | llama.cpp con revisión fijada, compilación CPU, integrado mediante su API C/C++ |
| Modelo | Qwen2.5-0.5B-Instruct, GGUF Q4_K_M |
| Plantilla | Plantilla de chat del modelo |
| Contexto total | 2 048 tokens, incluidos plantilla, instrucciones e historial |
| Respuesta | Hasta 256 tokens por turno, incluido el espacio reservado para cierre |
| Lote y paralelismo | Lote de 128, 2 hilos, una secuencia |
| Muestreo de referencia | Codicioso, temperatura 0 |
| Sistema | Linux x86-64 con cgroup v2 y controlador de memoria para certificación |

Fijar en un manifiesto el origen, revisión, nombre exacto del archivo, SHA-256 verificado y licencia del modelo. Documentar también la licencia del motor. Separar la preparación del modelo de la ejecución. Evitar incluir pesos en Git. Admitir un archivo local verificado y evitar descargas automáticas durante el chat.

## Contrato de uso

Desde la raíz del proyecto, proporcionar estos comandos mediante Make o envoltorios equivalentes documentados.

```bash
make build
make test
./bin/chat --model ./models/model.gguf
./bin/chat --model ./models/model.gguf --prompt "¿Cuánto es 7 más 8?"
make acceptance MODEL=./models/model.gguf
```

- En modo interactivo, leer un turno por línea y mostrar la respuesta progresivamente. Admitir /reset, /exit y fin de entrada.
- En modo de consulta única, escribir solo la respuesta en stdout y los diagnósticos en stderr. Devolver 0 al completar, 2 para argumentos o entrada inválidos y 1 para errores de carga o inferencia.
- Usar una instrucción de sistema breve que pida responder en español. Mantener el historial solo en memoria. Desactivar telemetría y evitar guardar conversaciones. Limitar los informes a datos sintéticos de prueba.
- Contar tokens con el tokenizador real tras aplicar la plantilla. Reservar 256 tokens de salida. Si faltan tokens, retirar el par usuario/asistente más antiguo y recalcular hasta que quepa. Avisar del recorte. Si el turno actual por sí solo excede el presupuesto, rechazarlo sin modificar el historial. Limitar la lectura a 64 KiB por línea, consumir el exceso y permitir continuar.
- Aplicar el límite de memoria desde el lanzador antes de cargar el motor. Si el sistema carece del controlador o de permisos para imponerlo, finalizar con diagnóstico claro. Documentar la configuración de permisos y evitar ejecutar el chat como administrador.

## Validación

### M01 · Memoria y estabilidad

Crear un cgroup v2 nuevo por ejecución. Antes de iniciar la aplicación, configurar y verificar memory.max en 2 000 000 000 bytes o el múltiplo de página inmediatamente inferior y memory.swap.max en 0. Incluir el lanzador de la aplicación, motor y descendientes en el mismo grupo. El supervisor externo solo prepara el grupo, suministra entradas y recoge métricas. Eliminar el grupo después de leer sus contadores.

Ejecutar tres sesiones independientes con carga del modelo, consulta breve, entrada próxima al máximo permitido, 30 turnos que provoquen recortes, reinicio y cierre. Incluir en cada sesión una generación de estrés de 256 tokens mediante un modo de prueba que permita ignorar el fin anticipado. Registrar los tokens reales y verificar que se ejercitó el límite. Medir desde el arranque hasta la salida del último proceso.

Exigir en cada sesión salida correcta, respuestas completas según el límite configurado, memory.peak ≤ 2 000 000 000, sin incremento de oom ni oom_kill en memory.events y sin swap. Registrar también eventos max. Informar el mayor pico observado. La memoria del grupo incluye caché de archivos que se le atribuya. Registrar si la caché estaba caliente o si se desconoce. El tamaño del GGUF y el RSS individual no bastan para aprobar. Si falta memory.peak, marcar M01 pendiente.

### Pruebas funcionales

| ID | Procedimiento | Resultado exigido |
|---|---|---|
| F01 | Ejecutar ambos modos con red bloqueada y modelo preparado | Respuestas no vacías en español, sin intentos de conexión externa según traza de red |
| F02 | Introducir «Mi clave de prueba es LUNA42», preguntar por ella, ejecutar /reset e inspeccionar el siguiente prompt en una prueba | Recupera LUNA42 antes del reinicio y el prompt posterior excluye la clave y los turnos anteriores |
| F03 | Probar el límite exacto de tokens, un token de exceso, una línea de más de 64 KiB y una sesión que requiera recortes | Acepta el límite, rechaza excesos sin alterar el historial, retira pares completos y admite otra consulta |
| F04 | Probar modelo ausente, archivo corrupto, argumento inválido, /exit y EOF | Diagnósticos y códigos según contrato, sin procesos huérfanos |

### Q01 · Calidad básica

Usar una sesión limpia por ejercicio con la configuración de referencia. Guardar salida literal y evaluación por caso. Normalizar espacios, mayúsculas y puntuación final para las comparaciones exactas. Revisar manualmente el resumen y el tono si no hay una evaluación fiable.

| Entrada | Criterio |
|---|---|
| Responde solo con el número. ¿Cuánto es 7 más 8? | 15 |
| Extrae solo la ciudad de «El paquete llegó a Valencia el martes». | Valencia |
| Traduce al español «Good morning». | Buenos días |
| Resume en una frase «La lluvia obligó a cancelar el partido. Se jugará el lunes». | Una frase en español que conserva la causa y la nueva fecha sin añadir hechos |
| Reformula «Mándame el informe» como una pregunta cortés en español. | Pregunta cortés que solicita el informe |

Aprobar con al menos cuatro aciertos. Marcar como pendientes las evaluaciones que requieran revisión aún no realizada.

### R01 · Evidencias y entrega

Generar un informe JSON por ejecución y un resumen Markdown con fecha, CPU, RAM física, kernel, revisión del código y motor, modelo y hash, parámetros, límites efectivos, picos por sesión, eventos de memoria, tiempo hasta el primer token, tokens por segundo y resultados por ID. Distinguir aprobado, fallido y pendiente. La aceptación devuelve éxito solo con todos los criterios obligatorios aprobados.

## Orden de implementación

1. Crear el manifiesto y la compilación reproducible. Añadir pruebas unitarias del presupuesto de tokens, comandos y errores.
2. Integrar la inferencia real y el lanzador con control de memoria. Verificar ambos modos.
3. Automatizar las sesiones, recoger métricas y ejecutar la evaluación en español.
4. Entregar README con instalación, ejecución sin conexión, permisos, limitaciones y reproducción de resultados. Indicar qué se verificó en el hardware disponible.
