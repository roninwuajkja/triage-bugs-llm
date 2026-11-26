"""Sistema visual del triage.

Dirección Fieldnote: fondo nocturno, luz lila y rosa, superficies de vidrio,
tipografía de sistema y una barra lateral de 264 px. El color se usa como luz,
no como relleno. La ficha sigue siendo el objeto central.
"""

from __future__ import annotations

import html
from typing import Iterable

import streamlit as st

from triage.taxonomy import STATUS_LABELS

SEVERITY_WORDS = {
    "P0": "Crítica",
    "P1": "Alta",
    "P2": "Media",
    "P3": "Baja",
}

STATUS_TONES = {
    "nuevo": "nuevo",
    "en_revision": "revision",
    "asignado": "asignado",
    "cerrado": "cerrado",
}

APP_CSS = """
@property --beam-angle {
  syntax: "<angle>";
  initial-value: 0deg;
  inherits: false;
}

:root {
  color-scheme: dark;
  --canvas: #07050C;
  --ink: #F2F2F5;
  --muted: rgba(242, 242, 245, 0.64);
  --faint: rgba(242, 242, 245, 0.54);
  --line: rgba(242, 242, 245, 0.12);
  --line-strong: rgba(242, 242, 245, 0.24);
  --lilac: #C9B8FF;
  --rose: #FF6FA0;
  --violet: #7B5CFF;
  --rose-deep: #FF5C93;
  --glass: rgba(42, 35, 56, 0.48);
  --glass-soft: rgba(42, 35, 56, 0.30);
  --glass-deep: rgba(20, 15, 28, 0.72);
  --well: rgba(7, 5, 12, 0.52);
  --shadow: 0 24px 70px rgba(0, 0, 0, 0.42);
  --shadow-soft: 0 12px 38px rgba(0, 0, 0, 0.28);
  --sans: ui-sans-serif, system-ui, -apple-system, "Segoe UI", "Helvetica Neue", sans-serif;
  --mono: ui-monospace, "Cascadia Mono", "SFMono-Regular", Consolas, "Liberation Mono", monospace;
  --radius-xl: 28px;
  --radius-lg: 22px;
  --radius-md: 14px;
  --radius-sm: 10px;
}

html, body, [data-testid="stApp"], [data-testid="stAppViewContainer"] {
  background: var(--canvas);
  color: var(--ink);
}

[data-testid="stAppViewContainer"] {
  font-family: var(--sans);
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
  overflow-x: hidden;
}

/* Dos discos de luz que derivan muy lento. */
[data-testid="stAppViewContainer"]::before,
[data-testid="stAppViewContainer"]::after {
  content: "";
  position: fixed;
  width: 52vw;
  height: 52vw;
  min-width: 460px;
  min-height: 460px;
  border-radius: 50%;
  filter: blur(90px);
  pointer-events: none;
  z-index: 0;
}

[data-testid="stAppViewContainer"]::before {
  top: -20vw;
  left: -14vw;
  background: radial-gradient(circle, rgba(123, 92, 255, 0.72) 0%, rgba(123, 92, 255, 0.20) 44%, transparent 68%);
  animation: drift-violet 56s ease-in-out infinite alternate;
}

[data-testid="stAppViewContainer"]::after {
  right: -16vw;
  bottom: -22vw;
  background: radial-gradient(circle, rgba(255, 92, 147, 0.55) 0%, rgba(255, 92, 147, 0.14) 46%, transparent 69%);
  animation: drift-rose 68s ease-in-out infinite alternate;
}

/* Grano de película al 9 %. */
[data-testid="stApp"]::after {
  content: "";
  position: fixed;
  inset: 0;
  z-index: 90;
  pointer-events: none;
  opacity: 0.09;
  mix-blend-mode: overlay;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.82' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='0.55'/%3E%3C/svg%3E");
}

@keyframes drift-violet {
  from { transform: translate3d(-2%, -1%, 0) scale(1); }
  to { transform: translate3d(7%, 6%, 0) scale(1.08); }
}

@keyframes drift-rose {
  from { transform: translate3d(2%, 2%, 0) scale(1.04); }
  to { transform: translate3d(-6%, -5%, 0) scale(1); }
}

@keyframes beam-spin {
  to { --beam-angle: 360deg; }
}

@keyframes rise-in {
  from { opacity: 0; transform: translateY(14px); filter: blur(5px); }
  to { opacity: 1; transform: translateY(0); filter: blur(0); }
}

@keyframes shimmer {
  to { background-position: -200% 0; }
}

/* Streamlit chrome */
[data-testid="stHeader"] {
  position: relative;
  z-index: 100;
  background: transparent;
  border: 0;
  height: 2.5rem;
  pointer-events: none;
}

[data-testid="stHeader"] button,
[data-testid="stHeader"] a,
[data-testid="stHeader"] [role="button"] {
  pointer-events: auto;
}

[data-testid="stHeader"] > div,
[data-testid="stToolbar"] {
  background: transparent;
}

[data-testid="stDecoration"],
[data-testid="stStatusWidget"],
[data-testid="stToolbarActions"],
[data-testid="stAppDeployButton"],
#MainMenu,
footer {
  display: none !important;
}

[data-testid="stMain"] {
  position: relative;
  z-index: 1;
  background: transparent;
}

[data-testid="stMainBlockContainer"] {
  max-width: 1280px;
  margin: 0 auto;
  padding: 2rem 2.5rem 6rem;
}

[data-testid="stSidebar"] {
  position: relative;
  z-index: 2;
  width: 264px !important;
  min-width: 264px !important;
  background: rgba(10, 7, 16, 0.76) !important;
  border-right: 1px solid var(--line);
  backdrop-filter: blur(22px);
  -webkit-backdrop-filter: blur(22px);
}

[data-testid="stSidebar"][data-collapsed="true"] {
  width: 0 !important;
  min-width: 0 !important;
  border-right: 0;
  overflow: hidden;
}

[data-testid="stSidebarCollapseButton"] {
  visibility: visible !important;
}

[data-testid="stExpandSidebarButton"],
[data-testid="stSidebarCollapseButton"] button {
  background: rgba(42, 35, 56, 0.55) !important;
  border: 1px solid var(--line) !important;
  border-radius: 9px !important;
  color: var(--muted) !important;
  box-shadow: none !important;
  width: 34px !important;
  height: 34px !important;
  min-height: 34px !important;
  padding: 0 !important;
}

[data-testid="stExpandSidebarButton"]:hover,
[data-testid="stSidebarCollapseButton"] button:hover {
  color: var(--ink) !important;
  border-color: var(--line-strong) !important;
}

[data-testid="stSidebar"] > div,
[data-testid="stSidebarContent"],
[data-testid="stSidebarUserContent"] {
  background: transparent !important;
}

[data-testid="stSidebarContent"] {
  padding: 0 !important;
}

[data-testid="stSidebarHeader"] {
  padding: 0.8rem 0.9rem 0 !important;
  height: auto !important;
  min-height: 2.2rem !important;
}

[data-testid="stSidebarHeader"] button,
[data-testid="stSidebarCollapseButton"] button,
[data-testid="stSidebarCollapsedControl"] button {
  background: rgba(42, 35, 56, 0.45) !important;
  border: 1px solid var(--line) !important;
  border-radius: 9px !important;
  color: var(--muted) !important;
  box-shadow: none !important;
  min-height: 30px !important;
  height: 30px !important;
  width: 30px !important;
  padding: 0 !important;
}

[data-testid="stSidebarCollapsedControl"] {
  background: transparent;
}

[data-testid="stSidebarUserContent"] {
  padding: 0.2rem 0.85rem 1.5rem !important;
}

[data-testid="stSidebarUserContent"] > div {
  gap: 0.15rem;
}

[data-testid="stSidebarUserContent"] > div > div[data-testid="stVerticalBlock"] {
  min-height: calc(100dvh - 4.8rem);
  display: flex;
  flex-direction: column;
}

[class*="st-key-side-bottom"] {
  margin-top: auto;
}

[data-testid="stSidebarUserContent"] > div > div[data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:last-child {
  margin-top: auto;
}

/* Marca y navegación */
.side-brand {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  padding: 0.15rem 0.3rem 1.15rem;
}

.side-mark {
  position: relative;
  display: inline-block;
  width: 30px;
  height: 30px;
  flex: 0 0 30px;
  border-radius: 9px;
  background:
    radial-gradient(circle at 28% 24%, rgba(255, 255, 255, 0.82), transparent 24%),
    linear-gradient(142deg, #8C70FF 0%, #7B5CFF 40%, #FF5C93 100%);
  box-shadow:
    0 0 26px rgba(201, 184, 255, 0.28),
    inset 0 1px 0 rgba(255, 255, 255, 0.28);
}

.side-mark::after {
  content: "";
  position: absolute;
  left: 9px;
  top: 9px;
  width: 12px;
  height: 12px;
  border-radius: 50%;
  border: 1.5px solid rgba(7, 5, 12, 0.72);
  border-right-color: transparent;
  transform: rotate(-24deg);
}

.side-brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  font-size: 16px;
  font-weight: 600;
  letter-spacing: -0.025em;
  line-height: 1.1;
  color: var(--ink);
}

.side-brand-text small {
  margin-top: 3px;
  font-family: var(--mono);
  font-size: 8px;
  font-weight: 500;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: var(--faint);
}

.side-label {
  margin: 1.25rem 0 0.45rem;
  padding: 0 0.55rem;
  font-family: var(--mono);
  font-size: 8.5px;
  font-weight: 500;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: var(--faint);
}

.side-empty {
  margin: 0.2rem 0.55rem 0;
  font-size: 11.5px;
  line-height: 1.55;
  color: var(--faint);
}

.side-foot {
  margin: 1.2rem 0.35rem 0;
  padding-top: 0.9rem;
  border-top: 1px solid var(--line);
  font-family: var(--mono);
  font-size: 8.5px;
  line-height: 1.7;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  color: var(--faint);
}

.side-foot b {
  color: var(--muted);
  font-weight: 500;
}

/* Botón Nueva ficha */
[class*="st-key-side_new"] button {
  width: 100%;
  justify-content: flex-start;
  gap: 9px;
  min-height: 38px !important;
  padding: 0.35rem 0.65rem !important;
  border-radius: 11px !important;
  border: 1px solid var(--line) !important;
  background: rgba(242, 242, 245, 0.045) !important;
  color: var(--ink) !important;
  font-size: 12.5px !important;
  font-weight: 550 !important;
  box-shadow: none !important;
}

[class*="st-key-side_new"] button > div {
  width: 100%;
  justify-content: flex-start;
}

[class*="st-key-side_new"] button p {
  text-align: left;
}

[class*="st-key-side_new"] button::before {
  content: "+";
  display: inline-grid;
  place-items: center;
  width: 18px;
  height: 18px;
  flex: 0 0 18px;
  border-radius: 6px;
  background: var(--lilac);
  color: #0B0812;
  font-size: 14px;
  font-weight: 700;
  line-height: 1;
}

[class*="st-key-side_new"] button:hover {
  background: rgba(242, 242, 245, 0.09) !important;
  border-color: var(--line-strong) !important;
}

/* Radio de navegación en la barra lateral */
[data-testid="stSidebar"] [class*="st-key-view"],
[data-testid="stSidebar"] [data-testid="stRadio"],
[data-testid="stSidebar"] [data-testid="stRadio"] > div,
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] {
  width: 100% !important;
  max-width: none !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] > div {
  gap: 2px !important;
}

[data-testid="stSidebar"] [data-testid="stRadioGroup"] {
  align-items: stretch !important;
}

[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div {
  width: 100% !important;
  max-width: none !important;
}

[data-testid="stSidebar"] [data-testid="stRadioOption"] {
  display: flex;
  width: 100% !important;
  max-width: none !important;
  min-height: 38px;
  margin: 0 !important;
  padding: 0.32rem 0.6rem !important;
  align-items: center;
  border: 1px solid transparent;
  border-radius: 10px;
  background: transparent;
  box-shadow: none;
  transition: background-color 150ms ease, border-color 150ms ease;
}

[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child,
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div:first-child {
  display: none !important;
}

[data-testid="stSidebar"] [data-testid="stRadioOption"] p {
  font-family: var(--sans) !important;
  font-size: 13px !important;
  font-weight: 450 !important;
  letter-spacing: -0.005em !important;
  text-transform: none !important;
  color: var(--muted) !important;
}

[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover {
  background: rgba(242, 242, 245, 0.055);
}

[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover p {
  color: var(--ink) !important;
}

[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:checked) {
  background: rgba(201, 184, 255, 0.09);
  border-color: rgba(201, 184, 255, 0.16);
}

[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:checked) p {
  color: var(--ink) !important;
  font-weight: 550 !important;
}

/* Conversaciones recientes */
[class*="st-key-side_ticket_"] button {
  width: 100%;
  justify-content: flex-start;
  position: relative;
  min-height: 34px !important;
  padding: 0.35rem 0.55rem 0.35rem 1.35rem !important;
  border: 1px solid transparent !important;
  border-radius: 9px !important;
  background: transparent !important;
  box-shadow: none !important;
  text-align: left;
}

[class*="st-key-side_ticket_"] button > div {
  width: 100%;
  justify-content: flex-start;
}

[class*="st-key-side_ticket_"] button p {
  font-family: var(--sans) !important;
  font-size: 11.5px !important;
  font-weight: 430 !important;
  line-height: 1.4 !important;
  text-align: left;
  color: var(--muted) !important;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}

[class*="st-key-side_ticket_"] button::before {
  content: "";
  position: absolute;
  left: 0.55rem;
  top: 0.72rem;
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--faint);
}

[class*="st-key-side_ticket_"] button:hover {
  background: rgba(242, 242, 245, 0.055) !important;
}

[class*="st-key-side_ticket_"] button:hover p {
  color: var(--ink) !important;
}

[class*="st-key-side_ticket_p0"] button::before {
  background: var(--rose);
  box-shadow: 0 0 9px rgba(255, 111, 160, 0.8);
}

[class*="st-key-side_ticket_p1"] button::before {
  background: #FF9BBB;
}

[class*="st-key-side_ticket_p2"] button::before {
  background: var(--lilac);
}

/* Configuración al pie */
[data-testid="stSidebar"] [class*="st-key-open_config"] button {
  width: 100%;
  justify-content: flex-start;
  min-height: 34px !important;
  padding: 0.3rem 0.55rem !important;
  border: 1px solid transparent !important;
  border-radius: 9px !important;
  background: transparent !important;
  color: var(--muted) !important;
  font-size: 11.5px !important;
  font-weight: 450 !important;
  box-shadow: none !important;
}

[data-testid="stSidebar"] [class*="st-key-open_config"] button > div {
  width: 100%;
  justify-content: flex-start;
}

[data-testid="stSidebar"] [class*="st-key-open_config"] button p {
  text-align: left;
  color: inherit !important;
}

[data-testid="stSidebar"] [class*="st-key-open_config"] button:hover {
  background: rgba(242, 242, 245, 0.055) !important;
  color: var(--ink) !important;
}

/* Tipografía */
h1, h2, h3, h4 {
  font-family: var(--sans);
  color: var(--ink);
  text-wrap: balance;
}

h2 {
  font-size: clamp(1.5rem, 1.2rem + 1vw, 2rem);
  font-weight: 550;
  letter-spacing: -0.035em;
  line-height: 1.1;
  margin: 2rem 0 0.65rem;
}

h3 {
  font-family: var(--mono);
  font-size: 9px;
  font-weight: 500;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--faint);
  margin: 1.4rem 0 0.45rem;
}

p, li {
  font-size: 0.9125rem;
  line-height: 1.65;
  text-wrap: pretty;
}

a {
  color: var(--lilac);
  text-decoration: none;
  border-bottom: 1px solid rgba(201, 184, 255, 0.35);
  transition: border-color 140ms ease, color 140ms ease;
}

a:hover {
  color: var(--ink);
  border-bottom-color: var(--ink);
}

strong {
  font-weight: 600;
  color: var(--ink);
}

hr {
  border: 0;
  border-top: 1px solid var(--line);
  margin: 1.4rem 0;
}

code, pre, kbd {
  font-family: var(--mono) !important;
}

::selection {
  background: rgba(201, 184, 255, 0.28);
  color: var(--ink);
}

/* Cabecera de vista */
.page-head {
  max-width: 860px;
  margin: 0 0 2.1rem;
  animation: rise-in 520ms cubic-bezier(0.22, 0.8, 0.24, 1) both;
}

.page-head h1 {
  margin: 0;
  font-size: clamp(2.35rem, 1.5rem + 3vw, 4rem);
  font-weight: 520;
  line-height: 0.98;
  letter-spacing: -0.048em;
  padding: 0;
}

.mark {
  background: none;
  padding: 0;
}

.page-head .deck {
  max-width: 58ch;
  margin: 0.9rem 0 0;
  color: var(--muted);
  font-size: 0.95rem;
  line-height: 1.65;
}

.page-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
  margin-top: 1.1rem;
  animation: rise-in 580ms cubic-bezier(0.22, 0.8, 0.24, 1) 70ms both;
}

.page-meta span {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: rgba(242, 242, 245, 0.03);
  padding: 0.22rem 0.55rem;
  font-family: var(--mono);
  font-size: 8.5px;
  line-height: 1.5;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  color: var(--faint);
}

.page-meta b {
  color: var(--ink);
  font-weight: 500;
  background: none;
  padding: 0;
}

.section-label {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  margin: 2rem 0 0.75rem;
  font-family: var(--mono);
  font-size: 8.5px;
  font-weight: 500;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: var(--faint);
}

.section-label::before {
  content: "";
  width: 5px;
  height: 5px;
  flex: 0 0 5px;
  border-radius: 50%;
  background: var(--lilac);
  box-shadow: 0 0 12px rgba(201, 184, 255, 0.8);
}

.section-label::after {
  content: "";
  height: 1px;
  flex: 1;
  background: linear-gradient(90deg, var(--line), transparent);
}

/* Controles */
button[data-testid^="stBaseButton"],
[data-testid="stButton"] button,
[data-testid="stPopover"] button,
[data-testid="stFormSubmitButton"] button {
  font-family: var(--sans) !important;
  font-weight: 550 !important;
  font-size: 12.5px !important;
  letter-spacing: -0.005em !important;
  border: 1px solid var(--line) !important;
  border-radius: 12px !important;
  background: rgba(242, 242, 245, 0.045) !important;
  color: var(--ink) !important;
  min-height: 38px;
  padding: 0.45rem 0.85rem;
  box-shadow: none !important;
  transition:
    background-color 150ms ease,
    border-color 150ms ease,
    color 150ms ease,
    transform 150ms ease;
}

button[data-testid^="stBaseButton"]:hover,
[data-testid="stButton"] button:hover {
  background: rgba(242, 242, 245, 0.09) !important;
  border-color: var(--line-strong) !important;
  color: var(--ink) !important;
  transform: translateY(-1px);
}

button[data-testid="stBaseButton-primary"] {
  background: linear-gradient(135deg, #DDD4FF 0%, #C9B8FF 55%, #BCA7FF 100%) !important;
  border-color: transparent !important;
  color: #0B0812 !important;
  box-shadow: 0 10px 32px rgba(201, 184, 255, 0.18) !important;
}

button[data-testid="stBaseButton-primary"]:hover {
  background: linear-gradient(135deg, #F0EBFF 0%, #DDD4FF 100%) !important;
  color: #0B0812 !important;
  box-shadow: 0 14px 40px rgba(201, 184, 255, 0.26) !important;
}

button[data-testid="stBaseButton-primary"] p {
  color: #0B0812 !important;
  font-weight: 600 !important;
}

button[data-testid="stBaseButton-tertiary"] {
  background: transparent !important;
  border-color: transparent !important;
  color: var(--lilac) !important;
  box-shadow: none !important;
  min-height: 30px;
  padding-left: 0.2rem;
  padding-right: 0.2rem;
}

button[data-testid="stBaseButton-tertiary"]:hover {
  background: transparent !important;
  color: var(--ink) !important;
  border-color: transparent !important;
}

button[data-testid="stBaseButton-tertiary"] p {
  color: inherit !important;
}

button:active {
  transform: translateY(0) scale(0.995) !important;
}

button:disabled,
button[aria-disabled="true"],
[role="button"][aria-disabled="true"] {
  opacity: 0.38;
  cursor: not-allowed !important;
  transform: none !important;
  box-shadow: none !important;
}

button:not(:disabled),
[role="button"]:not([aria-disabled="true"]),
summary,
[data-testid="stRadioOption"],
[data-testid="stCheckbox"] label,
[data-testid="stSelectbox"] [role="combobox"],
label[for],
a[href] {
  cursor: pointer;
}

button:focus-visible,
a:focus-visible,
summary:focus-visible,
input:focus-visible,
textarea:focus-visible,
div[role="checkbox"]:focus-visible,
[data-testid="stRadioOption"]:has(input:focus-visible) {
  outline: 2px solid var(--lilac) !important;
  outline-offset: 3px !important;
  border-radius: 10px;
}

[data-testid="stWidgetLabel"] p {
  font-family: var(--mono) !important;
  font-size: 8.5px !important;
  font-weight: 500 !important;
  letter-spacing: 0.13em !important;
  text-transform: uppercase !important;
  color: var(--faint) !important;
  margin-bottom: 0.3rem !important;
}

[data-baseweb="input"],
[data-baseweb="textarea"],
[data-baseweb="select"] > div,
[data-testid="stSelectbox"] div[role="group"] {
  background: var(--well) !important;
  border: 1px solid var(--line) !important;
  border-radius: var(--radius-md) !important;
  box-shadow: none !important;
  min-height: 40px;
  transition: border-color 160ms ease, box-shadow 160ms ease, background-color 160ms ease;
}

[data-baseweb="textarea"] {
  border-radius: 17px !important;
}

[data-baseweb="input"]:focus-within,
[data-baseweb="textarea"]:focus-within,
[data-baseweb="select"]:focus-within > div,
[data-testid="stSelectbox"] div[role="group"]:focus-within {
  border-color: rgba(201, 184, 255, 0.52) !important;
  background: rgba(7, 5, 12, 0.68) !important;
  box-shadow: 0 0 0 3px rgba(201, 184, 255, 0.07) !important;
}

[data-baseweb="input"] input,
[data-baseweb="textarea"] textarea,
[data-baseweb="select"] input,
[data-testid="stSelectbox"] input {
  background: transparent !important;
  color: var(--ink) !important;
  font-family: var(--sans) !important;
  font-size: 0.9rem !important;
}

[data-baseweb="textarea"] textarea {
  line-height: 1.65 !important;
  padding: 0.8rem 0.95rem !important;
}

[data-baseweb="input"] input {
  padding: 0.6rem 0.85rem !important;
}

[data-baseweb="input"] input::placeholder,
[data-baseweb="textarea"] textarea::placeholder {
  color: var(--faint);
  opacity: 1;
}

[data-testid="stSelectbox"] div[role="group"] {
  align-items: center !important;
}

[role="listbox"],
[data-baseweb="menu"],
[data-baseweb="popover"] [role="listbox"] {
  background: rgba(18, 13, 26, 0.98) !important;
  border: 1px solid var(--line-strong) !important;
  border-radius: 14px !important;
  box-shadow: 0 24px 70px rgba(0, 0, 0, 0.62) !important;
  padding: 0.3rem !important;
  backdrop-filter: blur(22px);
}

[role="option"] {
  font-family: var(--sans) !important;
  font-size: 0.85rem !important;
  padding: 0.5rem 0.65rem !important;
  border-radius: 9px !important;
  color: var(--muted) !important;
}

[role="option"]:hover {
  background: rgba(201, 184, 255, 0.1) !important;
  color: var(--ink) !important;
}

[role="option"][aria-selected="true"],
[role="option"][data-selected="true"] {
  background: rgba(201, 184, 255, 0.16) !important;
  color: var(--ink) !important;
}

[data-baseweb="checkbox"] div[role="checkbox"] {
  border-radius: 5px !important;
  border: 1px solid var(--line-strong) !important;
  background: var(--well) !important;
}

[data-baseweb="checkbox"] div[role="checkbox"][aria-checked="true"] {
  background: var(--lilac) !important;
  border-color: var(--lilac) !important;
  color: #0B0812 !important;
}

[data-testid="stCheckbox"] label > div:first-of-type {
  width: 18px;
  height: 18px;
  flex: 0 0 18px;
  border: 1px solid var(--line-strong);
  border-radius: 5px;
  background: var(--well);
  display: grid;
  place-items: center;
  transition: background-color 140ms ease, border-color 140ms ease;
}

[data-testid="stCheckbox"][data-selected="true"] label > div:first-of-type {
  background: var(--lilac);
  border-color: var(--lilac);
}

[data-testid="stCheckbox"] label > div:first-of-type svg {
  width: 10px;
  height: 8px;
  stroke: #0B0812;
  stroke-width: 2;
  fill: none;
}

[data-testid="stCheckbox"]:not([data-selected="true"]) label > div:first-of-type svg {
  opacity: 0;
}

[data-testid="stCheckbox"] label {
  min-height: 38px;
  align-items: center;
}

[data-testid="stCheckbox"] p {
  font-size: 12.5px !important;
  color: var(--muted) !important;
}

[data-testid="stExpander"] {
  border: 1px solid var(--line) !important;
  border-radius: 14px !important;
  background: rgba(242, 242, 245, 0.018) !important;
  margin: 0 !important;
  overflow: hidden;
}

[data-testid="stExpander"] details {
  border: 0 !important;
  border-radius: 14px !important;
  background: transparent !important;
}

[data-testid="stExpander"] summary {
  padding: 0.6rem 0.8rem !important;
  min-height: 40px;
  font-family: var(--sans);
  font-size: 12.5px;
  font-weight: 500;
  color: var(--muted);
}

[data-testid="stExpander"] summary:hover {
  background: rgba(242, 242, 245, 0.04);
  color: var(--ink);
}

[data-testid="stExpander"] [data-testid="stExpanderDetails"] {
  padding: 0.7rem 0.85rem 0.8rem !important;
  border-top: 1px solid var(--line);
}

[data-testid="stExpanderDetails"] .page-meta {
  margin: 0 !important;
  animation: none !important;
}

[data-testid="stExpanderDetails"] [data-testid="stMarkdownContainer"] {
  margin-bottom: 0 !important;
}

[data-testid="stExpanderDetails"] [data-testid="stMarkdownContainer"] > :first-child {
  margin-top: 0 !important;
}

[data-testid="stExpanderDetails"] [data-testid="stMarkdownContainer"] > :last-child {
  margin-bottom: 0 !important;
}

[data-testid="stExpanderDetails"] [data-testid="stCode"],
[data-testid="stExpanderDetails"] pre {
  margin: 0 !important;
}

[data-testid="stExpanderDetails"] [data-testid="stJson"] {
  margin: 0 !important;
  max-height: 360px;
  overflow: auto;
  padding: 0.55rem 0.65rem !important;
  border-radius: 11px !important;
}

[data-testid="stExpanderDetails"] [data-testid="stJson"] pre {
  background: transparent !important;
  border: 0 !important;
  padding: 0 !important;
}

[data-testid="stExpander"] svg {
  color: var(--faint) !important;
}

[data-testid="stAlert"] {
  border: 1px solid var(--line) !important;
  border-radius: 14px !important;
  box-shadow: none !important;
  background: var(--glass) !important;
  color: var(--ink) !important;
  backdrop-filter: blur(18px);
}

[data-testid="stAlert"] p {
  font-size: 12.5px;
  line-height: 1.55;
  color: var(--muted);
}

[data-testid="stCode"] pre,
[data-testid="stMarkdownContainer"] pre {
  background: rgba(6, 4, 11, 0.82) !important;
  color: #D8D2E8 !important;
  border: 1px solid var(--line) !important;
  border-radius: 14px !important;
  font-family: var(--mono) !important;
  font-size: 11.5px !important;
  line-height: 1.65 !important;
  padding: 0.9rem 1rem;
  overflow-x: auto;
}

[data-testid="stCode"] code {
  font-family: var(--mono) !important;
  color: #D8D2E8 !important;
}

[data-testid="stMarkdownContainer"] code,
[data-testid="stCaptionContainer"] code {
  background: rgba(201, 184, 255, 0.09) !important;
  border: 1px solid rgba(201, 184, 255, 0.14);
  border-radius: 5px;
  padding: 0.05rem 0.28rem;
  font-size: 0.84em;
  color: #DDD5FF !important;
}

[data-testid="stMarkdownContainer"] pre code {
  background: transparent !important;
  border: 0 !important;
  padding: 0 !important;
  color: #D8D2E8 !important;
}

[data-testid="stCaptionContainer"] p {
  font-size: 11px;
  line-height: 1.55;
  color: var(--faint);
}

[data-testid="stJson"] {
  background: rgba(6, 4, 11, 0.72);
  border: 1px solid var(--line);
  border-radius: 14px;
  padding: 0.75rem;
}

[data-testid="stProgress"] > div {
  background: rgba(242, 242, 245, 0.06) !important;
  border: 1px solid var(--line);
  height: 6px !important;
  border-radius: 999px !important;
  overflow: hidden;
}

[data-testid="stProgress"] > div > div {
  background: linear-gradient(90deg, var(--lilac), var(--rose)) !important;
  border-radius: 999px !important;
  box-shadow: 0 0 16px rgba(201, 184, 255, 0.45);
}

[data-testid="stSpinner"] svg {
  color: var(--lilac) !important;
}

[data-testid="stSpinner"] p {
  font-family: var(--mono);
  font-size: 10.5px;
  letter-spacing: 0.05em;
  background: linear-gradient(90deg, var(--faint) 20%, var(--ink) 50%, var(--faint) 80%);
  background-size: 200% 100%;
  -webkit-background-clip: text;
  background-clip: text;
  -webkit-text-fill-color: transparent;
  animation: shimmer 1.7s linear infinite;
}

[data-testid="stToast"] {
  background: rgba(18, 13, 26, 0.96) !important;
  color: var(--ink) !important;
  border: 1px solid var(--line-strong) !important;
  border-radius: 14px !important;
  box-shadow: var(--shadow) !important;
  backdrop-filter: blur(22px);
}

/* Paneles */
.slab,
[class*="st-key-entrada-slab"],
[class*="st-key-panel-corrida"],
[class*="st-key-respuesta-sugerida"] {
  position: relative;
  background: linear-gradient(180deg, rgba(42, 35, 56, 0.58) 0%, rgba(42, 35, 56, 0.36) 100%);
  border: 1px solid var(--line);
  border-radius: var(--radius-xl);
  padding: 1.5rem 1.6rem;
  box-shadow: var(--shadow);
  backdrop-filter: blur(22px);
  -webkit-backdrop-filter: blur(22px);
}

[class*="st-key-entrada-slab"] {
  margin-bottom: 0.4rem;
  animation: rise-in 560ms cubic-bezier(0.22, 0.8, 0.24, 1) 90ms both;
}

[class*="st-key-entrada-slab"]::before {
  content: "";
  position: absolute;
  inset: -1px;
  border-radius: calc(var(--radius-xl) + 1px);
  padding: 1.5px;
  background: conic-gradient(
    from var(--beam-angle),
    transparent 0deg,
    rgba(201, 184, 255, 0.62) 36deg,
    rgba(255, 111, 160, 0.45) 74deg,
    transparent 118deg,
    transparent 360deg
  );
  -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  -webkit-mask-composite: xor;
  mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  mask-composite: exclude;
  opacity: 0.32;
  pointer-events: none;
  animation: beam-spin 9s linear infinite;
  transition: opacity 240ms ease;
}

[class*="st-key-entrada-slab"]:focus-within::before {
  opacity: 0.95;
}

[class*="st-key-entrada-slab"] [data-testid="stTextArea"] {
  margin-bottom: 0.3rem;
}

.composer-eyebrow {
  margin: 0;
  font-family: var(--mono);
  font-size: 9px;
  font-weight: 500;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: var(--faint);
}

.composer-state {
  margin: 0;
  text-align: right;
  font-family: var(--mono);
  font-size: 8.5px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--lilac);
}

.composer-note {
  margin: 0;
  font-size: 10.5px;
  line-height: 1.5;
  color: var(--faint);
}

[class*="st-key-entrada-bar"] {
  background: rgba(42, 35, 56, 0.34);
  border: 1px solid var(--line);
  border-radius: 16px;
  padding: 0.5rem 0.65rem 0.5rem 0.9rem;
  margin-bottom: 1rem;
  backdrop-filter: blur(18px);
}

.bar-note {
  margin: 0;
  font-size: 11.5px;
  line-height: 1.5;
  color: var(--muted);
}

.bar-note b {
  color: var(--ink);
  font-weight: 550;
}

[class*="st-key-ficha-acciones"] {
  border-top: 1px solid var(--line);
  padding-top: 0.55rem;
  margin-top: 0;
  gap: 0.5rem !important;
}

[class*="st-key-ficha-acciones"] [data-testid="stMarkdownContainer"] {
  margin-bottom: 0 !important;
}

.saved-note {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin: 0;
  padding: 0.7rem 0.9rem;
  border: 1px solid var(--line);
  border-left: 2px solid var(--lilac);
  border-radius: 12px;
  background: rgba(42, 35, 56, 0.4);
  color: var(--ink);
  font-size: 12px;
  line-height: 1.45;
}

.saved-note::before {
  content: "✓";
  color: var(--lilac);
  font-weight: 600;
}

[class*="st-key-ficha-detalles"],
[class*="st-key-queue-detalles"],
[class*="st-key-queue-acciones"],
[class*="st-key-queue-empty"] {
  gap: 0.5rem !important;
}

[class*="st-key-ficha-detalles"] {
  margin-top: 1.5rem !important;
}

[class*="st-key-queue-detalles"] {
  margin-top: 0.75rem !important;
}

[class*="st-key-queue-empty"] [data-testid="stMarkdownContainer"] {
  margin-bottom: 0 !important;
}

[data-testid="stVerticalBlock"]:has(> [class*="st-key-inbox-open-form-empty"]) [data-testid="stMarkdownContainer"] {
  margin-bottom: 0 !important;
}

[class*="st-key-inbox-open-form"] {
  margin-top: 0.5rem !important;
}

[class*="st-key-respuesta-sugerida"] {
  padding: 1.25rem 1.35rem;
  border-radius: var(--radius-lg);
}

[class*="st-key-respuesta-sugerida"] p {
  font-size: 13.5px;
  line-height: 1.65;
}

/* Ficha */
.ticket {
  position: relative;
  background: linear-gradient(180deg, rgba(42, 35, 56, 0.62) 0%, rgba(42, 35, 56, 0.34) 100%);
  border: 1px solid var(--line);
  border-radius: var(--radius-xl);
  padding: 1.5rem 1.65rem 1.4rem;
  box-shadow: var(--shadow);
  backdrop-filter: blur(22px);
  -webkit-backdrop-filter: blur(22px);
  overflow: hidden;
}

.ticket::after {
  content: "";
  position: absolute;
  inset: 0 0 auto;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.22), transparent);
  pointer-events: none;
}

.ticket-top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.45rem 0.55rem;
  border-bottom: 1px solid var(--line);
  padding-bottom: 0.8rem;
  font-family: var(--mono);
  font-size: 8.5px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--faint);
}

.ticket-folio {
  background: rgba(201, 184, 255, 0.1);
  border: 1px solid rgba(201, 184, 255, 0.18);
  color: var(--lilac);
  border-radius: 999px;
  padding: 0.18rem 0.5rem;
}

.ticket-top .sep {
  color: rgba(242, 242, 245, 0.22);
}

.stamp {
  display: inline-block;
  margin-left: auto;
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 0.18rem 0.55rem;
  font-family: var(--mono);
  font-size: 8.5px;
  font-weight: 500;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  white-space: nowrap;
}

.stamp-p0 {
  color: #FFB1CA;
  background: rgba(255, 92, 147, 0.12);
  border-color: rgba(255, 111, 160, 0.30);
}

.stamp-p1 {
  color: #FFC3D6;
  background: rgba(255, 111, 160, 0.08);
  border-color: rgba(255, 111, 160, 0.20);
}

.stamp-p2 {
  color: #DCD1FF;
  background: rgba(201, 184, 255, 0.09);
  border-color: rgba(201, 184, 255, 0.18);
}

.stamp-p3 {
  color: var(--muted);
  background: rgba(242, 242, 245, 0.04);
  border-color: var(--line);
}

.ticket-title {
  font-family: var(--sans) !important;
  font-size: clamp(1.7rem, 1.2rem + 1.6vw, 2.45rem) !important;
  font-weight: 540 !important;
  line-height: 1.05 !important;
  letter-spacing: -0.042em !important;
  margin: 1.05rem 0 0.5rem !important;
  padding: 0 !important;
  color: var(--ink) !important;
}

.ticket-summary {
  margin: 0;
  color: var(--muted);
  font-size: 0.875rem;
  line-height: 1.65;
  max-width: 66ch;
}

.ticket-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 1px;
  background: var(--line);
  border: 1px solid var(--line);
  border-radius: 16px;
  overflow: hidden;
  margin: 1.35rem 0 1.3rem;
}

.ticket-cell {
  background: rgba(7, 5, 12, 0.46);
  padding: 0.75rem 0.85rem;
  min-width: 0;
}

.cell-k {
  display: block;
  font-family: var(--mono);
  font-size: 8px;
  letter-spacing: 0.11em;
  text-transform: uppercase;
  color: var(--faint);
  margin-bottom: 0.3rem;
}

.cell-v {
  display: block;
  font-size: 0.875rem;
  font-weight: 550;
  color: var(--ink);
  overflow-wrap: anywhere;
}

.cell-v.mono {
  font-family: var(--mono);
  font-weight: 450;
  font-variant-numeric: tabular-nums;
}

.meter {
  display: block;
  height: 3px;
  border: 0;
  border-radius: 999px;
  background: rgba(242, 242, 245, 0.08);
  margin-top: 0.55rem;
  overflow: hidden;
}

.meter > span {
  display: block;
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, var(--lilac), var(--rose));
  box-shadow: 0 0 12px rgba(201, 184, 255, 0.45);
}

.ticket-cols {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1.75rem;
}

[data-testid="stMarkdownContainer"] .ticket-cols h3,
.ticket-cols h3 {
  font-family: var(--mono) !important;
  font-size: 8.5px !important;
  font-weight: 500 !important;
  line-height: 1.4 !important;
  letter-spacing: 0.14em !important;
  text-transform: uppercase !important;
  color: var(--faint) !important;
  margin: 0 0 0.55rem !important;
  padding: 0 !important;
}

.ticket-cols ol,
.ticket-cols ul {
  margin: 0;
  padding-left: 1.1rem;
}

.ticket-cols li {
  font-size: 0.8125rem;
  line-height: 1.55;
  color: var(--muted);
  margin-bottom: 0.4rem;
}

.ticket-cols li::marker {
  font-family: var(--mono);
  color: var(--lilac);
}

.ticket-empty {
  margin: 0;
  font-size: 0.8125rem;
  color: var(--faint);
}

.ticket-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
  margin-top: 1rem;
}

.tag-chip {
  border: 1px solid var(--line);
  border-radius: 999px;
  background: rgba(242, 242, 245, 0.03);
  font-family: var(--mono);
  font-size: 8.5px;
  letter-spacing: 0.04em;
  padding: 0.16rem 0.48rem;
  color: var(--muted);
}

.review {
  border: 1px solid var(--line);
  border-radius: 13px;
  padding: 0.7rem 0.85rem;
  margin-top: 1rem;
  font-size: 0.78rem;
  line-height: 1.55;
}

.review strong {
  display: inline;
  font-family: var(--mono);
  font-size: 8.5px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  margin-right: 0.4rem;
}

.review-warn {
  background: rgba(255, 111, 160, 0.065);
  border-color: rgba(255, 111, 160, 0.20);
  color: #FFC9DA;
}

.review-warn strong {
  color: var(--rose);
}

.review-ok {
  background: rgba(201, 184, 255, 0.05);
  border-color: rgba(201, 184, 255, 0.15);
  color: #D9D1FF;
}

.review-ok strong {
  color: var(--lilac);
}

.status {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 0.12rem 0.48rem;
  font-family: var(--mono);
  font-size: 8px;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  background: rgba(242, 242, 245, 0.03);
  color: var(--muted);
  white-space: nowrap;
}

.status::before {
  content: "";
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: var(--faint);
}

.status-asignado {
  color: #DCD1FF;
  border-color: rgba(201, 184, 255, 0.22);
  background: rgba(201, 184, 255, 0.07);
}

.status-asignado::before {
  background: var(--lilac);
}

.status-revision {
  color: #FFC9DA;
  border-color: rgba(255, 111, 160, 0.2);
  background: rgba(255, 111, 160, 0.06);
}

.status-revision::before {
  background: var(--rose);
}

.status-cerrado {
  color: var(--faint);
}

.status-cerrado::before {
  background: var(--faint);
}

/* Tablero */
.board {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(9.5rem, 1fr));
  gap: 0.6rem;
  margin: 1rem 0 1.4rem;
}

.board-cell {
  background: linear-gradient(180deg, rgba(42, 35, 56, 0.5) 0%, rgba(42, 35, 56, 0.28) 100%);
  border: 1px solid var(--line);
  border-radius: 16px;
  padding: 0.9rem 1rem;
  min-width: 0;
  backdrop-filter: blur(16px);
}

.board-label {
  display: block;
  font-family: var(--mono);
  font-size: 8px;
  letter-spacing: 0.11em;
  text-transform: uppercase;
  color: var(--faint);
}

.board-value {
  display: block;
  font-family: var(--sans);
  font-size: 1.65rem;
  font-weight: 530;
  line-height: 1;
  letter-spacing: -0.035em;
  margin: 0.6rem 0 0.35rem;
  color: var(--ink);
  overflow-wrap: anywhere;
}

.board-note {
  display: block;
  font-size: 9.5px;
  line-height: 1.35;
  color: var(--faint);
}

/* Tablas */
.data-wrap {
  background: rgba(42, 35, 56, 0.32);
  border: 1px solid var(--line);
  border-radius: 16px;
  overflow-x: auto;
  backdrop-filter: blur(16px);
}

table.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.78rem;
}

table.data-table caption {
  text-align: left;
  padding: 0.7rem 0.85rem;
  font-family: var(--mono);
  font-size: 8px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  background: rgba(7, 5, 12, 0.34);
  border-bottom: 1px solid var(--line);
  color: var(--faint);
}

table.data-table th {
  background: rgba(7, 5, 12, 0.32);
  color: var(--faint);
  text-align: left;
  font-family: var(--mono);
  font-size: 8px;
  font-weight: 500;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  padding: 0.55rem 0.7rem;
  border-bottom: 1px solid var(--line);
  white-space: nowrap;
}

table.data-table td {
  padding: 0.6rem 0.7rem;
  border-bottom: 1px solid rgba(242, 242, 245, 0.055);
  vertical-align: top;
  color: rgba(242, 242, 245, 0.82);
}

table.data-table tbody tr:last-child td {
  border-bottom: 0;
}

table.data-table tbody tr:hover td {
  background: rgba(201, 184, 255, 0.045);
}

table.data-table td.mono,
table.data-table th.mono {
  font-family: var(--mono);
  font-variant-numeric: tabular-nums;
}

table.data-table td.num {
  text-align: right;
  font-family: var(--mono);
  font-variant-numeric: tabular-nums;
}

table.data-table td.title-cell {
  font-weight: 550;
  min-width: 14rem;
}

table.data-table .muted {
  color: var(--faint);
}

table.data-table .zero {
  color: var(--faint);
  opacity: 0.45;
}

/* Lista de fichas de la cola */
[class*="st-key-queue-list"] [data-testid="stRadio"] > div {
  gap: 0.35rem !important;
}

[class*="st-key-queue-list"] [data-testid="stRadioOption"] {
  display: flex;
  width: 100%;
  margin: 0 !important;
  border: 1px solid var(--line);
  border-radius: 13px;
  background: rgba(42, 35, 56, 0.32);
  padding: 0.65rem 0.8rem;
  box-shadow: none;
  transform: none;
  transition: background-color 150ms ease, border-color 150ms ease;
}

[class*="st-key-queue-list"] [data-testid="stRadioOption"] > div > div:first-child,
[class*="st-key-queue-list"] [data-testid="stRadioOption"] > div:first-child {
  display: none !important;
}

[class*="st-key-queue-list"] [data-testid="stRadioOption"] p {
  font-family: var(--sans);
  font-size: 11.5px;
  font-weight: 450;
  line-height: 1.45;
  text-transform: none;
  letter-spacing: 0;
  color: var(--muted);
}

[class*="st-key-queue-list"] [data-testid="stRadioOption"]:hover {
  background: rgba(242, 242, 245, 0.055);
  border-color: var(--line-strong);
}

[class*="st-key-queue-list"] [data-testid="stRadioOption"]:has(input:checked) {
  background: rgba(201, 184, 255, 0.085);
  border-color: rgba(201, 184, 255, 0.28);
  box-shadow: inset 2px 0 0 var(--lilac);
}

[class*="st-key-queue-list"] [data-testid="stRadioOption"]:has(input:checked) p {
  color: var(--ink);
}

/* Estados vacíos */
.sheet {
  background: linear-gradient(180deg, rgba(42, 35, 56, 0.5) 0%, rgba(42, 35, 56, 0.26) 100%);
  border: 1px solid var(--line);
  border-radius: var(--radius-xl);
  padding: 1.5rem 1.6rem 1.55rem;
  box-shadow: var(--shadow-soft);
  backdrop-filter: blur(22px);
}

.sheet-top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.6rem;
  border-bottom: 1px solid var(--line);
  padding-bottom: 0.8rem;
  font-family: var(--mono);
  font-size: 8.5px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--faint);
}

.sheet-sticker {
  display: inline-block;
  color: var(--lilac);
  background: rgba(201, 184, 255, 0.075);
  border: 1px solid rgba(201, 184, 255, 0.18);
  border-radius: 999px;
  padding: 0.2rem 0.55rem;
  font-family: var(--mono);
  font-size: 8px;
  text-transform: uppercase;
}

.sheet-title {
  font-family: var(--sans);
  font-size: 1.55rem;
  font-weight: 530;
  line-height: 1.12;
  letter-spacing: -0.035em;
  margin: 1rem 0 0.5rem;
}

.sheet-body {
  color: var(--muted);
  margin: 0 0 0.9rem;
  max-width: 58ch;
  font-size: 0.84rem;
  line-height: 1.65;
}

.sheet-list {
  list-style: none;
  margin: 1rem 0 0;
  padding: 0;
  border-top: 1px solid var(--line);
}

.sheet-list li {
  display: grid;
  grid-template-columns: 9rem 1fr;
  gap: 0.6rem;
  padding: 0.55rem 0;
  border-bottom: 1px solid rgba(242, 242, 245, 0.055);
  font-size: 0.78rem;
  color: var(--muted);
}

.sheet-list .k {
  font-family: var(--mono);
  font-size: 8px;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  color: var(--faint);
}

.sheet-foot {
  margin: 0.9rem 0 0;
  font-family: var(--mono);
  font-size: 9px;
  letter-spacing: 0.03em;
  color: var(--faint);
}

/* Avisos */
.notice {
  border: 1px solid var(--line);
  border-left: 2px solid var(--lilac);
  border-radius: 12px;
  background: rgba(42, 35, 56, 0.4);
  padding: 0.7rem 0.85rem;
  font-size: 0.78rem;
  line-height: 1.55;
  margin: 0.6rem 0;
  color: var(--muted);
  backdrop-filter: blur(16px);
}

.notice strong {
  display: inline;
  color: var(--lilac);
  font-family: var(--mono);
  font-size: 8px;
  font-weight: 500;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  margin-right: 0.45rem;
}

.notice b {
  color: var(--ink);
  font-weight: 550;
}

.notice-ok {
  border-left-color: var(--lilac);
}

.notice-info {
  border-left-color: rgba(201, 184, 255, 0.55);
}

.notice-warn,
.notice-error {
  border-left-color: var(--rose);
}

.notice-warn strong,
.notice-error strong {
  color: var(--rose);
}

/* Conversación */
[class*="st-key-chat-panel"] {
  max-width: 48rem;
  margin-top: 0.5rem;
}

[class*="st-key-chat-panel"] > div {
  gap: 0.55rem !important;
}

[class*="st-key-msg-user"] {
  margin-left: auto;
  width: fit-content;
  max-width: 78%;
  background: rgba(42, 35, 56, 0.48);
  border: 1px solid var(--line);
  border-radius: 19px 19px 6px 19px;
  padding: 0.7rem 0.95rem;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.18);
  backdrop-filter: blur(22px);
}

[class*="st-key-msg-user"] p {
  font-size: 0.84rem;
  line-height: 1.6;
  margin-bottom: 0.35rem;
}

[class*="st-key-msg-user"] p:last-child {
  margin-bottom: 0;
}

[class*="st-key-msg-assistant"] {
  max-width: 760px;
  padding: 0.2rem 0 0.4rem;
}

.msg-meta {
  font-family: var(--mono);
  font-size: 8px;
  letter-spacing: 0.13em;
  text-transform: uppercase;
  color: var(--faint);
  margin-bottom: 0.35rem;
}

.msg-meta b {
  color: var(--lilac);
  font-weight: 500;
}

[class*="st-key-msg-"] p {
  font-size: 0.875rem;
  line-height: 1.68;
}

[class*="st-key-msg-assistant"] p {
  color: rgba(242, 242, 245, 0.86);
}

[data-testid="stMarkdownContainer"] p.chat-hint {
  margin: 0 0 0.6rem;
  font-size: 0.82rem !important;
  line-height: 1.6 !important;
  color: var(--faint) !important;
}

.chat-note {
  margin: 0 0 0.7rem;
  font-family: var(--sans);
  font-size: 9.5px;
  line-height: 1.6;
  letter-spacing: 0.01em;
  color: var(--faint);
}

[class*="st-key-quick_"] button {
  justify-content: flex-start;
  text-align: left;
  min-height: 36px !important;
  border-radius: 999px !important;
  padding: 0.35rem 0.75rem !important;
  background: rgba(242, 242, 245, 0.025) !important;
  border-color: var(--line) !important;
  color: var(--muted) !important;
  font-size: 11.5px !important;
}

[class*="st-key-quick_"] button > div {
  width: 100%;
  justify-content: flex-start;
}

[class*="st-key-quick_"] button p {
  color: inherit !important;
  font-size: 11.5px !important;
  text-align: left;
}

[class*="st-key-quick_"] button:hover {
  color: var(--ink) !important;
  border-color: rgba(201, 184, 255, 0.28) !important;
  background: rgba(201, 184, 255, 0.07) !important;
}

[class*="st-key-followup_question"] [data-baseweb="input"] {
  border-radius: 999px !important;
  min-height: 46px;
}

[class*="st-key-followup_question"] input {
  padding: 0.72rem 1rem !important;
}

[class*="st-key-send_followup"] button {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 46px !important;
  min-width: 46px !important;
  height: 46px !important;
  min-height: 46px !important;
  padding: 0 !important;
  border-radius: 50% !important;
  border: 0 !important;
  background: var(--ink) !important;
  color: #0B0812 !important;
  box-shadow: 0 0 26px rgba(242, 242, 245, 0.12) !important;
}

[class*="st-key-send_followup"] button > div {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
}

[class*="st-key-send_followup"] button p {
  font-size: 0 !important;
  line-height: 0 !important;
}

[class*="st-key-send_followup"] button::after {
  content: "↑";
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: var(--sans);
  font-size: 17px;
  font-weight: 600;
  line-height: 1;
  color: #0B0812;
}

[class*="st-key-send_followup"] button:hover {
  background: var(--lilac) !important;
  box-shadow: 0 0 34px rgba(201, 184, 255, 0.4) !important;
}

/* Reportes de ejemplo */
.samples-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 1rem;
  margin: 2rem 0 0.7rem;
}

.samples-head .section-label {
  margin: 0;
  flex: 1;
}

.samples-hint {
  font-family: var(--mono);
  font-size: 8.5px;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--faint);
}

[class*="st-key-sample-card"] {
  position: relative;
  height: 100%;
  background: linear-gradient(180deg, rgba(42, 35, 56, 0.46) 0%, rgba(42, 35, 56, 0.24) 100%);
  border: 1px solid var(--line);
  border-radius: 20px;
  padding: 1.05rem 1.1rem 1rem;
  backdrop-filter: blur(22px);
  -webkit-backdrop-filter: blur(22px);
  transition: border-color 180ms ease, background-color 180ms ease, transform 180ms ease;
  animation: rise-in 600ms cubic-bezier(0.22, 0.8, 0.24, 1) both;
}

[class*="st-key-sample-card-login"] { animation-delay: 120ms; }
[class*="st-key-sample-card-pago"] { animation-delay: 170ms; }
[class*="st-key-sample-card-informe"] { animation-delay: 220ms; }

[class*="st-key-sample-card"]:hover {
  border-color: rgba(201, 184, 255, 0.24);
  background: rgba(42, 35, 56, 0.52);
}

[class*="st-key-sample-card"] h3 {
  margin: 0.7rem 0 0.35rem;
  font-family: var(--sans);
  font-size: 0.95rem;
  font-weight: 550;
  line-height: 1.25;
  letter-spacing: -0.02em;
  text-transform: none;
  color: var(--ink);
}

[class*="st-key-sample-card"] p {
  margin: 0 0 0.8rem;
  font-size: 0.78rem;
  line-height: 1.55;
  color: var(--faint);
}

.sample-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.sample-num {
  font-family: var(--mono);
  font-size: 8px;
  letter-spacing: 0.1em;
  color: var(--faint);
}

.sample-tag {
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 0.12rem 0.45rem;
  font-family: var(--mono);
  font-size: 7.5px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--muted);
}

[class*="st-key-sample-btn"] button {
  width: 100%;
  justify-content: space-between;
  min-height: 32px !important;
  padding: 0.25rem 0.45rem !important;
  border: 0 !important;
  background: transparent !important;
  color: var(--lilac) !important;
  font-size: 10.5px !important;
  font-family: var(--mono) !important;
  letter-spacing: 0.04em;
}

[class*="st-key-sample-btn"] button > div {
  width: auto;
  justify-content: flex-start;
}

[class*="st-key-sample-btn"] button::after {
  content: "→";
  margin-left: 0.35rem;
  font-family: var(--sans);
  font-size: 12px;
}

[class*="st-key-sample-btn"] button:hover {
  color: var(--ink) !important;
  background: transparent !important;
}

[class*="st-key-sample-btn"] button p {
  color: inherit !important;
}

/* Bandeja de entrada */
.inbox-live {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  font-family: var(--mono);
  font-size: 8.5px;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--faint);
  white-space: nowrap;
}

.inbox-live i {
  width: 5px;
  height: 5px;
  flex: 0 0 5px;
  border-radius: 50%;
  background: var(--lilac);
  box-shadow: 0 0 10px rgba(201, 184, 255, 0.8);
  animation: inbox-pulse 1.8s ease-in-out infinite;
}

@keyframes inbox-pulse {
  0%, 100% { opacity: 0.45; transform: scale(0.9); }
  50% { opacity: 1; transform: scale(1.15); }
}

[class*="st-key-incoming-card"] {
  position: relative;
  height: 100%;
  background: linear-gradient(180deg, rgba(42, 35, 56, 0.5) 0%, rgba(42, 35, 56, 0.25) 100%);
  border: 1px solid var(--line);
  border-radius: 20px;
  padding: 1rem 1.05rem 0.9rem;
  backdrop-filter: blur(22px);
  -webkit-backdrop-filter: blur(22px);
  transition: border-color 180ms ease, background-color 180ms ease;
}

[class*="st-key-incoming-card"]:hover {
  border-color: rgba(201, 184, 255, 0.26);
  background: rgba(42, 35, 56, 0.55);
}

.incoming-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  padding-right: 1.55rem;
}

.incoming-status {
  display: inline-flex;
  align-items: center;
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 0.12rem 0.45rem;
  font-family: var(--mono);
  font-size: 7.5px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  white-space: nowrap;
}

.incoming-status-nuevo {
  color: #FFC3D6;
  background: rgba(255, 111, 160, 0.08);
  border-color: rgba(255, 111, 160, 0.22);
}

.incoming-status-en_triage {
  color: #DCD1FF;
  background: rgba(201, 184, 255, 0.08);
  border-color: rgba(201, 184, 255, 0.20);
}

.incoming-when {
  font-family: var(--mono);
  font-size: 8px;
  letter-spacing: 0.04em;
  color: var(--faint);
}

.incoming-area {
  margin: 0.7rem 0 0;
  font-family: var(--mono);
  font-size: 8px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--muted);
}

.incoming-excerpt {
  margin: 0.4rem 0 0.7rem;
  font-size: 0.8rem;
  line-height: 1.55;
  color: rgba(242, 242, 245, 0.84);
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
  min-height: 3.7em;
}

.incoming-who {
  margin: 0 0 0.65rem;
  font-size: 10px;
  color: var(--faint);
}

/* Menú de tres puntos en la bandeja */
[class*="st-key-incoming-menu-"] {
  position: absolute !important;
  top: 0.45rem;
  right: 0.45rem;
  width: 27px !important;
  height: 27px !important;
  align-items: center;
  justify-content: center;
  z-index: 5;
}

[class*="st-key-incoming-menu-"] [data-testid="stTooltipHoverTarget"] {
  justify-content: center !important;
}

[class*="st-key-incoming-menu-"] [data-testid="stPopoverButton"] {
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  width: 27px !important;
  height: 27px !important;
  min-height: 27px !important;
  padding: 0 !important;
  border: 1px solid transparent !important;
  border-radius: 50% !important;
  background: transparent !important;
  color: var(--faint) !important;
  font-size: 17px !important;
  line-height: 1 !important;
  box-shadow: none !important;
}

[class*="st-key-incoming-menu-"] [data-testid="stPopoverButton"] p {
  margin: 0 !important;
  font-size: 17px !important;
  line-height: 1 !important;
}

[class*="st-key-incoming-menu-"] [data-testid="stPopoverButton"]:hover {
  border-color: var(--line) !important;
  background: rgba(242, 242, 245, 0.07) !important;
  color: var(--ink) !important;
}

[data-testid="stPopoverBody"] {
  min-width: 220px;
  padding: 0.9rem !important;
  border: 1px solid var(--line) !important;
  border-radius: 14px !important;
  background: var(--glass-deep) !important;
  box-shadow: var(--shadow-soft) !important;
  backdrop-filter: blur(22px);
  -webkit-backdrop-filter: blur(22px);
}

.incoming-menu-title {
  margin: 0 0 0.35rem;
  font-family: var(--mono);
  font-size: 9px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--lilac);
}

.incoming-menu-note {
  margin: 0 0 0.75rem;
  font-size: 11.5px;
  line-height: 1.55;
  color: var(--muted);
}

[class*="st-key-delete-incoming-"] button {
  border-color: rgba(255, 111, 160, 0.28) !important;
  background: rgba(255, 111, 160, 0.10) !important;
  color: #FFC3D6 !important;
}

[class*="st-key-delete-incoming-"] button:hover {
  border-color: rgba(255, 111, 160, 0.45) !important;
  background: rgba(255, 111, 160, 0.18) !important;
}

[class*="st-key-open-incoming"] button {
  width: 100%;
  justify-content: flex-start;
  min-height: 31px !important;
  padding: 0.25rem 0.4rem !important;
  border: 0 !important;
  background: transparent !important;
  color: var(--lilac) !important;
  font-family: var(--mono) !important;
  font-size: 10px !important;
  letter-spacing: 0.03em;
}

[class*="st-key-open-incoming"] button > div {
  width: auto;
  justify-content: flex-start;
}

[class*="st-key-open-incoming"] button p {
  color: inherit !important;
  text-align: left;
}

[class*="st-key-open-incoming"] button::after {
  content: "→";
  margin-left: 0.35rem;
  font-family: var(--sans);
  font-size: 12px;
}

[class*="st-key-open-incoming"] button:hover {
  color: var(--ink) !important;
  background: transparent !important;
}

.inbox-empty {
  background: linear-gradient(180deg, rgba(42, 35, 56, 0.42) 0%, rgba(42, 35, 56, 0.22) 100%);
  border: 1px solid var(--line);
  border-radius: 20px;
  padding: 1.5rem 1.6rem 1.4rem;
  backdrop-filter: blur(22px);
}

.inbox-empty-kicker {
  font-family: var(--mono);
  font-size: 8px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--lilac);
}

.inbox-empty h3 {
  margin: 0.55rem 0 0.35rem;
  font-family: var(--sans);
  font-size: 1.15rem;
  font-weight: 550;
  letter-spacing: -0.025em;
  text-transform: none;
  color: var(--ink);
}

.inbox-empty p {
  margin: 0;
  max-width: 58ch;
  font-size: 0.82rem;
  line-height: 1.6;
  color: var(--muted);
}

.incoming-context {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.55rem;
  margin: 0 0 0.15rem;
  font-family: var(--sans);
  font-size: 11px;
  color: var(--muted);
}

.incoming-context b {
  font-family: var(--mono);
  font-size: 10px;
  color: var(--lilac);
  font-weight: 500;
}

.incoming-context-who {
  margin-left: auto;
  color: var(--faint);
}

[class*="st-key-back_inbox"] button {
  min-height: 26px !important;
  padding: 0.1rem 0 !important;
  font-family: var(--mono) !important;
  font-size: 9px !important;
  letter-spacing: 0.04em;
  color: var(--faint) !important;
}

[class*="st-key-back_inbox"] button:hover {
  color: var(--ink) !important;
}

[data-testid="stForm"] {
  margin-top: 1.5rem;
  background: linear-gradient(180deg, rgba(42, 35, 56, 0.48) 0%, rgba(42, 35, 56, 0.28) 100%);
  border: 1px solid var(--line);
  border-radius: 22px;
  padding: 1.15rem 1.2rem;
  backdrop-filter: blur(22px);
  -webkit-backdrop-filter: blur(22px);
}

/* Guía */
[class*="st-key-guia-doc"],
[class*="st-key-guia-doc"] [data-testid="stMarkdownContainer"] {
  max-width: 46rem !important;
}

[class*="st-key-guia-doc"] h2 {
  margin: 2.4rem 0 0.8rem;
  padding-top: 1.3rem;
  border-top: 1px solid var(--line);
  font-size: clamp(1.35rem, 1.1rem + 0.8vw, 1.7rem);
  font-weight: 540;
  letter-spacing: -0.035em;
}

[class*="st-key-guia-doc"] h2:first-child {
  margin-top: 0;
  padding-top: 0;
  border-top: 0;
}

[class*="st-key-guia-doc"] h3 {
  margin-top: 1.4rem;
  color: var(--lilac);
}

[class*="st-key-guia-doc"] p,
[class*="st-key-guia-doc"] li {
  font-size: 0.875rem;
  line-height: 1.75;
  color: rgba(242, 242, 245, 0.74);
}

[class*="st-key-guia-doc"] strong {
  color: var(--ink);
}

[class*="st-key-guia-doc"] ol,
[class*="st-key-guia-doc"] ul {
  padding-left: 1.2rem;
}

[class*="st-key-guia-doc"] li::marker {
  color: var(--lilac);
  font-family: var(--mono);
  font-size: 0.8em;
}

/* Diálogo */
[data-testid="stDialog"] {
  background: rgba(4, 3, 8, 0.58);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
}

[data-testid="stDialog"] > div:has(> section[role="dialog"]) {
  width: min(560px, calc(100vw - 2rem)) !important;
  max-width: none !important;
  overflow-x: hidden !important;
  overflow-y: auto !important;
}

[data-testid="stDialog"] section[role="dialog"],
div[role="dialog"] {
  width: min(560px, calc(100vw - 2rem)) !important;
  max-height: min(88vh, 960px) !important;
  background: rgba(18, 13, 26, 0.97) !important;
  color: var(--ink) !important;
  border: 1px solid rgba(201, 184, 255, 0.20) !important;
  border-radius: 26px !important;
  box-shadow: 0 40px 120px rgba(0, 0, 0, 0.72) !important;
  backdrop-filter: blur(30px);
  -webkit-backdrop-filter: blur(30px);
}

[data-testid="stDialog"] h2,
div[role="dialog"] h2 {
  font-family: var(--sans) !important;
  font-weight: 540 !important;
  letter-spacing: -0.035em !important;
  color: var(--ink) !important;
}

[data-testid="stDialog"] [data-testid="stVerticalBlock"] {
  gap: 0.55rem !important;
}

[data-testid="stDialog"] [data-testid="stDialogBody"] {
  padding-top: 0.4rem;
}

/* Utilidades */
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

.mono {
  font-family: var(--mono);
  font-variant-numeric: tabular-nums;
}

.muted {
  color: var(--muted);
}

/* Scrollbars */
* {
  scrollbar-width: thin;
  scrollbar-color: rgba(201, 184, 255, 0.22) transparent;
}

::-webkit-scrollbar {
  width: 8px;
  height: 8px;
}

::-webkit-scrollbar-track {
  background: transparent;
}

::-webkit-scrollbar-thumb {
  background: rgba(201, 184, 255, 0.18);
  border-radius: 999px;
}

::-webkit-scrollbar-thumb:hover {
  background: rgba(201, 184, 255, 0.32);
}

/* Adaptación */
@media (max-width: 1100px) {
  [data-testid="stMainBlockContainer"] {
    padding: 1.75rem 1.75rem 5rem;
  }
  .board {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 900px) {
  [data-testid="stMainBlockContainer"] {
    padding: 1.35rem 1.15rem 4.5rem;
  }
  [data-testid="stMain"] [data-testid="stHorizontalBlock"] {
    flex-wrap: wrap !important;
    gap: 0.65rem !important;
  }
  [data-testid="stMain"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
    flex: 1 1 100% !important;
    width: 100% !important;
    min-width: 100% !important;
  }
  [data-testid="stMain"] [data-testid="stHorizontalBlock"]:has([class*="st-key-followup_question"]) {
    flex-wrap: nowrap !important;
    align-items: flex-end !important;
  }
  [data-testid="stMain"] [data-testid="stHorizontalBlock"]:has([class*="st-key-followup_question"]) > [data-testid="stColumn"] {
    flex: 1 1 auto !important;
    width: auto !important;
    min-width: 0 !important;
  }
  [data-testid="stMain"] [data-testid="stHorizontalBlock"]:has([class*="st-key-send_followup"]) > [data-testid="stColumn"]:last-child {
    flex: 0 0 46px !important;
    width: 46px !important;
    min-width: 46px !important;
  }
  .page-head h1 {
    font-size: clamp(2.2rem, 8vw, 3.1rem);
  }
  .ticket {
    padding: 1.25rem 1.2rem 1.15rem;
  }
  .ticket-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .ticket-cols {
    grid-template-columns: 1fr;
    gap: 1.2rem;
  }
  .board {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .sheet-list li {
    grid-template-columns: 7rem 1fr;
  }
  [class*="st-key-entrada-slab"],
  [class*="st-key-panel-corrida"],
  [class*="st-key-respuesta-sugerida"] {
    padding: 1.2rem 1.15rem;
    border-radius: 22px;
  }
}

@media (max-width: 768px) {
  [data-testid="stSidebar"] {
    position: fixed !important;
    inset: 0 auto 0 0 !important;
    width: 264px !important;
    min-width: 264px !important;
    height: 100dvh;
    z-index: 1000;
    transform: translateX(0);
    transition: transform 280ms cubic-bezier(0.22, 0.8, 0.24, 1);
    box-shadow: 34px 0 90px rgba(0, 0, 0, 0.58);
  }
  [data-testid="stSidebar"][data-collapsed="true"] {
    width: 264px !important;
    min-width: 264px !important;
    border-right: 1px solid var(--line);
    transform: translateX(-100%);
    overflow: hidden;
  }
  [data-testid="stMain"] {
    width: 100% !important;
  }
  [data-testid="stMain"]::after {
    content: "";
    position: fixed;
    inset: 0;
    z-index: 900;
    background: rgba(4, 3, 8, 0.5);
    backdrop-filter: blur(3px);
    -webkit-backdrop-filter: blur(3px);
    opacity: 0;
    pointer-events: none;
    transition: opacity 280ms ease;
  }
  body:has([data-testid="stSidebar"][data-collapsed="false"]) [data-testid="stMain"]::after {
    opacity: 1;
  }
  [data-testid="stMainBlockContainer"] {
    padding-top: 3.7rem;
  }
  [data-testid="stSidebarHeader"] {
    padding-top: 0.55rem !important;
  }
}

@media (max-width: 640px) {
  [data-testid="stMainBlockContainer"] {
    padding: 3.6rem 0.9rem 4rem;
  }
  .page-head {
    margin-bottom: 1.5rem;
  }
  .page-head h1 {
    font-size: 2.2rem;
  }
  .page-head .deck {
    font-size: 0.875rem;
  }
  .ticket-grid {
    grid-template-columns: 1fr;
  }
  .board {
    grid-template-columns: 1fr;
  }
  .sheet-list li {
    grid-template-columns: 1fr;
    gap: 0.1rem;
  }
  .samples-head {
    flex-direction: column;
    gap: 0.3rem;
  }
  .samples-hint {
    display: none;
  }
  .composer-state {
    text-align: left;
  }
  [class*="st-key-msg-user"] {
    max-width: 92%;
  }
  [class*="st-key-entrada-slab"]::before {
    opacity: 0.2;
  }
  .hide-sm {
    display: none;
  }
}

@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
  [data-testid="stAppViewContainer"]::before,
  [data-testid="stAppViewContainer"]::after,
  [class*="st-key-entrada-slab"]::before {
    animation: none !important;
  }
  [data-testid="stSpinner"] p {
    -webkit-text-fill-color: var(--ink);
    background: none;
  }
}

:focus-visible {
  outline-color: var(--lilac);
}
"""


