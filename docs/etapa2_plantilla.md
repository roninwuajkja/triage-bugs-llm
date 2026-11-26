# Etapa 2 — Plantilla de comparación de modelos

> Responsable: Integrante 2. Completar con datos verificados al momento de la evaluación. No usar benchmarks genéricos: usar el set de 30 casos del proyecto.

## 1. Alternativas

| # | Proveedor | Modelo / versión | Acceso | Requiere key | Notas |
|---|---|---|---|---|---|
| A | Google | gemini-3.5-flash-lite | API compatible OpenAI | Sí | Free tier; elegido como primario |
| B | Groq | qwen/qwen3.8-27b | API compatible OpenAI | Sí | Free tier; fallback y baja latencia |
| C | OpenRouter | [modelo `:free` vigente] | API compatible OpenAI | Sí | Free con límites; verificar ID |
| D | Ollama | [modelo local] | API local | No | Privacidad, hardware |

## 2. Comparación técnica

| Criterio | A | B | C | D |
|---|---|---|---|---|
| Arquitectura general | Modelo propietario de Google | Modelo abierto servido por Groq | Depende del modelo | Modelo local |
| Ventana de contexto | Amplia | Media | Depende | Depende |
| Tokens de entrada/salida | Completar con la consola | Completar con la consola | Completar | Completar |
| Modalidades | Texto e imágenes | Texto | Texto | Texto |
| JSON mode | Sí | Sí | Según modelo | Según versión |
| Razonamiento / código | Bueno para extracción | Bueno para instrucciones | Variable | Limitado por hardware |
| Latencia p50 / p95 | Medir con eval | Medir con eval | Variable | Depende del hardware |
| Precio por 1M tokens | Free tier (ver consola) | Free tier (ver consola) | Free con límites | $0 marginal |
| Límites (RPM/TPM) | Ver consola | Ver consola | Ver consola | Hardware |
| Política de datos | Datos al proveedor | Datos al proveedor | Datos al proveedor | Datos locales |
| Disponibilidad | Alta | Alta | Variable | Local |
| SDK / autenticación | OpenAI-compatible + API key | OpenAI-compatible + API key | OpenAI-compatible + API key | OpenAI-compatible local |

## 3. Resultados en el set de 30 casos

| Modelo | Categoría | Severidad | Componente | Exacto | Schema válido | Latencia media | P95 | Costo total | Errores |
|---|---|---|---|---|---|---|---|---|---|
| Mock (baseline) | 90,0% | 93,3% | 93,3% | 80,0% | 100% | 0,13 ms | 0,26 ms | USD 0 | 0 |
| A | 83,3% | 76,7% | 93,3% | 56,7% | 100% | 2107 ms | 4407 ms | USD 0 | 0 |
| B (muestra 5) | 100% | 80% | 100% | 80% | 100% | 8863 ms | 16350 ms | USD 0 | 0 |
| C | | | | | | | | | |
| D | | | | | | | | | |

La corrida completa de B (30 casos) quedó pendiente por límites del free tier; la muestra de 5 casos es real y sirve para validar la integración. No se presenta como si fueran 30 casos.

Comando:

```powershell
.\.venv\Scripts\python.exe -m eval.run_eval --provider gemini --model gemini-3.5-flash-lite
.\.venv\Scripts\python.exe -m eval.run_eval --provider groq --model qwen/qwen3.8-27b
```

Los resultados quedan en `eval/results/`. La app los muestra en **Evaluación → Comparación de modelos**.

## 4. Análisis cualitativo

Registrar al menos:

- 2 casos donde el modelo acertó y el mock falló.
- 1 caso donde el modelo falló o inventó información.
- 1 caso donde el modelo fue más lento o más caro sin mejorar la calidad.
- 1 caso donde la confianza fue baja y la revisión humana fue clave.

| Caso | Modelo | Predicción | Etiqueta | Comentario |
|---|---|---|---|---|
| T14 | Gemini 3.1 Flash Lite | bug_funcional / P2 / frontend | bug_funcional / P2 / frontend | Acertó donde el mock dijo "otro"; entiende "deja enviar". |
| T17 | Gemini 3.1 Flash Lite | seguridad / P0 / base_de_datos | seguridad / P0 / base_de_datos | Acertó la frase parafraseada; el mock bajó a P1 y "otro". |
| T29 | Gemini 3.1 Flash Lite | datos / P1 / pagos | bug_funcional / P1 / pagos | Falló la categoría, pero mantuvo severidad y componente. |
| T02 | Gemini 3.1 Flash Lite | P0 | P1 | Sobre-escaló el pago roto; sirve para discutir calibración de severidad. |

## 5. Criterios de decisión

Orden sugerido:

1. **Privacidad:** ¿puede el proveedor recibir estos datos? Si no, Ollama.
2. **Calidad:** exact match y accuracy de categoría/severidad en el set.
3. **Latencia:** ¿es aceptable para el flujo de soporte?
4. **Costo:** costo por 1.000 tickets + revisión.
5. **Operación:** límites, disponibilidad, facilidad de cambio.
6. **Mantenimiento:** estabilidad del modelo y del prompt.

## 6. Decisión y justificación

Completar:

```text
Modelo seleccionado: ...
Alternativa de fallback: ...

Por qué:
1. ...
2. ...
3. ...

Qué alternativa usarían si:
- el proveedor falla: ...
- necesitan privacidad total: ...
- necesitan menor latencia: ...
- el presupuesto se agota: ...

Riesgo principal de la elección: ...
```

## 7. Implementación técnica

| Aspecto | Detalle |
|---|---|
| SDK | `openai` con `base_url` del proveedor |
| Autenticación | API key en `.env` / variable de entorno |
| Parámetros | `temperature=0`, `max_tokens=900`, timeout 60 s |
| Salida | JSON mode + validación Pydantic |
| Reintento | 1 reintento con instrucción de reparación |
| Fallback | Otro proveedor o mock |
| Prompt | `prompts/triage_v1.md` |
| Evaluación | `eval/run_eval.py` |

## 8. Frase para la defensa

> "No elegimos el modelo por marketing. Corrimos el mismo set de 30 casos con tres alternativas y comparamos accuracy, latencia, costo y privacidad. El modelo principal es [X] porque [razón]; el fallback es [Y] porque [razón]."
