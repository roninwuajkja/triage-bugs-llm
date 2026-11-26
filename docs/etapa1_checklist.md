# Etapa 1 — Checklist de viabilidad y uso responsable

> Responsable: Integrante 1. Completar cada punto con evidencia del proyecto, no con generalidades.

## 1. Ética y legal

- [ ] Identificar qué datos personales pueden aparecer en un reporte de bug (email, teléfono, RUT, nombres, direcciones, IPs, credenciales).
- [ ] Explicar cómo se redactan antes de enviarlos al proveedor (`triage/pii.py`).
- [ ] Definir qué se guarda en la base local y qué no (por defecto, solo texto redactado).
- [ ] Definir política de retención y borrado.
- [ ] Revisar los términos y la política de datos de cada proveedor.
- [ ] Revisar el marco chileno de protección de datos (Ley 19.628 y Ley 21.719) y las políticas internas.
- [ ] Definir quién es el responsable humano del ticket.
- [ ] Explicar cómo se informa al usuario que la IA participó en el triage.
- [ ] Identificar posibles sesgos (dialecto, nivel técnico, largo del reporte) y cómo se mitigan.
- [ ] Revisar propiedad intelectual: código, prompts, datos y salidas.

**Evidencia:** sección 3.1 del informe, `triage/pii.py`, checkbox de guardar texto original, campo `needs_human_review`.

## 2. Económico

- [ ] Comparar free tiers vs API pagada vs modelo local.
- [ ] Calcular costo por 1.000 tickets con tokens de entrada/salida y precio vigente.
- [ ] Identificar costos ocultos: desarrollo, revisión, mantenimiento de prompts, evaluación.
- [ ] Estimar horas-dev ahorradas y compararlas con el costo.
- [ ] Definir un presupuesto máximo y una alerta de consumo.
- [ ] Evaluar el costo de cambiar de proveedor.

**Evidencia:** sección 3.2 del informe, `.env.example` con precios, métricas de tokens/costo en `eval/results/`.

## 3. Operativo y seguridad

- [ ] API key fuera del código y del frontend.
- [ ] Conexiones por TLS.
- [ ] Timeout y reintento controlado.
- [ ] Mensajes de error claros para el usuario.
- [ ] Fallback manual si el proveedor falla.
- [ ] Fallback local (Ollama) para datos sensibles o demo sin internet.
- [ ] Límites de uso documentados (rate limits, tokens, contexto).
- [ ] Revisión humana obligatoria en P0/P1, seguridad y datos.
- [ ] Registro de auditoría sin PII.
- [ ] Plan de respuesta ante filtración o incidente.

**Evidencia:** sección 3.3 del informe, `triage/providers.py`, `triage/triage.py`, `README.md` (seguridad y privacidad).

## 4. Preguntas que deben poder responder

1. ¿Qué dato personal puede llegar al modelo y cómo lo protegen?
2. ¿Qué pasa si el proveedor cambia el precio o cierra el free tier?
3. ¿Qué pasa si el modelo se equivoca en un P0?
4. ¿Quién revisa y quién es responsable del ticket?
5. ¿Qué se guarda, dónde y por cuánto tiempo?
6. ¿Cómo verifican que el modelo no está sesgado?
7. ¿Por qué no usan solo reglas o un clasificador tradicional?
8. ¿Por qué no hacen fine-tuning?
9. ¿Qué pasa si el proveedor no está disponible durante la demo?
10. ¿Cómo saben que el proyecto genera valor?

## 5. Matriz de riesgos

| Riesgo | Probabilidad | Impacto | Mitigación | Responsable |
|---|---|---|---|---|
| Fuga de PII al proveedor | Media | Alto | Redacción previa, revisión de términos, opción local | Integrante 1 |
| Clasificación errónea de un P0 | Media | Alto | Revisión humana obligatoria, confianza, taxonomía cerrada | Integrante 1 |
| Cambio de precio o límite | Alta | Medio | Proveedor configurable, presupuesto, fallback | Integrante 1 |
| Dependencia de un proveedor | Media | Medio | Interfaz OpenAI-compatible, Ollama | Integrante 2 |
| Sesgo en ciertos reportes | Media | Medio | Set variado, análisis de errores, revisión | Integrante 1 |
| Alucinación de pasos o causa | Alta | Medio | `temperature=0`, validación, campo de confianza, revisión | Integrante 3 |
| Demo sin internet | Media | Alto | Modo mock, capturas, video de respaldo | Integrante 3 |

## 6. Conclusión go / no-go

Completar:

```text
Conclusión: [GO / GO CON CONDICIONES / NO-GO]

Condiciones:
1. ...
2. ...
3. ...

Riesgo residual aceptado:
...

Firma / responsable:
...
```

## 7. Frase para la defensa

> "El LLM es viable para triage asistido, no para decisiones automáticas. La app redacta PII, valida el JSON, marca los casos que requieren revisión humana y deja un registro para auditar. El riesgo residual se maneja con revisión y fallback local."
