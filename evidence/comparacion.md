# Comparación parcial de modelos

Ambas pruebas se ejecutaron sin red en Linux WSL2 dentro de cgroups con memory.max=1.999.998.976 bytes y memory.swap.max=0. Las pruebas no constituyen la certificación completa de M01. La caché de archivos es desconocida.

| Modelo | Pico de memoria | Eventos OOM | Calidad básica |
|---|---:|---:|---|
| Qwen2.5 0,5 B Q4_K_M | 635.457.536 bytes | 0 | Fallido: las respuestas de ciudad y traducción añadieron texto; el resumen fue de dos frases. |
| Qwen2.5 1,5 B Q4_K_M | 1.900.072.960 bytes | 0 | 4/5, con revisión manual de resumen y cortesía. La traducción añadió texto y no cumple la comparación exacta. |

El margen observado del modelo 1,5 B hasta el límite efectivo es de 99.925.016 bytes, por lo que no debe suponerse que otras cargas o condiciones se mantendrán dentro del límite. Las pruebas se ejecutaron bajo cargas simultáneas distintas; no son comparables en velocidad. Resultados literales: container-smoke.json y container-smoke-1.5b.json.

## Sesiones prolongadas del modelo de 0,5 B

Se lanzaron tres contenedores simultáneos; cada conversación agotó su límite de 1.800 segundos antes de completar la prueba. Posteriormente, las tres pruebas de estrés generaron 256 tokens y terminaron con código 0. Los picos registrados fueron 160.268.288, 200.204.288 y 615.133.184 bytes; las tres registraron swap 0 y ningún evento OOM. La caché del archivo se compartió entre contenedores, por lo que estos picos no deben interpretarse por separado como el coste total del modelo. El timeout impide verificar los 30 turnos y recortes. Consulte session-1.json, session-2.json y session-3.json.

## Nuevas sesiones con caché incremental

Con Qwen2.5 1,5 B se ejecutaron secuencialmente tres sesiones aisladas y cada una pasó los controles de memoria, 30 turnos, entrada de 1.792 tokens, recorte, reinicio y generación forzada de 256 tokens. Los picos fueron 1.917.231.104, 1.917.194.240 y 1.916.977.152 bytes; no hubo swap ni eventos OOM. Se rechazó una entrada de 1.793 tokens. La caché produjo las mismas respuestas que el modo sin caché en la conversación de control. Una inspección con GDB comprobó que el prompt real posterior a /reset excluía la clave sintética. Las trazas de ambos modos no registraron llamadas de red. La calidad del ejecutable actual fue 4/5; el caso de traducción añadió texto.

Estos resultados corresponden al ejecutable con SHA-256 550677629f4c7b2a202097bb8a2f92a34c50113edf72ab8224710652876cc74c, al modelo con SHA-256 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e y a la plataforma indicada en los informes.
