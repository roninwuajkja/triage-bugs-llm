# Guion de demo y defensa

> La app debe correr desde el código, no desde el chat web de un proveedor. Tener el modo `mock` y capturas como respaldo.

## 1. Demo integrada de 5 minutos

| Tiempo | Qué mostrar | Qué decir |
|---|---|---|
| 0:00–0:30 | Título y problema | "Los bugs llegan incompletos y el triage manual consume tiempo senior. Nuestra app los convierte en tickets accionables." |
| 0:30–1:15 | Otro equipo envía un reporte | "Abro el formulario público en otro dispositivo. Al enviar, la bandeja de la mesa lo recibe en menos de 5 segundos." |
| 1:15–2:00 | Reporte con email y RUT | "Este reporte trae datos personales. Antes de guardarlo, el formulario redacta email, RUT, teléfonos, IPs y secretos." |
| 2:00–2:30 | Resultado del triage | "Devuelve categoría, severidad, componente, confianza, información faltante y pasos tentativos. El JSON se valida con Pydantic." |
| 2:30–3:00 | Guardar y Cola | "La ficha queda en SQLite y el reporte entrante pasa a triado en Supabase. Por defecto guardamos solo el texto redactado." |
| 3:00–3:30 | Configurar y fallback | "El proveedor y el modelo se configuran aparte, en Configuración. Si el principal falla, Groq responde como fallback." |
| 3:30–4:15 | Calibración y comparación | "Corrimos 30 casos etiquetados con cada modelo. Comparamos accuracy, latencia y costo, no impresiones." |
| 4:15–4:45 | Ética y operación | "Revisión humana obligatoria en P0/P1, PII redactada, fallback local y proveedor configurable." |
| 4:45–5:00 | Cierre | "El LLM no reemplaza al equipo: elimina trabajo repetitivo y hace el ticket más completo y consistente." |

## 2. Video por etapas (15 minutos por integrante)

### Integrante 1 — Viabilidad y uso responsable

1. Contexto y problema (2 min).
2. Ética y legal: privacidad, PII, retención, sesgos, transparencia (4 min).
3. Economía: free tiers, costo por 1.000 tickets, costos ocultos (3 min).
4. Operación: seguridad, límites, dependencia, supervisión (3 min).
5. Conclusión go/no-go (2 min).
6. Demo corta: redacción de PII y revisión humana (1 min).

**Evidencia en pantalla:** `docs/informe.md` sección 3, `triage/pii.py`, checkbox de texto original, campo `needs_human_review`.

### Integrante 2 — Selección y fundamentación técnica

1. Criterios de comparación (2 min).
2. Alternativas: Gemini, Groq, OpenRouter, Ollama (4 min).
3. Arquitectura e integración: SDK, auth, parámetros, JSON mode, validación (4 min).
4. Resultados de la comparación en los 30 casos (3 min).
5. Justificación y fallback (2 min).

**Evidencia en pantalla:** `prompts/triage_v1.md`, `triage/providers.py`, `triage/models.py`, `eval/results/`, tabla de comparación.

### Integrante 3 — Implementación y resultados

1. Descripción del proyecto y objetivos (2 min).
2. Arquitectura y flujo (2 min).
3. Demo end-to-end (5 min).
4. Métricas antes/después (3 min).
5. Tests, limitaciones y mejoras (3 min).

**Evidencia en pantalla:** `app.py`, `intake_app.py`, `ui/`, `triage/`,
`supabase/incoming_reports.sql`, `tests/`, `eval/run_eval.py`, cola SQLite,
JSON/CSV de resultados, capturas.

## 3. Defensa de 5 minutos por integrante

### Integrante 1

- ¿Qué dato personal puede llegar al modelo y cómo lo protegen?
- ¿Qué pasa si el proveedor cambia de precio o cierra el free tier?
- ¿Quién es responsable si el modelo se equivoca en un P0?
- ¿Qué se guarda, dónde y por cuánto tiempo?
- ¿Cómo mitigan sesgos?
- ¿Por qué no usan solo reglas?

### Integrante 2

- ¿Por qué eligieron ese modelo y no otro?
- ¿Qué criterios pesaron más: accuracy, latencia, costo o privacidad?
- ¿Qué pasa si el modelo no soporta JSON mode?
- ¿Cómo manejan alucinaciones y respuestas inválidas?
- ¿Qué alternativa usan si el proveedor falla?
- ¿Por qué no fine-tuning?

### Integrante 3

- ¿Cómo se integra el LLM en el flujo?
- ¿Qué valida Pydantic y qué pasa si falla?
- ¿Cómo midieron la mejora?
- ¿Qué casos fallaron y por qué?
- ¿Qué limitaciones tiene el set de 30 casos?
- ¿Cómo evitan que cualquier visitante vea la bandeja?
- ¿Qué pasa si Supabase se pausa o se cae?
- ¿Qué harían con más tiempo?

## 4. Plan de respaldo

- [ ] App corriendo en local antes de la presentación.
- [ ] Modo `mock` probado y listo.
- [ ] Formulario público y bandeja Supabase probados.
- [ ] Contraseña de la mesa disponible sin mostrarla en pantalla.
- [ ] Capturas de la app en `docs/screenshots/`.
- [ ] Resultados de evaluación en `eval/results/`.
- [ ] Video grabado y subido al portal antes del 7 de diciembre.
- [ ] Infografía exportada a PDF/PNG.
- [ ] Ensayo cronometrado de 5 minutos por integrante.

## 5. Frases de cierre

- "El modelo no decide: propone; el equipo revisa."
- "La mejora es verificable porque tenemos un set etiquetado y métricas crudas."
- "Empezamos con free tiers y medimos antes de pagar."
- "Si el proveedor falla, la app sigue funcionando con el mock o con Ollama."
- "El valor no está en el prompt, está en el proceso: redactar, validar, revisar y medir."
