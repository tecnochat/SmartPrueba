# SmartSheets — Guía del Proyecto

> 🧭 **Plan maestro del proyecto → [PLAN_MAESTRO.md](PLAN_MAESTRO.md)** (visión, roadmap, checkboxes de progreso)
>
> Este archivo es la guía técnica. El plan general está en PLAN_MAESTRO.md.

## Stack Tecnológico

| Tecnología | Versión | Propósito |
|-----------|---------|-----------|
| Node.js | 22 LTS | Entorno JavaScript |
| Python | 3.13+ | Backend y agente |
| Next.js | 15+ (App Router) | Frontend PWA |
| React | 19+ | UI componentes |
| FastAPI | 0.115+ | API REST |
| Google Sheets API | v4 | Hojas de cálculo |
| Gemini API | google-genai-sdk | Motor IA principal |
| OpenAI API | Python SDK 1.x | Proveedor alternativo |
| DeepSeek API | OpenAI-compatible | Proveedor alternativo |
| Claude API | anthropic-sdk | Proveedor alternativo |
| Docker | 27+ | Empaquetado (solo al final) |

## Tema Visual

- **Modo oscuro**: fondo #14162B, secundario #20233C, terciario #262A45
- **Color primario**: #22C55E (verde)
- **Gradiente**: linear-gradient(90deg, #22C55E 0%, #4ADE80 100%)
- **Texto**: #FFFFFF primario, #B8BED8 secundario
- **Bordes**: #3A4065, separadores #2E3354

## Estructura del Proyecto

```
smartsheets/
├── apps/web/          # Next.js (App Router, TypeScript, Tailwind)
│   ├── src/
│   │   ├── app/       # layout.tsx, page.tsx, globals.css
│   │   ├── components/# ChatUI, MessageBubble, Sidebar, ConfigPanel
│   │   ├── hooks/     # useChat, useConfig, useSpeechRecognition
│   │   └── lib/       # api.ts, types.ts
│   ├── public/        # logo.png, manifest.json, sw.js
│   └── package.json
├── backend/
│   ├── api/           # FastAPI (routes, models, dependencies, store, middleware)
│   ├── agent/         # Agent Runtime (core, prompts, validation)
│   ├── providers/     # Proveedores IA (Gemini, OpenAI, Claude, DeepSeek)
│   ├── tools/         # Tool Manager + 7 herramientas Google Sheets
│   ├── services/      # Sheets, Auth, Memory, Hybrid/Local storage
│   ├── schema_manager/# Estructura dinámica de hojas (conectado)
│   ├── data/sheets/   # Almacenamiento local JSON
│   └── __tests__/     # 47 tests backend
├── docker/            # Dockerfile.backend (Railway)
├── PLAN_MAESTRO.md    # Visión, roadmap y estado del proyecto
├── INSTRUCCIONES_AGENTE.md  # Prompt para que un agente IA construya el proyecto
├── start_backend.bat  # Script inicio backend Windows
└── start_frontend.bat # Script inicio frontend Windows
```

## Comandos de Desarrollo

```bash
# Backend (desarrollo local — sin Docker)
cd backend
python -m uvicorn api.main:app --reload --port 8000

# Frontend (desarrollo local — sin Docker)
cd apps/web
npm run dev              # Puerto 3000

# Windows: scripts de inicio (limpian puerto/caché automáticamente)
start_backend.bat
start_frontend.bat

# Docker (solo backend)
docker build -f docker/Dockerfile.backend -t smartsheets-backend .
docker run -p 8000:8000 --env-file .env smartsheets-backend
```

## Variables de Entorno (.env)

```
ACTIVE_PROVIDER=deepseek|gemini|openai|claude
DEEPSEEK_API_KEY=sk-...
GOOGLE_APPLICATION_CREDENTIALS_JSON='{...json de service account...}'
GOOGLE_SHEET_ID=id-de-tu-sheet
```

Toda la configuración se lee desde .env. No hay formularios en la UI.

## Hojas Predefinidas (Schema Manager)

El sistema crea automaticamente estas hojas con su estructura al primer uso:

| Hoja | Columnas | Herramienta |
|------|----------|-------------|
| **Clientes** | ID | Nombre | Email | Telefono | Descripcion | registrador_cliente |
| **Gastos** | ID | Descripcion | Categoria | Monto | Fecha | registrador_gasto |
| **Facturas** | ID | Cliente | Concepto | Importe | Fecha | Numero Factura | registrador_factura |

Cada herramienta genera un ID automatico y lee los encabezados existentes para escribir en la columna correcta.
Para hojas personalizadas: primero creala con crear_hoja, luego usa insertar_fila para agregar datos.

## Convenciones de Código

- **Python**: Type hints obligatorios en todas las funciones
- **TypeScript**: Strict mode, interfaces sobre types cuando sea posible
- **Nombres**: snake_case para Python, camelCase para TypeScript/React
- **Componentes React**: functional components con hooks, no clases
- **API**: Modelos Pydantic para validación en backend
- **Tools**: Cada herramienta hereda de `BaseTool` y se registra con decorador `@tool`

## Patrones de Diseño

- **Provider Pattern**: Todos los proveedores IA implementan `BaseProvider`
- **Tool Registry Pattern**: Las herramientas se registran con decoradores `@tool`
- **Strategy Pattern**: El Agent Runtime selecciona proveedor según ACTIVE_PROVIDER
- **Hybrid Storage Pattern**: Intenta Google Sheets real, fallback a JSON local
- **Schema Pattern**: Schema Manager conectado al Agent Runtime para crear hojas y columnas automáticamente

## ⚠️ VERIFICACIÓN PRE-IMPLEMENTACIÓN (LEER ANTES DE MODIFICAR)

Esta sección es **OBLIGATORIA**. Debe ejecutarse antes de iniciar cualquier cambio
y al finalizar para confirmar que no se introdujeron regresiones.

---

### 🔴 PASO 0 — Diagnóstico inicial (ANTES de tocar código)

Ejecutar estos comandos y confirmar que todo está verde:

```bash
# 1. Tests del backend (deben pasar 47/47)
cd backend && python -m pytest __tests__/ -v

# 2. Build del frontend (debe compilar sin errores)
cd apps/web && rm -rf .next && npx next build

# 3. Backend arranca (debe responder /health)
cd backend && python -m uvicorn api.main:app --port 8001 &
curl http://localhost:8001/health

# 4. Chat endpoint funciona (responde en modo demo o con API Key)
curl -X POST http://localhost:8001/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Hola"}'
```

> ⚠️ Si cualquiera de estos pasos falla, **NO continuar** hasta resolverlo.

---

### 🟡 PASO 1 — Antes de modificar un archivo

- [ ] Identificar TODOS los archivos que importan o dependen del archivo a modificar
- [ ] Verificar que el cambio no rompa la consistencia de `API_BASE` (hay 5 archivos con URL hardcodeada)
- [ ] Si se modifica un provider, verificar que los otros 3 providers siguen importando
- [ ] Si se modifica una tool, verificar que el streaming + endpoint normal la ejecutan
- [ ] Si se modifica el frontend, limpiar `.next/` después y rebuildear

---

### 🟢 PASO 2 — Implementar el cambio

Reglas durante la implementación:

| Regla | Explicación |
|-------|-------------|
| **No eliminar funciones sin verificar** | Buscar `grep -r "nombre_funcion"` en todo el proyecto |
| **No hardcodear URLs** | Usar `API_BASE` desde `lib/api.ts`, no `"http://localhost:8000"` |
| **No duplicar lógica** | Si ya existe un hook (`useChat`, `useConfig`), usarlo, no copiar su lógica |
| **No agregar dependencias innecesarias** | Verificar si ya existe antes de `npm install` o `pip install` |
| **No dejar código comentado** | Si no se necesita, eliminarlo |
| **No print() de debug** | Usar logging.getLogger() |

---

### 🟣 PASO 3 — Post-verificación (DESPUÉS del cambio)

```bash
# 1. Tests siguen pasando
cd backend && python -m pytest __tests__/ -v

# 2. Frontend build exitoso
cd apps/web && rm -rf .next && npx next build

# 3. La funcionalidad modificada funciona
# (probar con curl o desde el navegador)

# 4. Funcionalidades NO modificadas también funcionan
# Probar al menos 2 endpoints diferentes y el chat normal
```

---

### 📋 Checklist rápido (para copiar en cada tarea)

```
□ Paso 0: tests + build iniciales pasan
□ Paso 1: dependencias del archivo identificadas
□ Paso 2: implementación sin violar reglas
□ Paso 3: tests + build post-cambio pasan
□ Paso 3b: regresión verificada (lo no modificado sigue funcionando)
```

---

## 🔍 ARQUITECTURA CRÍTICA (NO MODIFICAR SIN ENTENDER)

```
Frontend (Next.js 15)
  ├── /chat (POST) ──► AgentRuntime.process_message() ──► Provider.generate()
  │                                                    ──► ToolCaller.parse_tool_call()
  │                                                    ──► _execute_tool_cycle()
  │
  ├── /chat/stream (POST) ──► AgentRuntime.process_message() (completo)
  │                               └── resultado se streamea en chunks SSE
  │
  └── /chat/speech ──► useSpeechRecognition.ts ──► Web Speech API (navegador)
                          └── transcripción → input → send()

Backend (FastAPI)
  ├── AgentRuntime: ciclo completo (prompt → generar → parsear → ejecutar → responder)
  │   └── Inyecta fecha/hora actual en system_prompt
  │   └── Schema Manager: asegura hojas/columnas antes de ejecutar tools
  ├── Providers: BaseProvider.generate() + generate_response_stream()
  ├── Tools: @tool decorator → ToolRegistry → execute() (7 herramientas)
  └── Storage: HybridStorage → SheetsService real o LocalStorage JSON
                └── list_sheets() combina Google Sheets + JSON local
```

### Flujo de datos al pedir un reporte

```
Usuario: "Dame un reporte de gastos"
  → 1. AgentRuntime recibe mensaje (con fecha/hora actual en prompt)
  → 2. LLM recibe system_prompt + tools (nativas)
  → 3. LLM devuelve tool_call: listar_hojas()
  → 4. ToolCaller parsea → ToolRegistry ejecuta → resultado real
  → 5. LLM recibe resultado → devuelve tool_call: consultar_sheet("Gastos")
  → 6. ToolCaller parsea → ToolRegistry ejecuta → datos reales
  → 7. LLM genera respuesta final en texto con tabla markdown
  → 8. Frontend renderiza con ReactMarkdown + remark-gfm
```

---

## 🧪 TESTS

```bash
# Backend (47 tests)
cd backend && python -m pytest __tests__/ -v

# Frontend (pendiente de implementar)
cd apps/web && npm test
```

### Cobertura actual de tests

| Módulo | Tests | Cubre |
|--------|-------|-------|
| Agent Runtime | 15 | ToolCaller, Validator, SystemPrompt |
| API endpoints | 9 | Health, Chat, Config, Sheets |
| Services | 10 | MemoryService (SQLite), LocalStorage |
| Tools | 6 | Decorador @tool, Registry |

### Lo que NO tiene tests (cuidado al modificar)

- Providers (gemini, openai, claude, deepseek)
- HybridStorage / SheetsService
- Auth
- Middleware
- Frontend (0%)

---

## 🚫 CÓDIGO MUERTO CONOCIDO (no restaurar)

| Archivo | Estado | Notas |
|---------|--------|-------|
| `config/settings.py` | Eliminado | Código muerto eliminado. Usar `api/store.py` en su lugar. |
| `api/store.py` | En uso mínimo | Solo `config.py` lo usa. |
| `services/auth.py::AuthService` | Eliminado | Solo se usa `verify_api_key()` como función. |
| `rehype-raw` | Eliminado | Dependencia fantasma eliminada de package.json. |

---

## 🔗 NOTAS TÉCNICAS

| Aspecto | Detalle |
|---------|---------|
| DeepSeek devuelve tool_calls en vez de texto | El `_execute_tool_cycle` tiene loop recursivo para ejecutar tool_calls encadenados |
| Streaming con tool calling requiere `run_in_executor` | El AgentRuntime no es async nativo, se ejecuta en thread separado |
| Google Sheets propagation delay | `append_row()` reintenta hasta 3 veces si la hoja fue recién creada |
| Railway: SQLite no persiste sin Volume | Usar "Attach Volume" con Mount Path = `/data` + variable `DATA_DIR=/data` |

---

## 🗑️ Gestión del Historial

| Endpoint | Método | Descripción |
|----------|--------|-------------|
| `/api/chat/conversations` | GET | Listar todas las conversaciones |
| `/api/chat/conversations/{id}` | GET | Obtener mensajes de una conversación |
| `/api/chat/conversations/{id}` | DELETE | Eliminar conversación individual |
| `/api/chat/history` | DELETE | Eliminar TODO el historial |

**Frontend:** El sidebar tiene botón 🗑️ por conversación (hover) y botón "Eliminar todo" con confirmación.

---

## Funcionalidades Multimedia (Mobile/PWA)

| Funcionalidad | Implementación | Requiere backend |
|---------------|---------------|-----------------|
| 🎙️ **Reconocimiento de voz** | `hooks/useSpeechRecognition.ts` + Web Speech API | No (navegador) |
| 🖼️ **Adjuntar imágenes** | Pendiente (requiere Gemini multimodal) | Sí |

### Cómo funciona el audio
1. Usuario toca 🎤 micrófono → navegador pide permiso
2. Web Speech API transcribe en tiempo real al input
3. Al detener, el texto queda en el input para que el usuario revise
4. El usuario presiona Enviar (touch o Enter) para procesar

### Optimizaciones Móviles
- **Safe area**: `env(safe-area-inset-bottom)` para notch y home indicator en iOS
- **Footer responsivo**: padding reducido en móvil, botones `flex-shrink-0`, input `min-w-0`
- **Botón enviar**: ícono sólido blanco (fill) para máximo contraste sobre fondo verde
- **PWA install**: banner "📱 Instalar SmartSheets" vía `beforeinstallprompt`
- **Viewport**: `initial-scale=1` para inputs de iOS (zoom manual preservado para accesibilidad)

---

## Enlaces de Referencia

- FastAPI: https://fastapi.tiangolo.com
- Next.js App Router: https://nextjs.org/docs
- Google Sheets API v4: https://developers.google.com/sheets/api
- Gemini API: https://ai.google.dev/gemini-api/docs
- OpenAI API: https://platform.openai.com/docs
- DeepSeek API: https://platform.deepseek.com/api_keys
- Web Speech API: https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API
