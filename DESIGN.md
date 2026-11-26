# Dirección de diseño

## Lectura

Triage de bugs para un equipo de desarrollo y una entrega académica.
Lenguaje: **sala nocturna Fieldnote**, fondo casi negro, dos discos de luz,
superficies de vidrio y tipografía de sistema. Dial: **ENERGY 2 / RHYTHM 2 /
MOTION 1.5**.

- ENERGY 2: la luz y la ficha se hacen notar; el resto se retira.
- RHYTHM 2: cada vista comparte la misma retícula, sin repetir la composición.
- MOTION 1.5: discos que derivan, un borde que respira y entradas cortas.

## Por qué este mundo

El triage produce una ficha que alguien va a leer, revisar y guardar. La mesa se
trata como una habitación oscura donde el reporte es la única fuente de luz. El
vidrio separa sin cerrar, el lila marca lo activo y el rosa pide atención. No es
un dashboard: es una mesa de trabajo con una entrada, una ficha y una cola.

La barra lateral vuelve porque el proyecto ya tiene memoria: fichas guardadas,
vistas y configuración. La ficha ocupa el ancho útil de la mesa y la
configuración técnica se abre en un diálogo, fuera del flujo diario. El
proveedor, el modelo y la API key no se muestran en la mesa.

## Paleta

| Token | Valor | Uso | Razón | Contraste |
|---|---|---|---|---|
| `canvas` | `#07050C` | Fondo | Sala nocturna, no negro puro | 18.1:1 con ink |
| `ink` | `#F2F2F5` | Texto principal | Blanco frío, no papel | 18.1:1 sobre canvas |
| `muted` | `rgba(242,242,245,.64)` | Texto secundario | Legible y subordinado | 7.5:1 sobre canvas |
| `faint` | `rgba(242,242,245,.54)` | Metadatos y etiquetas | Aún cumple AA en texto pequeño | 5.6:1 sobre canvas |
| `lilac` | `#C9B8FF` | Acción, foco, datos | Luz de la habitación | 11.4:1 sobre canvas |
| `rose` | `#FF6FA0` | Atención y revisión | Segunda luz, no decoración | 7.8:1 sobre canvas |
| `violet` | `#7B5CFF` | Disco superior | Profundidad | Solo como luz |
| `rose-deep` | `#FF5C93` | Disco inferior | Profundidad | Solo como luz |
| `glass` | `rgba(42,35,56,.48)` | Superficies | Vidrio sobre la sala | 16.6:1 con ink |
| `line` | `rgba(242,242,245,.12)` | Bordes | Separa sin dibujar cajas | No aplica |

Severidad, siempre con texto y color:

| Severidad | Texto | Fondo | Razón |
|---|---|---|---|
| P0 | `#FFB1CA` | `rgba(255,92,147,.12)` | Rosa de alerta |
| P1 | `#FFC3D6` | `rgba(255,111,160,.08)` | Rosa atenuado |
| P2 | `#DCD1FF` | `rgba(201,184,255,.09)` | Lila de prioridad media |
| P3 | `muted` | `rgba(242,242,245,.04)` | Gris de prioridad baja |

Los sellos usan texto y punto, no solo color. Contrastes comprobados: P0 10.4:1,
P2 12.3:1 sobre vidrio; P3 7.5:1 sobre canvas.

## Tipografía

| Rol | Fuente | Razón |
|---|---|---|
| Interfaz y títulos | `ui-sans-serif, system-ui` | Voz neutra, rápida y disponible sin red |
| Datos | `ui-monospace, Cascadia Mono, Consolas` | Folios, métricas, fechas, JSON |

Escala: H1 entre 2.35 y 4rem, título de ficha entre 1.7 y 2.45rem, cuerpo
0.875rem/1.65, metadatos 8 a 9.5px en mono. La guía se limita a 46rem y la
conversación a 48rem. No se cargan fuentes externas.

## Estructura

- **Barra lateral de 264px** con marca degradada, **Nueva ficha**, cuatro
  vistas, hasta cuatro fichas recientes y **Configuración** al pie. La vista
  activa ocupa el mismo ancho que **Nueva ficha**. En móvil se abre como capa
  sobre la mesa y se cierra con el control de la cabecera.
- **Mesa fresca:** saludo grande, párrafo, chips de estado y **bandeja de
  entrada** en vivo con tarjetas de reportes. No hay composer manual. Cada
  tarjeta tiene un menú de tres puntos para eliminar el reporte.
- **Al abrir un reporte:** la IA ejecuta el triage y la mesa pasa directo a la
  ficha, con su severidad, componente y respuesta sugerida.
- **Mesa con ficha:** barra compacta de reporte triado, ficha en 8/4 con la
  respuesta sugerida, acciones, detalles plegables y conversación.
- **Cola:** filtros, maestro-detalle. La lista seleccionada se marca con borde
  lila y una barra interior.
