# Infografía — contenido y layout

> Una sola infografía. Formato sugerido: A3 vertical o 1080 × 1920 px. Tres columnas, una por etapa. Texto breve, números grandes, íconos simples.

## Encabezado

**Título:** Triage de bugs con LLM  
**Subtítulo:** De reportes desordenados a tickets accionables, con revisión humana.  
**Bajada:** Proyecto de Aplicaciones de Inteligencia Artificial — Primavera 2026.

## Columna 1 — Viabilidad y uso responsable

**Ícono:** escudo.

**Puntos:**

- PII redactada antes del envío: email, RUT, teléfono, IP, secretos.
- Solo se guarda el texto redactado por defecto.
- Revisión humana obligatoria en P0/P1, seguridad y datos.
- Free tiers + fallback local (Ollama).
- Transparencia: confianza, razonamiento y etiqueta "asistido por IA".

**Frase destacada:**

> "El LLM propone; el equipo decide."

**Dato grande:** 100% de tickets P0/P1 pasan por revisión humana.

## Columna 2 — Selección del modelo

**Ícono:** balanza o tabla.

**Comparación:**

| Criterio | Gemini 3.1 Flash Lite | Qwen 3.8 (Groq) | Ollama local |
|---|---|---|---|
| Costo | Free tier | Free tier | $0 marginal |
| Latencia | Media | Muy baja | Según hardware |
| Privacidad | Datos afuera | Datos afuera | Datos locales |
| JSON mode | Sí | Sí | Según modelo |

**Frase destacada:**

> "No elegimos por marketing: mismo set, mismas métricas."

**Dato grande:** 3+ modelos comparados con los mismos 30 casos.

## Columna 3 — Implementación y resultados

**Ícono:** engranaje o gráfico.

**Flujo:**

```text
Reporte → Redacción PII → LLM → JSON validado → Ticket → Revisión humana
```

**Resultados de la línea base (30 casos):**

- Categoría: **90,0%**
- Severidad: **93,3%**
- Componente: **93,3%**
- Exact match: **80,0%**
- Schema válido: **100%**

**Antes / después:**

- Triage manual: [min] → asistido: [min]
- Reportes completos: [%] → [%]
- Costo por 1.000 tickets: [USD]

**Frase destacada:**

> "La mejora se mide, no se promete."

## Pie

- Repositorio: `triage-bugs-llm/`
- Stack: Python · Streamlit · Pydantic · SQLite · API compatible OpenAI
- Tests: 42 passed
- Conclusión: "IA como copiloto del triage, con guardrails y métricas."

## Paleta y estilo

- Fondo claro, texto oscuro.
- Un color de acento (azul) y tres colores de severidad: rojo P0, naranja P1, azul P2, gris P3.
- Íconos lineales, sin saturar.
- Máximo 3 bloques por columna.
- Números grandes; frases de 8-12 palabras.

## Checklist de la infografía

- [ ] Se entiende el problema en 5 segundos.
- [ ] Se ve el flujo de la solución.
- [ ] Hay al menos 3 métricas concretas.
- [ ] Se menciona privacidad y revisión humana.
- [ ] Se ve la comparación de modelos.
- [ ] Hay una conclusión clara.
- [ ] No tiene párrafos largos.
- [ ] Se lee bien en pantalla y en PDF.
