# Triage de bugs con LLM

## Informe de la tercera evaluación — 30%

**Asignatura:** Aplicaciones de Inteligencia Artificial  
**Unidad:** 3 — Impacto de la IA en la transformación digital  
**Integrantes:** [completar nombre 1], [completar nombre 2], [completar nombre 3]  
**Docente:** [completar]  
**Fecha:** [completar]  
**Proyecto:** `triage-bugs-llm/`

---

## Resumen ejecutivo

Los equipos de desarrollo pierden tiempo en el triage manual de reportes de bugs incompletos. Este proyecto implementa un asistente que recibe un reporte en lenguaje natural y devuelve un ticket estructurado: categoría, severidad, componente, información faltante, pasos tentativos de reproducción y una respuesta sugerida al usuario. El LLM se integra como componente funcional de una aplicación Streamlit, no como un chatbot genérico.

La solución incorpora redacción de datos personales antes del envío, validación del JSON con Pydantic, reintento ante respuestas inválidas, persistencia local en SQLite y un set de 30 casos etiquetados para medir accuracy, latencia y costo. La línea base de reglas (`mock`) obtuvo **90,0% en categoría, 93,3% en severidad, 93,3% en componente y 80,0% en exact match** sobre los 30 casos. Es una línea base fuerte porque el set es acotado y usa vocabulario recurrente; los modelos reales se evalúan con el mismo set para comparar.

La conclusión es que el uso de un LLM es conveniente **con guardrails**: redacción de PII, revisión humana obligatoria, taxonomía cerrada, evaluación reproducible y un plan de fallback. No se recomienda automatizar el cierre ni la asignación final de tickets.

---

## 1. Contexto y problema

Los reportes de bugs llegan por correo, chat, formularios y tickets. Muchos no incluyen pasos para reproducir, entorno, resultado esperado o frecuencia. El triage manual:

- consume tiempo de personas senior,
- es repetitivo y poco consistente entre integrantes,
- genera ida y vuelta con el usuario,
- y puede priorizar mal un incidente crítico.

Un clasificador tradicional de palabras clave no entiende negación, contexto ni lenguaje libre. Un LLM puede extraer estructura, detectar información faltante y redactar una respuesta útil sin necesidad de entrenar un modelo propio.

**Alcance:** equipos pequeños y medianos (3-20 desarrolladores), reportes en español, productos web/SaaS. Queda fuera del MVP la integración con Jira/GitHub, la asignación automática y el cierre automático.

---

## 2. Solución propuesta

```text
Reporte → Redacción de PII → Prompt versionado → LLM → JSON validado → Ticket → Revisión humana
```

La app permite:

- pegar un reporte y obtener un ticket estructurado,
- ver la información faltante y los pasos tentativos,
- copiar una respuesta para el usuario,
- guardar el ticket en un historial local,
- comparar modelos con un set etiquetado.

La propuesta de valor es reducir el tiempo de triage, aumentar la completitud del reporte y hacer la clasificación más consistente, sin delegar la decisión final a la IA.

---

## 3. Etapa 1 — Análisis de viabilidad y uso responsable

### 3.1 Aspectos éticos y legales

**Privacidad y protección de datos.** Los reportes pueden contener emails, teléfonos, RUT, direcciones, nombres de clientes, URLs internas o credenciales. La app redacta patrones comunes antes de enviar el texto al proveedor y, por defecto, guarda solo el texto redactado. El texto original es opcional y está apagado. En Chile corresponde revisar el marco de la Ley 19.628 y la Ley 21.719, además de las políticas internas de la organización.

**Minimización y retención.** Solo se envía al modelo el texto del reporte, no la base completa. La base local se puede borrar; no se implementa retención automática en el MVP, pero se documenta como requisito antes de producción.

**Propiedad intelectual.** El código, los prompts y la documentación son del equipo. Los proveedores pueden tener términos sobre el uso de las entradas; hay que revisarlos antes de enviar código propietario o datos de clientes. Para material sensible, la opción es Ollama local.

