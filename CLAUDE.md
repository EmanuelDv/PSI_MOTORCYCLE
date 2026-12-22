# Calculadora de PSI para motos

Aplicación web en español para motociclistas en Colombia: el usuario elige moto, llantas, uso y peso, y recibe la presión (PSI) delantera y trasera. React + Django + PostgreSQL (Supabase).

**Antes de tocar el modelo de datos, la regla del PSI, la API o las pantallas, lee la sección correspondiente de `docs/CONTEXTO.md`.** Es la referencia completa: regla del PSI (sección 4), base de datos (5), API (8), pantallas y textos (9), arquitectura (10) y plan por fases (11).

## Estados de los datos (CONTEXTO.md, sección 0)

- **Decidido:** cumplirlo. Si choca con otra cosa, preguntar a Emanuel.
- **Propuesta:** construirlo así y avisar antes de cambiarlo.
- **Suposición (S1 a S10):** implementarla tal cual; nunca presentarla como dato del fabricante.
- **Pendiente:** dejarlo vacío. Nunca inventarlo.

## Comandos

Desde `backend/`:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # primera vez
cp .env.example .env                                                  # llenar claves y DATABASE_URL
docker compose up -d --wait                                           # PostgreSQL 16 local
.venv/bin/python manage.py migrate && .venv/bin/python manage.py asegurar_rls   # en cada despliegue
.venv/bin/python manage.py cargar_ejemplo_ns400z                      # datos de ejemplo, se puede repetir
.venv/bin/python manage.py importar_catalogo motos archivo.csv        # revisa; --guardar guarda si no hay errores
.venv/bin/python manage.py test                                       # todas las pruebas (necesita la base)
.venv/bin/python manage.py test calculadora -v 2                      # solo la regla del PSI
```

Desde `frontend/` (con Django en el puerto 8000; Vite reenvía `/api`):

```bash
npm install && npx playwright install chromium   # primera vez
npm run dev                                      # http://localhost:5173
npm run build && npm run lint                    # tipos, compilación y linter
npm run e2e                                      # recorrido a 375, 800 y 1280 px, con ratón y teclado
```

Las pruebas del navegador necesitan el ejemplo cargado y `CALCULO_PSI_LIMITE=600/minute` en `backend/.env` (con 30/minute responden 429).

Importar CSV: plantillas en `docs/plantillas/`; también en el administrador (`/admin/catalogo/importar/`). Si una fila falla, no se guarda nada.

Base de datos: PostgreSQL local en Docker durante el desarrollo; se migra a Supabase en la fase 6. Una migración nueva de `catalogo` que use restricciones de exclusión necesita `BtreeGistExtension()` (ya está en `0001_initial`).

## Decisiones de Emanuel

1. El PSI y los pesos no se guardan en la base de datos.
2. Los PSI de los tres ejemplos originales son una estimación, no una meta que la fórmula deba reproducir.
3. Con sobrecarga se muestra un PSI propuesto, siempre con la advertencia.
4. La llanta delantera y la trasera se eligen por separado y pueden ser de marcas distintas.
5. «Mixto» significa urbano y deportivo. No incluye caminos de tierra.
6. No hay formulario para pedir una moto o llanta que falte.
7. El precio queda fuera por ahora.
8. La aplicación debe verse bien en computador y celular.
9. No hay tabla de fuentes en la base de datos.

## Reglas de seguridad para el código

1. Sin presión de fábrica no hay cálculo. Nunca se inventa una base.
2. El texto «PSI ideal» no aparece nunca con sobrecarga: ahí dice «PSI propuesto».
3. La advertencia de sobrecarga va antes de los números y no se puede cerrar.
4. No se muestra un PSI mayor que el máximo grabado en la llanta, cuando se conoce.
5. Las constantes y los ajustes de la sección 4 no se cambian sin que Emanuel lo pida.
6. No escribir los pesos en registros (logs), analítica ni URL.
7. No cargar datos del catálogo sin saber de dónde salen. En las motos, el origen va en `notas`.

## Convenciones

- `backend/calculadora/reglas.py` es Python puro: no importa Django ni consulta la base. `servicio.py` (fase 3) lee la base y arma `Moto`, `Llanta` y `Uso`.
- Django es el único dueño de las tablas. No crear ni alterar tablas desde el panel de Supabase.
- React nunca consulta Supabase: solo habla con Django. React no repite la fórmula.
- El estado del recorrido vive en memoria, no en `localStorage`. La URL solo lleva el paso (`#/peso`), nunca datos.
- Textos de la interfaz: `frontend/src/textos.ts` (sección 9.3).
- Índices de velocidad: nunca compararlos como texto (H > U). Usar `VELOCIDAD_KMH`.
- Un registro en uso no se borra: se desactiva (`is_active`).
- Variables de entorno (`DATABASE_URL`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_DEBUG`, `CORS_ALLOWED_ORIGINS`, `VITE_API_URL`) nunca van en el repositorio.
- Crear tablas o cargar datos en Supabase requiere el visto bueno de Emanuel.

## Forma de trabajo

- Una fase a la vez (CONTEXTO.md, sección 11). Cada fase termina con sus pruebas en verde y un resumen para Emanuel.
- Código, nombres y textos de la interfaz en español.
- Fases 1 a 5 terminadas; fase 6 preparada (`render.yaml`, `frontend/vercel.json`, `docs/DESPLIEGUE.md`). Falta que Emanuel cree Supabase, Render y Vercel.
- Despliegue: Supabase + Render (Django) + Vercel (React), aprobado por Emanuel. Offroad y circuito inactivos hasta que un técnico valide (regla `usos_llantas_validado_ck`).