- **Calibración:** panel de corrida, tablero de métricas y tablas de comparación.
- **Guía:** capítulos con regla superior, texto a 46rem.
- **Diálogo:** 560px, vidrio oscuro, borde lila tenue, cierre visible.
- **Formulario público:** página centrada de 780px, sin barra lateral, marca,
  título grande, tarjeta de vidrio y estado de éxito con folio.
- **Mesa pública:** sin pantalla de acceso para la demo. La bandeja y la cola
  quedan visibles para quien tenga el enlace.

## Componentes

- **Composer:** vidrio de 28px, borde cónico de 1.5px que gira cada 9s y sube
  de opacidad al recibir foco. El botón principal es una píldora lila.
- **Ficha:** vidrio con folio, categoría, componente y sello de severidad. La
  rejilla de cuatro celdas usa líneas de 1px, no cajas. La confianza es una
  barra de lila a rosa. Al guardar, el botón se reemplaza por una nota con el
  folio para que la ficha no se duplique.
- **Botones:** vidrio con borde de 1px, 38px de alto; primario lila con texto
  oscuro; foco con anillo lila de 2px y offset de 3px.
- **Chips:** píldoras de 8px en mono, borde tenue, sin sombra.
- **Tabla:** cabecera mono, filas transparentes, hover lila al 4.5%.
- **Aviso:** vidrio con barra izquierda lila o rosa según el tono.
- **Menú de bandeja:** tres puntos discretos en la esquina de la tarjeta;
  despliega el folio, una nota y la acción rosa de eliminar.
- **Vacío:** hoja de vidrio con sticker lila y lista de lo que aparecerá.
- **Chat:** burbuja de usuario a la derecha con una esquina recta; respuesta del
  asistente como texto plano. El composer tiene input píldora y botón redondo
  de 46px con flecha.
- **Tarjeta de bandeja:** vidrio de 20px con estado, hora relativa, extracto de
  tres líneas y acción “Continuar”.
- **Punto en vivo:** 5px lila con halo y pulso de 1.8s. El texto dice cuántos
  reportes nuevos y que la bandeja se actualiza cada 5s.
- **Formulario:** tarjeta de vidrio simple con nombre/equipo opcional,
  descripción obligatoria, pasos y ambiente opcionales, nota de privacidad y
  botón lila de ancho completo. La IA calcula la severidad.

## Movimiento

- Dos discos de luz derivan en 56s y 68s, con blur de 90px.
- El borde del composer gira en 9s y se intensifica al enfocar.
- Las vistas entran con `rise-in` de 520 a 600ms y blur de 5px.
- El spinner usa shimmer de 1.7s; el botón de envío responde en 150ms.
- Todo se detiene bajo `prefers-reduced-motion`. No hay animación de carga que
  bloquee la lectura.

## Accesibilidad

- Contraste AA en texto principal, secundario, metadatos, lila y rosa.
- Foco visible en botones, enlaces, inputs, radios, checkboxes y summaries.
- Controles reales de Streamlit; el textarea conserva su etiqueta aunque sea
  visualmente oculta.
- La barra lateral móvil mantiene el botón de cierre por encima de la cabecera.
- Columnas que se apilan bajo 900px; el composer de chat mantiene el botón
  redondo en línea con el input.
- Objetivos táctiles de 34 a 46px, con acciones principales de 38px o más.

## Copy

Español directo, sin emojis ni superlativos. Los botones nombran la acción
("Continuar", "Guardar en la cola", "Ejecutar corrida"). Los vacíos
explican qué aparecerá. Los errores nombran el problema y la recuperación. La
cifra de fichas y el estado de PII salen de la sesión, no se inventan.

## Decisiones y razones

- **Volver a la barra lateral:** el proyecto creció; las fichas recientes y la
  configuración necesitan un lugar estable sin ocupar la mesa.
- **Vidrio en vez de sombras duras:** la ficha debe leerse como una capa sobre
  la sala, no como un cartel pegado.
- **Lila y rosa solo como luz:** el color indica acción y atención; el resto es
  tinta, vidrio y línea.
- **Configuración en diálogo:** proveedor, modelo y clave no pertenecen a la
  ficha; se consultan solo cuando se van a cambiar.
- **Tipografía de sistema:** la app funciona sin red y sin descargar fuentes.
- **Bandeja compartida en Supabase:** la mesa necesita recibir reportes de otros
  equipos y SQLite local no cruza contenedores.
- **Formulario como app aparte:** separa el envío público de la mesa de
  triage, sin exponer la service key ni la navegación interna.
- **Redactar antes de guardar:** el formulario aplica la misma redacción que el
  triage. Supabase solo recibe texto redactado.
- **Sin composer manual:** la bandeja es la única entrada. Si no hay Supabase,
  la mesa muestra un estado “bandeja no conectada” con enlace al formulario.
