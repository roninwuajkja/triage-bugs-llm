# Entrega — checklist final

## Fechas

- **Video evidencia:** lunes 7 de diciembre, portal INACAP.
- **Presentación y defensa:** lunes 14 de diciembre, en clases.
- **Duración:** 15 min por integrante en el video; 5 min por integrante en la defensa.
- **Material visual:** una sola infografía.
- **Demo pública:** https://triage-bugs-llm.streamlit.app
- **Formulario de envío:** https://triage-reportar.streamlit.app
- **Acceso:** la mesa usa `APP_PASSWORD` en Streamlit Secrets. La contraseña
  se comparte fuera del repositorio.

## Qué incluye la carpeta

```text
triage-bugs-llm/
├─ app.py
├─ triage/
├─ prompts/
├─ data/
├─ eval/
├─ tests/
├─ docs/
│  ├─ informe.md
│  ├─ alcance.md
│  ├─ etapa1_checklist.md
│  ├─ etapa2_plantilla.md
│  ├─ guion_demo.md
│  ├─ infografia.md
│  ├─ infografia.html
│  ├─ entrega.md
│  └─ screenshots/
├─ README.md
├─ requirements.txt
└─ .env.example
```

## Antes de entregar

- [ ] Correr `pytest` y guardar la salida (`42 passed`).
- [ ] Probar **Probar conexión** con Gemini y Groq.
- [ ] Probar el **fallback** con un modelo inválido o sin key.
- [ ] Probar una pregunta en **Seguir conversando**.
- [ ] Correr la evaluación con `mock` y con 2-3 modelos reales.
- [ ] Completar la tabla de comparación de la Etapa 2 con datos reales.
- [ ] Medir el antes/después con cronómetro y una muestra de tickets.
- [ ] Completar nombres, docente y fecha en `docs/informe.md`.
- [ ] Exportar el informe a PDF (opcional pero recomendado).
- [ ] Exportar la infografía a PDF/PNG.
- [ ] Grabar el video por etapas y subirlo al portal.
- [ ] Ensayar la defensa de 5 min por integrante.
- [ ] Revisar que no haya API keys ni PII en los archivos.

## Qué excluir del ZIP

No incluir:

- `.venv/`
- `.env` (contiene keys)
- `data/triage.db` (datos locales)
- `__pycache__/`
- `.pytest_cache/`

Incluir sí:

- `eval/results/*.json` y `*.csv` (evidencia, ya están redactados).
- `docs/screenshots/*.png`.
- `docs/informe.md`.
- `docs/infografia.html` y su exportación.

## Cómo generar el ZIP

```powershell
cd "C:\Users\theth\OneDrive\Escritorio\Aplicaciones de Inteligencia Artificial"

$exclude = @(".venv", ".env", "data\triage.db", "__pycache__", ".pytest_cache")
Compress-Archive -Path "triage-bugs-llm\*" -DestinationPath "triage-bugs-llm-entrega.zip" -Force
```

Si el ZIP incluye `.venv`, exclúyelo manualmente o usa una copia limpia del proyecto.

## Guion de la entrega

1. **Video:** tres capítulos de 15 min (Etapa 1, 2 y 3) + demo final.
2. **Infografía:** una página con problema, solución, ética, comparación y resultados.
3. **Defensa:** 5 min por integrante, sin leer del celular.
4. **Demo:** app corriendo en local; modo `mock` como respaldo.
5. **Preguntas:** usar `docs/guion_demo.md` como base.

## Nota sobre API keys

No compartir la key en el chat, el video ni el repositorio. Si aparece en una captura, rotarla y volver a grabar. La app la lee desde `.env` o desde **Configuración**, en memoria.
