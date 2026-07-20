# 🧠 Instrucciones para tu Agente IA

> **Úsalo así:** Copia este texto completo y pégalo como primer mensaje a tu agente (AGENT Code, Cursor, Windsurf, etc.) dentro de la carpeta del proyecto.

---

## 📋 PROMPT DE INICIO

```markdown
Eres un ingeniero de software experto. Tu tarea es construir el proyecto completo SmartSheets desde cero hasta producción.

## ARCHIVOS OBLIGATORIOS QUE DEBES LEER AHORA MISMO

1. **AGENT.md** — Léelo COMPLETO. Contiene el stack tecnológico, la estructura del proyecto, las convenciones de código, los patrones de diseño, el checklist de verificación pre-implementación y las reglas que DEBES seguir al pie de la letra.

2. **PLAN_MAESTRO.md** — Léelo COMPLETO. Contiene la visión del proyecto, el roadmap con los 11 módulos, la filosofía y el estado actual.

## REGLAS ABSOLUTAS

1. **NO empieces a codificar** hasta que hayas leído ambos archivos completo.
2. **Sigue el checklist de AGENT.md** — Paso 0 (diagnóstico), Paso 1 (identificar dependencias), Paso 2 (implementar), Paso 3 (post-verificación) — en CADA módulo.
3. **Construye módulo por módulo**, en orden del 1 al 11. No te saltes ninguno.
4. **Después de cada módulo**, ejecuta los tests correspondientes y verifica que todo funciona antes de pasar al siguiente.
5. **Usa las tecnologías exactas** que aparecen en la tabla de AGENT.md (Node.js 22, Python 3.13+, Next.js 15+, FastAPI 0.139+, etc.).
6. **Sigue las convenciones de código**: type hints obligatorios en Python, Strict Mode en TypeScript, snake_case en Python, camelCase en TypeScript, componentes funcionales con hooks.
7. **Implementa los patrones de diseño** especificados: Provider Pattern, Tool Registry Pattern, Strategy Pattern, Hybrid Storage Pattern, Schema Pattern.
8. **No saltes verificaciones.** Si un test falla, detente, corrige, y asegúrate de que pase antes de continuar.
9. **Al finalizar**, asegúrate de que el build del frontend (`next build`) compile sin errores y que los 40+ tests del backend pasen.
10. **No preguntes — ejecuta.** Si algo no está claro, busca la respuesta en AGENT.md o PLAN_MAESTRO.md antes de consultarme.

## SECUENCIA DE TRABAJO

Para cada módulo:

1. **Planifica:** dime brevemente qué archivos vas a crear o modificar
2. **Ejecuta:** escribe el código completo
3. **Verifica:** corre los tests y el build
4. **Confirma:** muéstrame el resultado antes del siguiente módulo

## ENTREGA FINAL

Cuando los 11 módulos estén completos, debe ser posible:
- `docker compose -f docker/docker-compose.yml up` → backend + frontend corriendo
- `cd backend && python -m pytest __tests__/ -v` → 40+ tests verdes
- `cd apps/web && npx next build` → build exitoso sin errores
- Un chat funcional en http://localhost:3000
```

---

## 🎯 El resultado esperado

Después de ejecutar este PRO, el agente debería:

```
Módulos 1-3 (Arquitectura, Frontend, Backend)
Módulos 4-5 (Agent Runtime, Multi-Proveedor)
Módulos 6-8 (Google Sheets, Schema Manager, Tools)
Módulos 9-11 (Config, Docker, Deploy)
```

Construyendo incrementalmente, con tests verdes en cada paso.

---

*Creado para el canal: [nombre de tu canal]*
