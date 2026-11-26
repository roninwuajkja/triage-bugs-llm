# Triage de bugs con LLM

**Convierte reportes de bugs desordenados en tickets estructurados, listos para un equipo de desarrollo.**

El proyecto nace para la evaluación del 30% de *Aplicaciones de Inteligencia Artificial* (INACAP, Primavera 2026). La idea es demostrar que un LLM no se usa solo para "generar respuestas", sino como un componente funcional con una mejora medible: menos tiempo de triage, reportes más completos y una clasificación comparable contra una línea base.

---

## Qué hace

1. Recibe un reporte escrito por un usuario, soporte o QA.
2. Redacta datos personales antes de enviarlo al modelo (email, RUT, teléfono, IP, secretos y URLs con credenciales).
3. Llama a un LLM y le pide un JSON con:
   - título corto,
   - categoría,
   - severidad P0-P3,
   - componente afectado,
   - confianza,
   - resumen,
   - información faltante,
   - pasos tentativos de reproducción,
   - etiquetas sugeridas,
   - necesidad de revisión humana,
   - razonamiento breve.
4. Valida el JSON con Pydantic. Si el modelo se sale del esquema, reintenta una vez con una instrucción de reparación.
5. Guarda el ticket en SQLite (solo el texto redactado, por defecto).
6. Permite comparar modelos con un set de 30 casos etiquetados a mano.
7. Detecta automáticamente Gemini o Groq según las keys disponibles y usa el otro como fallback.
8. Mantiene una conversación de seguimiento sobre el ticket, con el reporte como contexto.

---

## Interfaz

La app usa una dirección nocturna tipo Fieldnote: fondo `#07050C`, dos discos
de luz que derivan muy lento, superficies de vidrio y acentos lila y rosa. Una
barra lateral de 264 px organiza la navegación:

- **Mesa:** bandeja de entrada en vivo. Al abrir un reporte, la IA hace el
  triage automáticamente y muestra la ficha, la respuesta sugerida y la
  conversación. Cada tarjeta tiene un menú de tres puntos para eliminar el
  reporte de la bandeja.
- **Cola:** fichas guardadas, filtros, estado y detalle.
- **Calibración:** corridas contra los 30 casos y comparación de modelos.
- **Guía:** configuración, demo y límites.

La barra lateral muestra las fichas recientes, el contador de reportes
pendientes y el botón **Nueva ficha**. El proveedor, el modelo y la clave viven
en **Configuración**, al pie de la barra lateral, y no aparecen en la vista
diaria. En móvil la barra se abre como capa sobre la mesa.

La dirección visual, la paleta y los contrastes están documentados en
`DESIGN.md`. El contexto del producto está en `PRODUCT.md`.

## Demo pública

- **Mesa de triage:** **https://triage-bugs-llm.streamlit.app**
- **Formulario de envío:** **https://triage-reportar.streamlit.app**

La mesa y el formulario son públicos para la demo. Cualquier persona con el
enlace puede enviar un reporte o abrir la bandeja.

La app se publica desde un repositorio privado y arranca en **Mock offline**.
La bandeja entrante vive en Supabase y sobrevive a los reinicios. La cola de
fichas guardadas sigue en SQLite, dentro del contenedor: si Streamlit reinicia
la app, esa cola vuelve a cero.

Para usar un proveedor real, pega la key en **Configuración** durante la
sesión. Los secretos no están en el repositorio.

## Bandeja compartida

El flujo tiene dos apps del mismo repositorio:

1. **Formulario público** (`intake_app.py`): redacta la PII y guarda el reporte
   en Supabase con estado `nuevo`. Pide solo nombre/equipo opcional, descripción,
   pasos opcionales y ambiente opcional. La IA calcula la severidad, categoría y
   componente.
2. **Mesa de triage** (`app.py`): consulta Supabase cada 5 segundos, muestra
   los reportes en la bandeja y marca `en_triage` al abrirlos. Al presionar
   **Continuar**, el agente ejecuta el triage automáticamente.
3. Al guardar la ficha, el reporte pasa a `triado` y queda vinculado al ticket.

Variables necesarias en Streamlit Secrets:

```toml
SUPABASE_URL = "https://<proyecto>.supabase.co"
SUPABASE_SERVICE_KEY = "<secret key del servidor>"
INTAKE_URL = "https://triage-reportar.streamlit.app"

# Opcional para usar un LLM real en vez de mock
GEMINI_API_KEY = "<key de Google AI Studio>"
LLM_PROVIDER = "gemini"
LLM_MODEL = "gemini-3.5-flash-lite"
```

La service key nunca llega al navegador. La tabla, los grants y la RLS están
en `supabase/incoming_reports.sql`. El plan gratuito de Supabase se pausa tras
una semana sin uso; si la bandeja falla, reactiva el proyecto en el panel.

Para probar la bandeja sin Supabase, usa `TRIAGE_INBOX=local` y ejecuta el
formulario en otra terminal:

```powershell
.\.venv\Scripts\python.exe -m streamlit run intake_app.py --server.port 8505
```

Ambas apps comparten `data/triage.db` en local. En la nube solo se comparte
Supabase.

