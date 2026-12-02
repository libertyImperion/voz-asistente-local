# Mediciones y decisiones

Todo se midió el 02/12/2026 en un MacBook Pro con M1 Pro y 16 GB de memoria (macOS 27, Python 3.12, mlx-audio 0.6.9).

## 1. Por qué Qwen3-TTS y no Piper
Primero se probaron voces de **Piper**, con un efecto «metálico» y el ritmo más lento. Sonaban demasiado sintéticas.

Una muestra de referencia de voz de asistente sereno, medida con `medir/medir_voz.py`, mostró qué hace falta:

| | Referencia | Piper (la mejor) |
|---|---|---|
| Tono medio | 123 Hz | 143 Hz |
| Variación de tono (p10–p90) | 8,7 semitonos | 5,1 |
| Ritmo | 8,1 sílabas/s | 4,8 |
| Efecto metálico | no se aprecia | bastante |

Conclusión: lo que da carácter a la voz es una entonación natural, fluida y expresiva. No hacen falta efectos. Hacía falta un modelo neuronal moderno.

## 2. Crear la voz: VoiceDesign
Qwen3-TTS VoiceDesign crea una voz a partir de una descripción escrita, sin audio de nadie. Se generaron 8 voces (`disenar/voces_ejemplo.json`) y se midieron:

| Voz | Tono | Variación | Sílabas/s | Pausas |
|---|---|---|---|---|
| **G (voz 1, elegida)** | 114 Hz | 9,0 st | 7,6 | 0,54 s |
| D | 112 Hz | 8,0 st | 7,4 | 0,61 s |
| E | 109 Hz | 6,5 st | 7,8 | 0,82 s |
| C | 105 Hz | 9,5 st | 6,9 | 0,85 s |
| A, B, F, H | 86–96 Hz | — | — | — (demasiado graves) |

## 3. Fijar la voz: modelo Base
VoiceDesign **no mantiene la voz entre textos**: con la misma descripción y la misma semilla, tres frases distintas salieron a 144, 122 y 168 Hz.

Por eso, para el uso diario, el modelo **Base** repite la voz tomando como referencia `voces/voz1.wav` y su texto.

## 4. Modelo pequeño y temperatura
- Se eligió el **Base 0.6B en 4 bits** (1,71 GB) en vez del 1.7B (3,1 GB) para que el Mac apenas lo note.
- Con la temperatura por defecto (0.9), 1 de cada 10 frases se iba a otro tono (200 Hz).

Medido con `medir/estabilidad.py`:

| Temperatura | Tonos (10 frases cortas) | Fuera de 95–140 Hz |
|---|---|---|
| 0.9 | 200 122 128 126 111 135 115 132 119 129 | 1/10 |
| **0.6 (en uso)** | 107 113 114 121 106 117 110 119 114 108 | 0/10 |
| 0.4 | 119 104 119 122 114 119 108 114 108 116 | 0/10 |

En respuestas largas, a 0.6, salieron 134, 122, 133 y 107 Hz (media 124). Se queda 0.6 porque es estable y conserva más expresividad que 0.4.

## 5. Rendimiento del servicio

| | Resultado |
|---|---|
| Primera respuesta (abre el servicio) | unos 3 s de carga + 0,7 s hasta el primer sonido |
| Siguientes respuestas | primer sonido en unos 0,7 s; 1 s de voz se genera en unos 0,45 s |
| Memoria con el servicio abierto | 1,8 GB |
| CPU en reposo | 0 % |
| Inactividad | se cierra solo a los 30 min y libera la memoria |
| Corte (`pkill -x say`) | se para al momento; la siguiente respuesta funciona |
| Fallo del servicio | se detecta en 0,1 s y habla la voz de respaldo |

## 6. Por qué el lenguaje no es lo que pesa
El cálculo lo hace MLX, de Apple: código nativo en C++ y Metal que usa la GPU. Python solo coordina.

Reescribirlo en Swift o en C++ ahorraría unos 600 MB de disco del entorno de Python y un segundo al arrancar, pero no memoria ni cálculo.

Lo que aligera de verdad es esto:
- un modelo más pequeño;
- comprimido a 4 bits;
- generar solo al hablar;
- liberar la memoria cuando no se usa.

## 7. Por qué los modelos no están en este repositorio
GitHub no admite archivos de más de 100 MB, y los pesos pesan 1–2,4 GB por archivo. Además ya los publica mlx-community en Hugging Face.

`modelos.json` fija la revisión exacta y el sha256 de cada archivo, y `instalar.sh` los descarga y comprueba. Así cualquiera obtiene exactamente los mismos archivos.