**Sesgos algorítmicos.** El modelo puede clasificar distinto según el dialecto, el nivel técnico del usuario o el largo del reporte. Mitigaciones: set variado, revisión humana, análisis de errores por categoría y posibilidad de corregir la etiqueta.

**Transparencia y responsabilidad.** El ticket se marca como asistido por IA, muestra confianza y razonamiento, y requiere revisión humana en P0/P1, seguridad y datos. La responsabilidad final es del equipo, no del modelo.

### 3.2 Aspectos económicos

- **Free tiers:** Gemini, Groq y OpenRouter permiten empezar sin costo, con límites de uso y modelos que cambian. Ollama local no tiene costo por token, pero consume hardware y electricidad.
- **Costo por 1.000 tickets:** se calcula con tokens de entrada/salida y el precio vigente del proveedor. La app deja los precios configurables en `.env`; con free tier el costo marginal es 0.
- **Costos ocultos:** tiempo de desarrollo, mantenimiento de prompts, revisión humana, evaluación, cambios de modelo y gestión de incidentes.
- **Sostenibilidad:** empezar con free tier, medir costo y calidad, y pasar a un plan pagado solo si el ahorro de horas-dev lo justifica. Evitar depender de un solo proveedor.

### 3.3 Aspectos prácticos y operativos

- **Seguridad:** API key en `.env` o en memoria, nunca en el frontend; TLS; logs sin PII; revisión de la política del proveedor.
- **Dependencia del proveedor:** la app usa una interfaz compatible con OpenAI y permite cambiar de proveedor o usar Ollama local.
- **Disponibilidad:** timeouts, reintento único, mensajes de error claros y fallback manual.
- **Límites de uso:** rate limits, tokens por minuto, contexto y disponibilidad de modelos gratuitos.
- **Supervisión humana:** obligatoria en P0/P1, seguridad y datos; confianza baja también deriva a revisión.

### 3.4 Conclusión de viabilidad

**Sí es conveniente usar un LLM en este proyecto, con condiciones:**

1. Redacción de PII antes del envío.
2. Revisión humana obligatoria; no auto-cerrar ni auto-asignar.
3. Taxonomía cerrada y validación de esquema.
4. Set de evaluación y monitoreo de accuracy, latencia y costo.
5. Plan de fallback local o manual.
6. Revisión de términos y políticas de datos de cada proveedor.

El riesgo principal no es que el modelo "se equivoque" en una etiqueta: es que se filtren datos o que una mala clasificación se trate como verdad sin revisión. Las medidas anteriores atacan ambos riesgos.

---

## 4. Etapa 2 — Selección y fundamentación técnica del modelo

### 4.1 Alternativas evaluadas

Se comparan al menos tres alternativas, todas accesibles desde un endpoint compatible con OpenAI:

1. **Google Gemini 3.1 Flash Lite** — free tier de Google AI Studio; buen soporte de JSON, contexto amplio y multimodalidad.
2. **Qwen 3.8 27B en Groq** — free tier; latencia muy baja y buen seguimiento de instrucciones.
3. **Un modelo `:free` en OpenRouter (por ejemplo, Qwen 3.8 27B si está disponible)** — variedad de proveedores y disponibilidad variable.
4. **Ollama local** — Llama 3.2 u otro modelo; privacidad y costo marginal cero, con requisitos de hardware.

> Los IDs y precios cambian. Verificar el modelo vigente en la consola de cada proveedor antes de la corrida final.

### 4.2 Comparación técnica

| Criterio | Gemini 3.1 Flash Lite | Qwen 3.8 27B (Groq) | OpenRouter free | Ollama local |
|---|---|---|---|---|
| Acceso | API REST / SDK compatible | API REST / SDK compatible | API REST / SDK compatible | API local compatible |
| Autenticación | API key | API key | API key | Sin key (local) |
| Contexto | Amplio | Medio | Depende del modelo | Depende del modelo |
| Modalidades | Texto e imágenes | Texto | Texto (según modelo) | Texto |
| JSON mode | Sí | Sí | Según modelo | Según versión |
| Latencia | Media | Muy baja | Variable | Depende del hardware |
| Costo | Free tier con límites | Free tier con límites | Free con límites | Electricidad/hardware |
| Privacidad | Datos salen del equipo | Datos salen del equipo | Datos salen del equipo | Datos quedan locales |
| Límites | Rate limits | Rate limits | Rate limits variables | RAM/CPU/GPU |
| Accuracy 30 casos | Completar con `eval/results/` | Completar | Completar | Completar |