---

## Inicio rápido (Windows)

```powershell
cd "C:\Users\Usuario\Desktop\triage-bugs-llm"

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Se abre en `http://localhost:8501`.

Si prefieres activar el entorno:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### Primera prueba sin API key

1. Presiona **Configuración** al pie de la barra lateral.
2. Elige **Mock offline** y presiona **Guardar y cerrar**.
3. En otra terminal, ejecuta el formulario local:
   `streamlit run intake_app.py --server.port 8505`.
4. Abre `http://localhost:8505`, escribe un reporte y envíalo.
5. En la mesa, abre el reporte y presiona **Continuar**. La IA hará el triage.
6. Presiona **Guardar en la cola** y revisa la Cola.

El mock es una **línea base de reglas**, no un LLM. Sirve para probar la app sin internet y para comparar cuánto mejora un modelo real.

### Proveedor, modelo y fallback

La app arranca con `LLM_PROVIDER` si tiene key; si no, usa Gemini, luego Groq y, por último, mock. Abre **Configuración** para elegir proveedor y modelo, pegar una key, probar conexión y activar el fallback. Esos datos no se muestran en la mesa.

El checkbox **Fallback automático** intenta el otro proveedor si el principal falla por cuota, timeout o error de red. **Probar conexión** hace una llamada mínima y muestra latencia.

Después del triage, **Conversación** mantiene la ficha como contexto. La conversación vive en la sesión; **Empezar otra ficha** la limpia. En la Cola, **Abrir en la mesa** retoma una ficha guardada.

Si editas `.env`, usa **Recargar configuración (.env)** dentro de Configuración. El botón vuelve a leer el archivo y detecta el proveedor; puede sobrescribir una key pegada en la sesión.

---

## Proveedores y free tiers

La app usa el SDK de OpenAI contra endpoints compatibles. El campo **Modelo** es editable: los IDs cambian con el tiempo, así que verifica el vigente en la consola del proveedor.

| Proveedor | Requiere key | Variable | Dónde obtenerla |
|---|---|---|---|
| Mock offline | No | No aplica | No aplica |
| Google Gemini | Sí | `GEMINI_API_KEY` | https://aistudio.google.com/apikey |
| Groq | Sí | `GROQ_API_KEY` | https://console.groq.com/keys |
| OpenRouter | Sí | `OPENROUTER_API_KEY` | https://openrouter.ai/keys |
| Ollama local | No | `OLLAMA_BASE_URL` | https://ollama.com/download |

### Gemini (recomendado para empezar)

1. Crea una API key en Google AI Studio.
2. Copia la key en `.env`:

```env
GEMINI_API_KEY=tu_key_aqui
```

3. En la app elige **Google Gemini** y usa un modelo Flash vigente.

### Groq (muy rápido)

```env
GROQ_API_KEY=tu_key_aqui
```

### OpenRouter (modelos `:free`)

```env
OPENROUTER_API_KEY=tu_key_aqui
```

Usa un modelo que termine en `:free`. Los modelos gratuitos tienen límites y disponibilidad variable.

### Ollama (sin costo, sin enviar datos afuera)

```powershell
ollama pull llama3.2
ollama serve
```

En la app elige **Ollama local**. La base URL por defecto es `http://localhost:11434/v1`.

---

## Evaluación

El set está en `data/seed_tickets.jsonl`: 30 reportes con categoría, severidad y componente esperados.

Desde la app:

1. Ve a **Calibración**.
2. Corre 10 casos para probar.
3. Corre los 30 con cada modelo.
4. Revisa la **Comparación de modelos**.

Desde la terminal:

```powershell
# Línea base offline
.\.venv\Scripts\python.exe -m eval.run_eval --provider mock --model mock

# Un modelo real, primeros 10 casos
.\.venv\Scripts\python.exe -m eval.run_eval --provider gemini --model gemini-3.5-flash-lite --limit 10

# Todos los casos
.\.venv\Scripts\python.exe -m eval.run_eval --provider groq --model qwen/qwen3.8-27b
```

Los resultados quedan en `eval/results/` como JSON y CSV.

Si el free tier limita una corrida larga, usa `--limit 5` o `--limit 10` y reporta el tamaño de la muestra. No presentes una muestra como si fueran 30 casos.

### Métricas

- **Accuracy de categoría, severidad y componente** contra las etiquetas manuales.
- **Exact match**: las tres dimensiones correctas.
- **Schema valid rate**: porcentaje de respuestas parseables y validables.
- **Latencia media y P95**.
- **Costo total y por caso** (si configuras precios).
- **Errores**.

### Antes / después

| Indicador | Antes (manual) | Después (asistido) |
|---|---|---|
| Tiempo de triage por ticket | Medir con cronómetro | Medir con la app |
| Reportes con información completa | Contar en una muestra | Contar después de la respuesta sugerida |
| Accuracy de categoría/severidad | Etiqueta humana | Predicción del modelo |
| Costo por 1.000 tickets | Horas-dev | Tokens + revisión |

No inventes las cifras: usa el cronómetro, el set de 30 casos y la tabla cruda del JSON/CSV.

---

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

