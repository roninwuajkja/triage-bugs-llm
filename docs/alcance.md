# Alcance del proyecto — Triage de bugs con LLM

## Problema

Los equipos de desarrollo reciben reportes de bugs por correo, chat, formularios y tickets. Muchos llegan incompletos: sin pasos para reproducir, sin entorno, sin resultado esperado o sin frecuencia. El triage manual consume tiempo de personas senior, es repetitivo y poco consistente entre integrantes. El resultado es más ida y vuelta con el usuario, priorización subjetiva y bugs que se escapan.

## Usuarios

- **Soporte N1:** recibe el reporte y necesita responder rápido con una solicitud de información clara.
- **QA:** necesita un ticket reproducible y clasificado.
- **Tech lead:** necesita priorizar por severidad e impacto.
- **Equipo de desarrollo:** necesita un resumen accionable y el componente afectado.

## Propuesta de valor

Convertir un reporte desordenado en un ticket estructurado en segundos, con:

- clasificación consistente (categoría, severidad, componente),
- detección de información faltante,
- pasos tentativos de reproducción,
- una respuesta sugerida para el usuario,
- revisión humana obligatoria antes de asignar o cerrar.

## Alcance del MVP

### Incluye

- Formulario público para enviar un reporte de texto.
- Redacción de PII antes de enviar al modelo.
- Llamada a un LLM con salida JSON validada.
- Taxonomía cerrada de categoría, severidad y componente.
- Historial local en SQLite.
- Respuesta sugerida al usuario.
- Evaluación con 30 casos etiquetados.
- Comparación de modelos con accuracy, latencia y costo.
- Modo offline con reglas (`mock`) como línea base.

### No incluye

- Integración con Jira, GitHub, Zendesk o correo.
- Asignación automática de responsables.
- Cierre automático de tickets.
- Multiusuario, roles o autenticación.
- Fine-tuning de modelos.
- Procesamiento de imágenes o capturas (queda como mejora).
- Detección de duplicados.
- Despliegue en producción.

## Métricas

| Métrica | Cómo se mide | Meta inicial |
|---|---|---|
| Accuracy de categoría | Predicción vs etiqueta manual en 30 casos | ≥ 80% |
| Accuracy de severidad | Predicción vs etiqueta manual | ≥ 80% |
| Exact match | Categoría + severidad + componente correctos | ≥ 60% |
| Tiempo de triage | Cronómetro, manual vs asistido | Reducción ≥ 50% |
| Completitud del reporte | % de tickets con la información mínima | Aumento ≥ 30% |
| Costo por 1.000 tickets | Tokens × precio + revisión | Medir; free tier = 0 marginal |
| Tasa de revisión humana | % de tickets marcados para revisión | 100% en P0/P1 |

Las metas son orientativas: se ajustan después de la primera corrida.

## Riesgos y mitigaciones

| Riesgo | Impacto | Mitigación |
|---|---|---|
| El modelo inventa categorías o datos | Ticket incorrecto | Taxonomía cerrada, Pydantic, `confidence`, revisión humana |
| Se filtran datos personales | Privacidad | Redacción previa, retención mínima, logs redactados |
| El proveedor cambia precios o límites | Costo/operación | Proveedor configurable, fallback local, medir costo por caso |
| Dependencia de un solo proveedor | Disponibilidad | Interfaz OpenAI-compatible, Ollama local |
| Sesgo con ciertos usuarios o dialectos | Clasificación injusta | Set variado, revisión humana, auditoría por categoría |
| El set de 30 casos es pequeño | Métricas frágiles | Ampliar a 100 casos y reportar intervalo de confianza |
| La demo depende de internet | Presentación | Modo `mock` y capturas de respaldo |

## Reparto de las tres etapas

| Etapa | Responsable | Evidencia principal |
|---|---|---|
| 1. Viabilidad y uso responsable | Integrante 1 | `docs/informe.md` (sección 3), `docs/etapa1_checklist.md` |
| 2. Selección y fundamentación técnica | Integrante 2 | `docs/informe.md` (sección 4), `docs/etapa2_plantilla.md`, `eval/results/` |
| 3. Implementación y resultados | Integrante 3 | `app.py`, `triage/`, `tests/`, `eval/`, `docs/guion_demo.md` |

Todos deben conocer el proyecto completo. La defensa incluye preguntas cruzadas.

## Demo en 5 minutos

1. Mostrar un reporte desordenado con email y RUT.
2. Mostrar la redacción de PII antes del envío.
3. Triar con `mock` y luego con un modelo real.
4. Abrir el JSON validado y el ticket guardado.
5. Mostrar la tabla de comparación de modelos.
6. Cerrar con el antes/después: tiempo, completitud y accuracy.

## Criterio de éxito

El proyecto se considera exitoso si:

- la app funciona de punta a punta con al menos un proveedor real,
- el set de 30 casos se evalúa con 2-3 modelos,
- se reportan métricas antes/después sin inventar cifras,
- se explican los riesgos y las medidas de uso responsable,
- la demo se puede reproducir sin depender de la suerte de una sola llamada.
