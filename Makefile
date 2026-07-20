.PHONY: install-backend install-frontend dev-backend dev-frontend dev clean

# ─── Instalación ───────────────────────────────────────────

install-backend:
	cd backend && pip install -r requirements.txt

install-frontend:
	cd apps/web && npm install

install: install-backend install-frontend

# ─── Desarrollo (sin Docker) ──────────────────────────────

dev-backend:
	cd backend && uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

dev-frontend:
	cd apps/web && npm run dev

dev:
	@echo "Abre dos terminales y ejecuta:"
	@echo "  make dev-backend"
	@echo "  make dev-frontend"

# ─── Limpieza ──────────────────────────────────────────────

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".next" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "node_modules" -exec rm -rf {} + 2>/dev/null || true

# ─── Utilidades ─────────────────────────────────────────────

git-init:
	git init
	git add .
	git commit -m "🎉 Initial commit: AI Sheet Platform"
