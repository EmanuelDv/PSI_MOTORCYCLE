# Despliegue: Supabase, Render y Vercel

Fase 6 del plan (CONTEXTO.md, sección 11). La base va en Supabase, la API de Django en Render y las pantallas de React en Vercel. React solo habla con Django; nadie consulta Supabase directamente.

```text
Navegador ──► Vercel (React) ──► Render (Django /api) ──► Supabase (PostgreSQL)
```

Los secretos van solo en los paneles de cada servicio, o en `backend/.env` en tu equipo. Nunca en el repositorio ni en un chat.

## 1. Supabase: la base de datos

1. Crea un proyecto en [supabase.com](https://supabase.com). Elige la región **East US (North Virginia)**, que es la más cercana a Colombia y a Render. Guarda la contraseña de la base en tu gestor de contraseñas.
2. **Apaga la Data API**: *Project Settings → Data API*, desactívala. React no la usa, y así nadie puede leer las tablas desde internet ([guía](https://supabase.com/docs/guides/api/hardening-data-api)).
3. Copia la cadena de conexión: botón *Connect → Session pooler* (puerto 5432; el *transaction pooler* no sirve con Django). Agrega `?sslmode=require` al final. Queda así:

   ```text
   postgresql://postgres.XXXX:CONTRASEÑA@aws-0-us-east-1.pooler.supabase.com:5432/postgres?sslmode=require
   ```

4. Desde tu equipo, en `backend/`, crea las tablas, activa la seguridad por filas, carga el catálogo y crea tu usuario del administrador. El plan gratuito de Render no tiene consola, así que esto se hace desde aquí:

   ```bash
   export DATABASE_URL='la-cadena-del-paso-3'   # solo en esta terminal; no la guardes en .env
   .venv/bin/python manage.py migrate
   .venv/bin/python manage.py asegurar_rls
   .venv/bin/python manage.py cargar_ejemplo_ns400z   # NS400Z, sus 8 llantas y los 5 usos
   .venv/bin/python manage.py createsuperuser
   unset DATABASE_URL
   ```

   Las demás motos y llantas se cargan después con el administrador o con «Importar CSV» (plantillas en `docs/plantillas/`).

   Offroad y circuito quedan **inactivos**. La base no deja activarlos hasta que `validado_por` tenga el nombre del técnico de llantas (sección 4.3: S2, S3, S6 y S7).

## 2. Render: la API de Django

1. En [render.com](https://render.com): *New → Blueprint*, conecta el repositorio `PSI_MOTORCYCLE` y acepta `render.yaml`.
2. Render pide dos valores:
   - `DATABASE_URL`: la cadena del paso 1.3.
   - `CORS_ALLOWED_ORIGINS`: por ahora `https://localhost`. Se corrige en el paso 3.4.
3. Cuando termine, copia el dominio del servicio, por ejemplo `https://psi-motos-api.onrender.com`. Comprueba que `https://…onrender.com/api/usos/` muestre los tres usos.

Cada despliegue ejecuta `migrate` y `asegurar_rls` antes de arrancar. El administrador queda en `https://…onrender.com/admin/`.

El plan gratuito se duerme tras 15 minutos sin uso: la primera visita tarda cerca de un minuto. Si llega a fallar, la app muestra «Reintentar».

## 3. Vercel: las pantallas

1. En [vercel.com](https://vercel.com): *Add New → Project*, importa el repositorio.
2. **Root Directory**: `frontend`. Vercel reconoce Vite con `vercel.json`.
3. Variable de entorno `VITE_API_URL` = `https://…onrender.com/api` (el dominio del paso 2.3, con `/api`). Despliega.
4. Copia el dominio de Vercel, por ejemplo `https://psi-motos.vercel.app`. En Render, cambia `CORS_ALLOWED_ORIGINS` a ese valor exacto (con `https://`, sin `/` final) y guarda: Render vuelve a desplegar.
5. Abre la página de Vercel y haz los tres ejemplos de la sección 3.3.

## 4. Antes de publicar (sección 11)

- [ ] Un técnico de llantas validó S2, S3, S6 y S7, y su nombre está en `usos_llantas.validado_por`. Mientras tanto, offroad y circuito quedan inactivos. **La base lo exige.**
- [x] Emanuel aprobó las pantallas y los textos (22 de diciembre de 2026).
- [ ] Los datos de todas las versiones activas salen de un manual o una etiqueta, y `notas` lo dice. El importador exige `notas`.
- [ ] `DEBUG` está apagado (`render.yaml`), `asegurar_rls` se ejecutó (en cada arranque) y la **Data API está apagada** (paso 1.2, manual).
- [x] Los registros del servidor no contienen pesos: Django registra solo avisos y errores, y los pesos viajan en el cuerpo del POST, nunca en la URL.

## Después de publicar

- Cuando todo esté estable, sube `SECURE_HSTS_SECONDS` en Render a `31536000` (un año).
- Para cambiar el límite de cálculos por IP, usa `CALCULO_PSI_LIMITE` en Render (hoy `30/minute`).
- Si pones un dominio propio, agrégalo a `DJANGO_ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS` en Render y a `CORS_ALLOWED_ORIGINS`.