42 tests. Cubren redacción de PII, parseo/normalización, mock, proveedores, fallback, chat, evaluación y bandeja compartida.

---

## Estructura

```text
triage-bugs-llm/
├─ app.py                     # Mesa de triage
├─ intake_app.py              # Formulario público de envío
├─ ui/                        # Interfaz de la Mesa
│  ├─ theme.py                # Tokens, CSS y piezas HTML
│  ├─ chrome.py               # Barra lateral y navegación
│  ├─ secrets.py              # Streamlit Secrets a variables de entorno
│  ├─ components.py           # Ficha, tablas y estados
│  ├─ state.py                # Estado de sesión
│  └─ views.py                # Mesa, Cola, Calibración, Guía
├─ triage/
│  ├─ taxonomy.py             # Categorías, severidades, componentes, estados
│  ├─ models.py               # Esquema Pydantic de salida
│  ├─ pii.py                  # Redacción de datos personales
│  ├─ inbox.py                # Bandeja Supabase o SQLite local
│  ├─ providers.py            # Gemini, Groq, OpenRouter, Ollama, mock
│  ├─ parsing.py              # JSON tolerante + normalización
│  ├─ mock.py                 # Línea base de reglas
│  ├─ storage.py              # SQLite
│  ├─ triage.py               # Orquestación y reintento
│  ├─ chat.py                 # Sesión de seguimiento con memoria
│  └─ evaluation.py           # Métricas y reportes
├─ supabase/
│  └─ incoming_reports.sql    # Tabla, índice y RLS
├─ prompts/
│  └─ triage_v1.md            # Prompt versionado
├─ data/
│  ├─ seed_tickets.jsonl      # 30 casos etiquetados
│  └─ triage.db               # Se crea al usar la app
├─ eval/
│  ├─ run_eval.py             # Evaluación por CLI
│  └─ results/                # JSON/CSV de cada corrida
├─ tests/
├─ docs/
│  ├─ alcance.md
│  ├─ informe.md
│  ├─ etapa1_checklist.md
│  ├─ etapa2_plantilla.md
│  ├─ guion_demo.md
│  ├─ infografia.md
│  ├─ infografia.html
│  ├─ infografia.png
│  ├─ entrega.md
│  └─ screenshots/
├─ PRODUCT.md                 # Contexto del producto
├─ DESIGN.md                  # Dirección visual y tokens
├─ .env.example
├─ requirements.txt
└─ README.md
```

---

## Arquitectura

```mermaid
flowchart LR
    U[Usuario] --> ST[Streamlit]
    ST --> PII[Redacción de PII]
    PII --> LLM[LLM API o local]
    LLM --> VAL[Validación Pydantic]
    VAL --> DB[(SQLite)]
    VAL --> UI[Resultado + respuesta sugerida]
    CASES[30 casos etiquetados] --> EV[Evaluación]
    EV --> LLM
    EV --> RES[JSON / CSV]
```

El prompt está versionado en `prompts/triage_v1.md`. Cada corrida de evaluación guarda su configuración y sus métricas, lo que permite comparar modelos y volver atrás si un cambio empeora.

---

## Seguridad y privacidad

- La redacción de PII es **best-effort**: no reemplaza una revisión humana.
- Por defecto **no se guarda el texto original**; solo el redactado.
- La API key va en `.env` o se pega en memoria; nunca en el frontend.
- El ticket siempre pasa por revisión humana. La app no cierra ni asigna automáticamente.
- Los logs de evaluación usan texto redactado.
- Para código o datos sensibles, usa Ollama local y revisa la política del proveedor.

---

## Mapeo a las tres etapas del informe

| Etapa | Qué entrega el proyecto | Dónde está |
|---|---|---|
| 1. Viabilidad y uso responsable | Privacidad, retención, transparencia, costos, límites, dependencia, supervisión humana y conclusión go/no-go | `docs/informe.md`, `docs/etapa1_checklist.md` |
| 2. Selección técnica | Comparación de 3+ modelos con el mismo set, arquitectura, acceso, parámetros, ventajas y limitaciones | `docs/etapa2_plantilla.md`, `eval/results/` |
| 3. Implementación y resultados | App funcionando, código, prompt versionado, tests, métricas antes/después y demo | `app.py`, `triage/`, `tests/`, `eval/`, `docs/guion_demo.md` |

---

## Limitaciones actuales

- No se integra con Jira, GitHub o un helpdesk real.
- Es mono-usuario y usa SQLite local.
- La redacción de PII cubre patrones comunes, no nombres ni datos contextuales.
- Los free tiers tienen límites de uso y modelos que cambian.
- La calidad del triage depende del modelo y del prompt; por eso existe el set de evaluación.
- No hay fine-tuning: para 3 semanas no aporta y complica la explicación.

---

## Próximos pasos

1. Correr la evaluación con `mock` y con 2-3 modelos reales.
2. Completar la tabla de comparación de la Etapa 2 con los datos obtenidos.
3. Medir el antes/después con cronómetro y una muestra de tickets.
4. Grabar el video por etapas y armar la infografía.
5. Ensayar la defensa de 5 minutos por integrante.
