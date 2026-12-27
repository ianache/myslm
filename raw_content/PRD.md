# Asistente local en español con un límite de 2 GB de RAM

Versión 0.1 · Propuesta de MVP para Codex · Ver [ReqSpec](ReqSpec.md)

## Decisión de producto

El usuario debe poder conversar en español desde una terminal sin enviar datos fuera de su equipo. El requisito confirmado es que el LLM se ejecute con un máximo de **2 GB de RAM**. El objetivo del MVP es demostrar que se puede sostener una conversación útil dentro de ese límite.

## Supuestos que afectan al alcance

- Se interpreta 2 GB como 2 000 000 000 bytes para la aplicación completa y sus procesos auxiliares durante la inferencia, desde el arranque hasta el cierre. El sistema operativo queda fuera. Si el equipo entero tiene 2 GB, hará falta medir la memoria disponible en ese dispositivo y reducir el presupuesto de la aplicación.
- Se toma Linux x86-64 con CPU, un usuario y una conversación a la vez como plataforma de referencia. El hardware definitivo sigue pendiente.
- Se adapta un modelo existente. Se permite preparar el equipo con conexión y se exige operación sin red una vez instalado.
- Se prioriza una interfaz de terminal. El caso de uso inicial es conversación general breve en español.

## Experiencia mínima

1. Una persona instala el programa y prepara un modelo local siguiendo la guía. Puede verificar su integridad antes de usarlo.
2. Sin conexión, abre el chat, solicita un resumen breve y pide que se reformule. El asistente usa el intercambio anterior.
3. Si se aproxima al límite de contexto, recibe un aviso cuando se retiran turnos antiguos. Puede borrar la conversación o salir.
4. Un evaluador ejecuta una prueba reproducible y obtiene el pico de RAM, las respuestas generadas y el resultado de cada criterio de aceptación.

## Criterios de lanzamiento

| Prioridad | Resultado | Evidencia |
|---|---|---|
| Obligatoria | La aplicación completa funciona dentro de 2 GB sin swap ni cierres por memoria | M01 |
| Obligatoria | Genera respuestas reales sin red y conserva el contexto reciente | F01, F02 |
| Obligatoria | Gestiona entradas largas, errores y cierre sin perder el control de la sesión | F03, F04 |
| Obligatoria | Resuelve al menos 4 de 5 ejercicios básicos en español | Q01 |
| Obligatoria | Las pruebas pueden repetirse con el mismo modelo y configuración | R01 |
| Deseable | El pico de RAM queda por debajo de 1 200 000 000 bytes | M01 |

Los umbrales de calidad y el objetivo de 1,2 GB son propuestas iniciales. Se registrará la velocidad sin fijar un mínimo hasta conocer el procesador de destino.

## Límites y riesgos

Quedan fuera del MVP el entrenamiento, la API web, la interfaz gráfica, los agentes, la memoria persistente y la concurrencia. Un modelo pequeño puede inventar datos y fallar instrucciones complejas. La guía debe advertirlo. Los cinco ejercicios validan funciones básicas y no acreditan competencia general en español.

Si falla la memoria, reducir primero el tamaño de lote y volver a medir. Si falla la calidad, evaluar otro modelo compatible con el mismo presupuesto y repetir todas las pruebas. Documentar cualquier cambio y conservar los resultados anteriores.
