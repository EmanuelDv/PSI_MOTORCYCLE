# PSI_MOTORCYCLE

Calculadora de presión (PSI) para llantas de moto en Colombia. El usuario elige su moto, sus llantas, el uso y el peso que lleva, y la aplicación le muestra la presión delantera y trasera.

- Backend: Django 6.1 + Django REST Framework, PostgreSQL (local en Docker; Supabase en producción).
- Frontend: React + Vite + TypeScript.
- Referencia completa del proyecto: [docs/CONTEXTO.md](docs/CONTEXTO.md).

## Arrancar el backend

```bash
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env          # llenar DJANGO_SECRET_KEY, POSTGRES_PASSWORD y DATABASE_URL
docker compose up -d --wait   # PostgreSQL 16 local
.venv/bin/python manage.py migrate && .venv/bin/python manage.py asegurar_rls
.venv/bin/python manage.py cargar_ejemplo_ns400z
.venv/bin/python manage.py test
.venv/bin/python manage.py runserver
```

## Arrancar el frontend

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173 (con Django en el puerto 8000)
npm run e2e        # pruebas del recorrido en el navegador
```

## Despliegue

Supabase (base de datos), Render (API) y Vercel (pantallas): ver [docs/DESPLIEGUE.md](docs/DESPLIEGUE.md).