INTAKE_CSS = """
[data-testid="stSidebar"],
[data-testid="stHeader"] {
  display: none !important;
}

[data-testid="stMainBlockContainer"] {
  max-width: 780px;
  padding: 3.5rem 1.5rem 5rem;
}

.intake-brand {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 2.6rem;
}

.intake-brand .side-brand-text {
  font-size: 18px;
}

.intake-kicker {
  margin: 0 0 0.55rem;
  font-family: var(--mono);
  font-size: 9px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: var(--lilac);
}

.intake-title {
  margin: 0;
  max-width: 14ch;
  font-size: clamp(2.7rem, 7vw, 4.4rem);
  font-weight: 520;
  line-height: 0.96;
  letter-spacing: -0.05em;
  color: var(--ink);
}

.intake-deck {
  max-width: 54ch;
  margin: 1rem 0 0;
  font-size: 0.93rem;
  line-height: 1.68;
  color: var(--muted);
}

.intake-form-note {
  max-width: 56ch;
  margin: 0.4rem 0 1.2rem;
  font-family: var(--mono);
  font-size: 9px;
  line-height: 1.65;
  letter-spacing: 0.03em;
  color: var(--faint);
}

.intake-honeypot,
[class*="st-key-intake-honeypot"] {
  position: absolute !important;
  left: -10000px !important;
  width: 1px !important;
  height: 1px !important;
  overflow: hidden !important;
}

[class*="st-key-intake-success-wrap"] {
  margin-top: 1.5rem !important;
  gap: 1rem !important;
}

[class*="st-key-intake-success-wrap"] [data-testid="stMarkdownContainer"] {
  margin-bottom: 0 !important;
}

.intake-success {
  background: linear-gradient(180deg, rgba(42, 35, 56, 0.55) 0%, rgba(42, 35, 56, 0.28) 100%);
  border: 1px solid rgba(201, 184, 255, 0.2);
  border-radius: 24px;
  padding: 1.6rem 1.7rem 1.5rem;
  box-shadow: var(--shadow-soft);
  backdrop-filter: blur(22px);
  -webkit-backdrop-filter: blur(22px);
}

.intake-success-kicker {
  font-family: var(--mono);
  font-size: 8.5px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--lilac);
}

.intake-success h2 {
  margin: 0.7rem 0 0.5rem;
  font-size: clamp(1.6rem, 4vw, 2.2rem);
  font-weight: 520;
  letter-spacing: -0.04em;
}

.intake-success p {
  max-width: 52ch;
  margin: 0;
  font-size: 0.86rem;
  line-height: 1.65;
  color: var(--muted);
}

.intake-folio {
  display: inline-flex;
  margin-top: 1.1rem;
  border: 1px solid rgba(201, 184, 255, 0.2);
  border-radius: 999px;
  background: rgba(201, 184, 255, 0.07);
  padding: 0.25rem 0.65rem;
  font-family: var(--mono);
  font-size: 10px;
  letter-spacing: 0.06em;
  color: var(--lilac);
}

.intake-foot {
  margin: 2rem 0 0;
  font-family: var(--mono);
  font-size: 9px;
  line-height: 1.6;
  letter-spacing: 0.03em;
  color: var(--faint);
}

[data-testid="stMainBlockContainer"]:has(.intake-title) {
  animation: rise-in 520ms cubic-bezier(0.22, 0.8, 0.24, 1) both;
}

@media (max-width: 640px) {
  [data-testid="stMainBlockContainer"] {
    padding: 2.2rem 1rem 4rem;
  }
  .intake-title {
    font-size: 2.7rem;
  }
  .intake-brand {
    margin-bottom: 2rem;
  }
}
"""