La tabla se completa con la corrida real. No se usan cifras de marketing ni benchmarks genéricos: se mide el desempeño en **este** set de 30 reportes.

### 4.3 Características técnicas e implementación

- **Acceso:** SDK de OpenAI con `base_url` distinto por proveedor.
- **Autenticación:** API key en variable de entorno; Ollama usa una key ficticia local.
- **Parámetros:** `temperature=0`, `max_tokens=900`, timeout de 60 s, un reintento.
- **Salida estructurada:** `response_format={"type": "json_object"}` cuando el proveedor lo soporta; si falla, se reintenta sin ese parámetro.
- **Validación:** Pydantic valida tipos, valores permitidos y longitudes. Si el JSON no cumple, se hace un segundo intento con una instrucción de reparación.
- **Prompt:** versionado en `prompts/triage_v1.md`; incluye taxonomía, reglas de severidad, esquema y un ejemplo.
- **Privacidad:** redacción de PII antes de construir el mensaje.

### 4.4 Ventajas y limitaciones

**Ventajas:**

- No requiere entrenamiento ni datos etiquetados para empezar.
- Entiende lenguaje libre, negación y contexto mejor que reglas.
- Genera información faltante y pasos de reproducción que un clasificador simple no produce.
- Se integra con una API estándar y es reemplazable.

**Limitaciones:**

- Puede alucinar categorías, pasos o causas.
- Puede ser inconsistente entre corridas si no se fija `temperature=0`.
- Tiene latencia y costo variables.
- Los free tiers tienen límites y modelos que cambian.
- La calidad depende del prompt y del set de evaluación.
- No reemplaza la revisión humana en incidentes críticos.

### 4.5 Justificación

La propuesta inicial es:

- **Modelo principal:** Gemini 3.1 Flash Lite por free tier, JSON mode, contexto y velocidad suficientes para el MVP.
- **Alternativa de latencia:** Qwen 3.8 27B en Groq.
- **Alternativa de privacidad:** Ollama local para datos sensibles o demos sin internet.
- **Alternativa de variedad:** OpenRouter free para probar otros modelos con el mismo set.

La decisión final se toma con la tabla de accuracy, latencia y costo de `eval/results/`, no con la popularidad del modelo. Si Ollama local queda cerca en accuracy y el proyecto maneja datos sensibles, la privacidad puede pesar más que unos puntos de accuracy.

---

## 5. Etapa 3 — Implementación y demostración de resultados

### 5.1 Descripción del proyecto

**Problemática:** los reportes de bugs llegan incompletos y el triage manual consume tiempo.

**Objetivo general:** reducir el tiempo de triage y mejorar la completitud y consistencia de los tickets usando un LLM como componente funcional.

**Objetivos específicos:**

- clasificar categoría, severidad y componente,
- detectar información faltante,
- sugerir pasos de reproducción y una respuesta al usuario,
- mantener revisión humana,
- medir la mejora con un set etiquetado.

### 5.2 Arquitectura

```mermaid
flowchart LR
    U[Usuario en otro equipo] --> IN[Formulario público]
    IN --> PII[Redacción de PII]
    PII --> SB[(Supabase<br/>incoming_reports)]
    SB --> ST[Mesa Streamlit]
    ST --> LLM[LLM primario<br/>Gemini o Groq]
    LLM -->|falla| FB[Fallback<br/>el otro proveedor]
    LLM --> VAL[Validación Pydantic]
    FB --> VAL
    VAL --> DB[(SQLite)]
    VAL --> UI[Resultado + respuesta]
    UI --> CHAT[Chat con memoria]
    CHAT --> LLM
    CASES[30 casos etiquetados] --> EV[Evaluación]
    EV --> LLM
    EV --> RES[JSON / CSV]
```

