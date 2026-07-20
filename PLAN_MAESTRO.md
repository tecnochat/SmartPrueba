# SmartSheets — Plan Maestro

> "No estamos construyendo una aplicación para Google Sheets. Estamos construyendo una plataforma de agentes de IA donde Google Sheets es la primera herramienta."

---

## 🎯 Visión del Proyecto

Crear una plataforma **Open Source** que permita construir asistentes inteligentes conectados a Google Sheets mediante un Agente de IA.

El usuario **únicamente conversa con un chat**. El agente interpreta la intención, organiza la información, crea o modifica automáticamente la estructura de Google Sheets y responde como si fuera un asistente personal.

### El usuario podrá:
- Instalarlo gratuitamente
- Modificarlo
- Desplegarlo donde quiera
- Utilizar su propia API Key

Y para quienes no quieran instalar nada, existirá una versión **Cloud (SaaS)**.

---

## 📡 Estado Actual del Proyecto

| # | Módulo | Estado |
|---|--------|--------|
| 1 | **Arquitectura** — Monorepo Next.js + FastAPI | ✅ Completo |
| 2 | **Frontend** — Chat PWA responsive + Voz | ✅ Completo |
| 3 | **Backend** — API REST + Swagger + Logging | ✅ Completo |
| 4 | **Agent Runtime** — Ciclo del agente + Tool Calling | ✅ Completo |
| 5 | **Multi-Proveedor IA** — Gemini, OpenAI, Claude, DeepSeek | ✅ Completo |
| 6 | **Google Sheets** — Lectura/escritura con Service Account | ✅ Completo |
| 7 | **Schema Manager** — Estructura dinámica de hojas | ✅ Completo |
| 8 | **Tool Manager** — 7 herramientas registrables | ✅ Completo |
| 9 | **Configuración** — .env centralizado (sin UI) | ✅ Completo |
| 10 | **Docker** — Dockerfiles + Docker Compose | ✅ Completo |
| 11 | **Deploy** — Railway + GitHub | ✅ Completo |

> 📋 **Detalles técnicos, stack, comandos y estado real del código → ver [AGENT.md](AGENT.md)**

## 🧠 Filosofía del Proyecto

La IA **no conoce Google Sheets**. Solo conoce herramientas.

No estamos creando una integración con Google Sheets. Estamos creando **un motor de agentes**. Google Sheets será solamente la **primera herramienta**.

En el futuro podrán agregarse sin cambiar el frontend:
Notion · Airtable · PostgreSQL · MySQL · Supabase · Gmail · Calendar · Drive

---

## 📺 Roadmap del Canal

Cada video agrega una capacidad nueva a la misma plataforma (no proyectos aislados):

| Episodio | Contenido | Estado |
|----------|-----------|--------|
| 1 | Arquitectura y monorepo | ✅ Publicado |
| 2 | Chat responsive con Next.js | ✅ Publicado |
| 3 | FastAPI y la API REST | ✅ Publicado |
| 4 | Primer Agent Runtime | ✅ Publicado |
| 5 | Integración con Gemini | ✅ Publicado |
| 6 | Conexión con Google Sheets | ✅ Publicado |
| 7 | Schema Manager dinámico | ✅ Publicado |
| 8 | Registro automático de gastos | ✅ Publicado |
| 9 | Dashboard con gráficos | ✅ Publicado |
| 10 | Docker y despliegue en Railway | ✅ Publicado |
| 11 | Publicación del proyecto Open Source | ✅ Publicado |

| Temporada | Contenido | Estado |
|-----------|-----------|--------|
| T2 | CRM inteligente | 🔜 Próximo |
| T3 | Inventario inteligente | 📅 Planeado |
| T4 | Facturación inteligente | 📅 Planeado |
| T5 | Dashboard SaaS y suscripciones | 📅 Planeado |

---

## 🏗️ Distribución del Proyecto

### Edición Open Source
Repositorio GitHub · Docker · Deploy en Railway · API propia · Google Sheets · Gemini · Next.js

**Todo gratuito.**

### Edición Cloud (SaaS)
Mismo código, agregando: usuarios · autenticación · pagos · suscripciones · panel administrativo · límites · configuración centralizada

---

## 🔗 Enlaces

| Recurso | URL |
|---------|-----|
| Repositorio | GitHub |
| Documentación técnica | [AGENT.md](AGENT.md) |
| Documentación visual | [smartsheets-docs.html](smartsheets-docs.html) |