def inject_css() -> None:
    st.markdown(f"<style>{APP_CSS}</style>", unsafe_allow_html=True)


def inject_intake_css() -> None:
    st.markdown(f"<style>{INTAKE_CSS}</style>", unsafe_allow_html=True)


def esc(value: object) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def severity_stamp(severity: str) -> str:
    severity = severity if severity in SEVERITY_WORDS else "P3"
    word = SEVERITY_WORDS[severity]
    return (
        f'<span class="stamp stamp-{severity.lower()}">'
        f"{esc(severity)} · {esc(word)}"
        "</span>"
    )


def status_tag(status: str) -> str:
    tone = STATUS_TONES.get(status, "nuevo")
    label = STATUS_LABELS.get(status, status or "Nuevo")
    return f'<span class="status status-{tone}">{esc(label)}</span>'


def notice(kind: str, title: str, body: str) -> str:
    kind = kind if kind in {"ok", "warn", "error", "info"} else "info"
    return (
        f'<div class="notice notice-{kind}">'
        f"<strong>{esc(title)}</strong> "
        f"<span>{body}</span>"
        "</div>"
    )


def tag_chips(labels: Iterable[str]) -> str:
    chips = "".join(
        f'<span class="tag-chip">{esc(label)}</span>' for label in labels
    )
    return f'<div class="ticket-tags">{chips}</div>' if chips else ""


def fmt_pct(value: float) -> str:
    try:
        return f"{float(value):.0%}"
    except (TypeError, ValueError):
        return "0%"


def fmt_int(value: float) -> str:
    try:
        return f"{int(round(float(value))):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "0"


def fmt_ms(value: float) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "0 ms"
    if number >= 1000:
        seconds = f"{number / 1000:.2f}".replace(".", ",")
        return f"{seconds} s"
    return f"{number:,.0f}".replace(",", ".") + " ms"


def fmt_usd(value: float) -> str:
    try:
        return f"{float(value):.6f}"
    except (TypeError, ValueError):
        return "0.000000"


def fmt_date(value: str) -> str:
    text = (value or "").replace("T", " ")
    return text[:16] if text else "Sin fecha"