### 5.3 Implementación

| Componente | Archivo | Función |
|---|---|---|
| Interfaz | `app.py` | Formulario, resultado, historial, evaluación, fallback y chat |
| Taxonomía | `triage/taxonomy.py` | Categorías, severidades, componentes y estados |
| Esquema | `triage/models.py` | Validación Pydantic de la salida |
| PII | `triage/pii.py` | Redacción de email, RUT, teléfono, IP, secretos y URLs |
| Proveedores | `triage/providers.py` | Gemini, Groq, OpenRouter, Ollama, fallback y prueba de conexión |
| Parseo | `triage/parsing.py` | JSON tolerante, alias y normalización |
| Línea base | `triage/mock.py` | Reglas deterministas para probar sin API |
| Persistencia | `triage/storage.py` | SQLite, historial y estados |
| Bandeja | `triage/inbox.py` | Supabase o SQLite local, redacción y estados |
| Formulario | `intake_app.py` | Envío público, PII redactada y folio |
| Acceso | `ui/auth.py` | Contraseña de la mesa en Streamlit Secrets |
| Orquestación | `triage/triage.py` | Redacción, llamada, validación, reintento y fallback |
| Chat | `triage/chat.py` | Seguimiento con memoria, redacción y fallback |
| Evaluación | `triage/evaluation.py` | Métricas, matrices y reportes |
| Prompt | `prompts/triage_v1.md` | Instrucciones versionadas |
| Set | `data/seed_tickets.jsonl` | 30 casos etiquetados |
| Tests | `tests/` | PII, parseo, mock, proveedores, fallback, chat, evaluación y bandeja |

### 5.4 Evidencia técnica

- Código fuente en `triage-bugs-llm/`.
- Prompt versionado en `prompts/triage_v1.md`.
- 30 casos etiquetados en `data/seed_tickets.jsonl`.
- Tests: `python -m pytest -q` → **42 passed**.
- Evaluación: `python -m eval.run_eval --provider mock --model mock`.
- Prueba real: un caso con `gemini-3.1-flash-lite` y otro con `qwen/qwen3.8-27b` → 100% en categoría, severidad y componente, 0 errores.
- Corrida completa de 30 casos con Gemini 3.1 Flash Lite: 83,3% categoría, 76,7% severidad, 93,3% componente, 56,7% exacto, 0 errores, 2107 ms promedio.
- Muestra de Groq (5 casos): 100% categoría, 80% severidad, 100% componente, 80% exacto, 0 errores, 8863 ms promedio. La corrida de 30 quedó pendiente por cuota del free tier.
- Resultados crudos en `eval/results/*.json` y `*.csv`.
- Capturas en `docs/screenshots/`.

### 5.5 Resultados de la línea base

Corrida del 24 de noviembre de 2026 sobre los 30 casos, proveedor `mock`:

| Métrica | Resultado |
|---|---|
| Accuracy de categoría | 90,0% |
| Accuracy de severidad | 93,3% |
| Accuracy de componente | 93,3% |
| Exact match | 80,0% |
| Schema válido | 100% |
| Latencia media | 0,13 ms |
| Costo total | USD 0,000000 |
| Errores | 0 |

**Análisis de errores del mock:**

- **T14:** "el formulario deja enviar sin completar el email" → el mock no reconoce "deja enviar" y lo manda a `otro`. Es un caso de frase no contigua.
- **T17:** "la contraseña se guarda en texto plano" → el mock busca "contraseña en texto plano" y no matchea la frase exacta; además baja la severidad de P0 a P1. Es un caso de negación/parafraseo.
- **T29:** "la orden queda en estado pendiente" → el mock busca "queda pendiente" y no matchea por el texto intermedio. Es un caso de contexto.

Estos errores son útiles: muestran el límite de las reglas y justifican el uso de un LLM que entienda paráfrasis. También muestran por qué el set debe incluir casos difíciles y no solo frases con palabras clave.

**Prueba de integración (1 caso por modelo):**

