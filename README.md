# 🌿 SmartSheets

**Motor de Agentes Inteligentes para Google Sheets** — Chat IA + Voz + Streaming + PWA

Construye asistentes de IA que conversan contigo, entienden voz y gestionan automaticamente tus hojas de calculo.

[![Python](https://img.shields.io/badge/Python-3.13+-22C55E?style=flat&logo=python&logoColor=white)](https://python.org)
[![Next.js](https://img.shields.io/badge/Next.js-15+-22C55E?style=flat&logo=next.js&logoColor=white)](https://nextjs.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-22C55E?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![License](https://img.shields.io/badge/License-MIT-22C55E?style=flat)](LICENSE)

---

## 🚀 Inicio Rapido (Desarrollo Local)

```bash
# 1. Clonar el repositorio
git clone https://github.com/tu-usuario/smartsheets.git
cd smartsheets

# 2. Backend
cd backend
pip install -r requirements.txt
python -m uvicorn api.main:app --reload --port 8000

# 3. Frontend (otra terminal)
cd apps/web
npm install
npm run dev
```

> Abre http://localhost:3000 y empieza a chatear con tu asistente IA.

---

## 🐳 Despliegue con Docker

El backend puede empaquetarse con Docker (usa `docker/Dockerfile.backend`).

```bash
docker build -f docker/Dockerfile.backend -t smartsheets-backend .
docker run -p 8000:8000 --env-file .env smartsheets-backend
```

---

## 🛠️ Stack

| Tecnologia | Version | Proposito |
|-----------|---------|-----------|
| **Next.js** | 15+ (App Router) | Frontend PWA + SSR |
| **React** | 19+ | UI componentes |
| **FastAPI** | 0.115+ | API REST |
| **Python** | 3.13+ | Backend y agente |
| **Google Sheets API** | v4 | Hojas de calculo |
| **Gemini / DeepSeek / OpenAI / Claude** | API | Motor IA |
| **SQLite** | 3.x | Persistencia |
| **Docker** | 27+ | Empaquetado |

## 📚 Modulos

| # | Modulo | Descripcion |
|---|--------|-------------|
| 1 | Arquitectura | Monorepo con Next.js + FastAPI |
| 2 | Frontend | Chat PWA responsive + Voz |
| 3 | Backend | API REST + Swagger + Logging |
| 4 | **Agent Runtime** | Ciclo del agente + Tool Calling |
| 5 | Proveedor IA | Gemini, OpenAI, Claude, DeepSeek |
| 6 | Google Sheets | Lectura/escritura con Service Account |
| 7 | **Schema Manager** | Estructura dinamica de hojas |
| 8 | Tool Manager | 7 herramientas registrables |
| 9 | Configuracion | .env centralizado (sin UI) |
| 10 | Docker | Dockerfile backend |
| 11 | Deploy | Railway + GitHub |

---

## 🌐 Despliegue en Railway (2 proyectos)

SmartSheets necesita **2 servicios independientes** en Railway con el **mismo repositorio**.

---

### 🔧 Proyecto 1 — Backend (API)

| Paso | Acción |
|------|--------|
| 1 | Crea un proyecto en [Railway](https://railway.app) | **Deploy from GitHub repo** |
| 2 | Selecciona tu repositorio |
| 3 | Railway usa `railway.json` | `docker/Dockerfile.backend` automáticamente |
| 4 | Agrega estas **variables de entorno**: |

| Variable | Ejemplo | Dónde obtenerla |
|----------|---------|-----------------|
| `ACTIVE_PROVIDER` | `deepseek` | deepseek, gemini, openai o claude |
| `DEEPSEEK_API_KEY` | `sk-...` | https://platform.deepseek.com |
| `GOOGLE_APPLICATION_CREDENTIALS_JSON` | `{"type": "service_account"...}` | Google Cloud Console |
| `GOOGLE_SHEET_ID` | `1BxiMVs0XRA5...` | URL de tu Google Sheet |

> Verifica con `/health` al final de tu URL → `{"status":"ok"}`

---

### 🖥️ Proyecto 2 — Frontend (Next.js)

| Paso | Acción |
|------|--------|
| 1 | **New Project** | **Deploy from GitHub repo** |
| 2 | Selecciona el **mismo repositorio** |
| 3 | En **Root Directory** pon: `apps/web` |
| 4 | Railway detecta Next.js (Nixpacks) vía `apps/web/railway.json` |
| 5 | Agrega esta **variable de entorno**: |

| Variable | Valor |
|----------|-------|
| `NEXT_PUBLIC_API_URL` | `https://[tu-backend].railway.app` |

---

### ➡️ Flujo final

| Proyecto | Root Directory | Build | Puerto |
|----------|---------------|-------|--------|
| Backend | `/` (raíz) | `railway.json` → Docker | 8000 |
| Frontend | `apps/web` | `railway.json` → Nixpacks | 3000 |

---

## 🔑 Variables de Entorno

Copia `.env.example` a `.env` y completa tus claves:

```env
# Proveedor activo
ACTIVE_PROVIDER=deepseek

# API Key del proveedor
DEEPSEEK_API_KEY=sk-tu-api-key

# Google Sheets (Service Account en formato JSON)
GOOGLE_APPLICATION_CREDENTIALS_JSON='{"type": "service_account", ...}'
GOOGLE_SHEET_ID=id-de-tu-google-sheet

# Backend
API_HOST=0.0.0.0
API_PORT=8000

# Frontend
NEXT_PUBLIC_API_URL=http://localhost:8000
```

---

## 📁 Estructura del Proyecto

```
smartsheets/
├── apps/web/              # Frontend Next.js 15 (PWA)
├── backend/
│   ├── api/               # FastAPI REST
│   ├── agent/             # Agent Runtime
│   ├── providers/         # Proveedores IA
│   ├── tools/             # Tool Manager + 7 herramientas
│   ├── services/          # Sheets, Auth, Memoria
│   ├── schema_manager/    # Estructura dinamica
│   ├── data/              # Datos locales
│   └── __tests__/         # 48 tests
├── docker/                # Dockerfile backend
├── CLAUDE.md              # Base de conocimiento IA
├── PLAN_MAESTRO.md        # Visión, roadmap y estado del proyecto
├── INSTRUCCIONES_AGENTE.md # Prompt para que un agente IA construya el proyecto
└── smartsheets-docs.html  # Documentacion visual
```

---

## 🧪 Tests

```bash
cd backend && python -m pytest __tests__/ -v
# 48 tests, 48 passed
```

---

## 🎯 Funcionalidades

- ✅ **Chat IA** con streaming de respuestas
- ✅ **Tool calling** nativo (7 herramientas)
- ✅ **Reconocimiento de voz** (Web Speech API)
- ✅ **Historial persistente** (SQLite)
- ✅ **PWA instalable** en dispositivos moviles
- ✅ **4 proveedores IA** intercambiables
- ✅ **Schema Manager** (creacion automatica de hojas)
- ✅ **Almacenamiento hibrido** (Sheets real + JSON local)
- ✅ **48 tests** automatizados
- ✅ **Tema oscuro** profesional

---

## 📄 Licencia

MIT — Usalo, modificarlo y compartelo libremente.

---

> **Hecho con ❤️ para la comunidad open source**
> [YouTube](https://youtube.com) · [GitHub](https://github.com)
