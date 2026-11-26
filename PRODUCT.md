# Producto: Mesa de triage

## Qué es

Una app local en Streamlit que convierte reportes de bugs escritos por usuarios,
soporte o QA en fichas estructuradas: título, categoría, severidad, componente,
confianza, información faltante, pasos de reproducción y una respuesta sugerida.

El proyecto es la entrega del 30% de *Aplicaciones de Inteligencia Artificial*
(INACAP, Primavera 2026). El objetivo no es "usar un LLM", sino demostrar una
mejora medible contra una línea base de reglas y contra etiquetas humanas.

## Para quién

- Un equipo de desarrollo pequeño que recibe reportes desordenados.
- Un docente o evaluador que necesita ver el antes y el después con datos reales.
- Una persona que quiere probar el flujo sin API key, con el mock offline.

## Trabajo principal

1. Pegar un reporte tal como llegó.
2. Redactar datos personales antes de llamar al modelo.
3. Obtener una ficha validada con Pydantic.
4. Revisar, guardar y seguir conversando sobre el ticket.
5. Comparar modelos contra 30 casos etiquetados a mano.

## Superficies

| Superficie | Qué resuelve |
|---|---|
| Mesa | Entrada del reporte, ficha, respuesta sugerida y conversación. |
| Cola | Historial de fichas guardadas, filtros, detalle y estado. |
| Calibración | Corridas de evaluación, métricas y comparación de modelos. |
| Guía | Configuración, demo y límites del proyecto. |
| Configuración | Proveedor, modelo, API key, fallback y privacidad, en un diálogo aparte. |

## Verdad y límites

- El mock es una línea base de reglas, no un LLM.
- La redacción de PII es best-effort, no una garantía.
- Por defecto solo se guarda el texto redactado.
- Es mono-usuario, con SQLite local.
- No se integra con Jira, GitHub ni un helpdesk.
- La decisión final siempre es humana.
- Los free tiers tienen límites y modelos que cambian.

## No objetivos

- Inventar métricas, clientes o testimonios.
- Cerrar, asignar o priorizar tickets sin revisión.
- Prometer una precisión que el set de 30 casos no pueda sostener.
- Reemplazar el juicio del equipo con una etiqueta del modelo.