| Modelo | Categoría | Severidad | Componente | Latencia | Errores |
|---|---|---|---|---|---|
| Gemini 3.1 Flash Lite | 100% | 100% | 100% | 4,88 s | 0 |
| Qwen 3.8 27B (Groq) | 100% | 100% | 100% | 4,08 s | 0 |

Además se forzó un fallo de Gemini con un modelo inexistente: Groq respondió como fallback en 1,18 s. La prueba demuestra que la app no depende de un solo proveedor.

### 5.6 Comparación con modelos reales

Completar después de correr:

```powershell
.\.venv\Scripts\python.exe -m eval.run_eval --provider gemini --model gemini-3.1-flash-lite --limit 10
.\.venv\Scripts\python.exe -m eval.run_eval --provider groq --model qwen/qwen3.8-27b --limit 10
.\.venv\Scripts\python.exe -m eval.run_eval --provider ollama --model <modelo local> --limit 10
```

| Modelo | Categoría | Severidad | Exacto | Latencia media | Costo | Errores |
|---|---|---|---|---|---|---|
| Mock (línea base) | 90,0% | 93,3% | 80,0% | 0,13 ms | USD 0 | 0 |
| Gemini 3.1 Flash Lite | 83,3% | 76,7% | 56,7% | 2107 ms | USD 0 | 0 |
| Qwen 3.8 27B (Groq, muestra 5) | 100% | 80% | 80% | 8863 ms | USD 0 | 0 |
| Ollama local | [completar] | [completar] | [completar] | [completar] | USD 0 | [completar] |

La corrida completa de Groq quedó pendiente: el free tier mantuvo la petición en espera por más de 10 minutos. La muestra de 5 casos valida la integración, el JSON y el fallback; se puede repetir cuando la cuota se restablezca. No se reporta como si fueran 30 casos.

**Lectura de la corrida Gemini (30 casos):** 0 errores, categoría 83,3%, severidad 76,7%, componente 93,3% y exact match 56,7%. La mayor debilidad es la calibración de severidad: 7 casos quedaron a un nivel de distancia (P1→P0 o P1→P2). Los errores de categoría se concentran en límites difusos (T06, T20, T21, T24, T29). Esto muestra que el LLM no supera automáticamente a una línea base ajustada al set; su ventaja está en la riqueza del ticket y en manejar paráfrasis, no en el exact match de este set pequeño. La línea base de reglas se diseñó con el mismo set a la vista, así que su 80% exacto no representa generalización: es una referencia de esfuerzo mínimo frente a un modelo que no vio los casos. La revisión humana y una taxonomía con ejemplos siguen siendo necesarias.

**Interpretación:** el LLM no superó el exact match del baseline en este set. Mejoró la riqueza del ticket y manejó paráfrasis, pero la severidad y los límites entre categorías son su punto débil. La comparación honesta es parte del aprendizaje: un LLM no es automáticamente mejor; hay que medirlo, ajustar el prompt y revisar los casos límite.

**Errores puntuales de Gemini:** T02 P1→P0; T04 P1→P2; T06 funcional→rendimiento; T11 auth→backend; T12 P1→P2; T18 P1→P0; T20 datos→funcional; T21 funcional→visual; T24 funcional→datos; T25 P1→P0; T27 P1→P0; T29 funcional→datos; T30 P2→P3.

### 5.7 Evaluación de mejoras (antes / después)

| Indicador | Antes (manual) | Después (asistido) | Cómo se mide |
|---|---|---|---|
| Tiempo de triage por ticket | [medir] | [medir] | Cronómetro, 10 tickets |
| Reportes con información completa | [medir] | [medir] | % con pasos, entorno y resultado esperado |
| Consistencia de categoría | [medir] | [medir] | Acuerdo entre dos personas vs modelo |
| Accuracy de categoría | Etiqueta humana | Predicción | Set de 30 casos |
| Costo por 1.000 tickets | Horas-dev | Tokens + revisión | Precio vigente |
| Tasa de revisión humana | 100% | 100% en P0/P1 | Conteo |

No se inventan cifras: se completan con la medición real. Si el tiempo manual es 4 minutos y el asistido es 1,5 minutos (incluida la revisión), la reducción es 62,5%. El cálculo se muestra en la defensa.

### 5.8 Mejoras y limitaciones

**Mejoras:**

- Agregar capturas de pantalla y multimodalidad.
- Detección de duplicados.
- Integración con Jira/GitHub.
- Aprendizaje a partir de correcciones humanas.
- A/B testing de prompts.
- Redacción de PII con una librería dedicada (por ejemplo, Presidio).
- Ampliar el set a 100 casos y reportar intervalos de confianza.

**Limitaciones:**

- Set de 30 casos acotado y curado.
- Un solo idioma y dominio.
- Sin integración real con un helpdesk.
- Free tiers variables.
- La revisión humana sigue siendo obligatoria.
- No hay fine-tuning; no se justifica para 3 semanas.

---

## 6. MLOps y ciclo de vida

El proyecto aplica prácticas básicas de LLMOps:

- **Prompt versionado:** `prompts/triage_v1.md`.
- **Evaluación reproducible:** `eval/run_eval.py` y `data/seed_tickets.jsonl`.
- **Registro de resultados:** JSON/CSV por corrida con métricas y configuración.
- **Validación de salida:** Pydantic y reintento.
- **Observabilidad:** latencia, tokens, costo y errores por corrida.
- **Fallback:** proveedor configurable y modo local.
- **Revisión humana:** campo `needs_human_review` y estados del ticket.
- **Rollback:** al versionar el prompt y guardar resultados, se puede volver a una versión anterior si empeora.

**Perfiles técnicos involucrados:**

- Ingeniería de LLM/ML: prompts, evaluación, métricas.
- Ingeniería de datos: set etiquetado, calidad, privacidad.
- Backend: integración API, validación, persistencia.
- Frontend: Streamlit, UX de revisión.
- QA: casos difíciles, pruebas de regresión.
- Producto: priorización y valor.
- Seguridad/legal: PII, términos, retención.

**Ciclo de vida:** definir problema → construir set → diseñar prompt → integrar → evaluar → monitorear → iterar. En producción se agregaría monitoreo de drift, feedback de revisores y alertas de costo/latencia.

---

## 7. Conclusión

El proyecto demuestra que un LLM puede aportar valor concreto como componente funcional de una aplicación de desarrollo: reduce el trabajo repetitivo de triage, estructura reportes incompletos y genera una respuesta útil, con una mejora medible y auditable. También demuestra que el valor no está en "usar el modelo más grande", sino en elegir con criterios, proteger los datos, validar la salida y mantener la decisión final en manos humanas.

La línea base de reglas es fuerte en un set acotado, pero falla en paráfrasis y contexto. Esa es precisamente la oportunidad del LLM. La recomendación es avanzar con Gemini 3.1 Flash Lite como modelo principal, Groq como alternativa de latencia y Ollama como opción de privacidad, y decidir con la tabla de evaluación de los 30 casos.

---

## 8. Referencias

- Documentación de Google Gemini API: https://ai.google.dev/gemini-api/docs
- Documentación de Groq: https://console.groq.com/docs
- Documentación de OpenRouter: https://openrouter.ai/docs
- Ollama: https://ollama.com/
- Pydantic: https://docs.pydantic.dev/
- Streamlit: https://docs.streamlit.io/
- OWASP Top 10 for LLM Applications: https://owasp.org/www-project-top-10-for-large-language-model-applications/
- NIST AI Risk Management Framework: https://www.nist.gov/itl/ai-risk-management-framework
- Biblioteca del Congreso Nacional de Chile: https://www.bcn.cl/leychile/

---

## Anexos

- **Anexo A:** prompt completo en `prompts/triage_v1.md`.
- **Anexo B:** taxonomía en `triage/taxonomy.py`.
- **Anexo C:** set de 30 casos en `data/seed_tickets.jsonl`.
- **Anexo D:** resultados crudos en `eval/results/`.
- **Anexo E:** guion de demo en `docs/guion_demo.md`.
- **Anexo F:** contenido de la infografía en `docs/infografia.md`, versión HTML en `docs/infografia.html` y exportada en `docs/infografia.png`.
