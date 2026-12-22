"""Ajustes de Django. Los secretos y la conexión llegan por variables de entorno (docs/CONTEXTO.md, sección 10)."""

import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")  # Solo en local. En el servidor, las variables vienen del entorno.


def _lista(nombre: str) -> list[str]:
    return [valor.strip() for valor in os.environ.get(nombre, "").split(",") if valor.strip()]


DEBUG = os.environ.get("DJANGO_DEBUG", "false").lower() in ("1", "true", "si", "sí")

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("Falta DJANGO_SECRET_KEY. Ver backend/.env.example.")
    SECRET_KEY = "solo-para-desarrollo-local-no-usar-en-produccion"

ALLOWED_HOSTS = _lista("DJANGO_ALLOWED_HOSTS")
RENDER_HOST = os.environ.get("RENDER_EXTERNAL_HOSTNAME")  # Render lo define solo, con el dominio del servicio
if RENDER_HOST:
    ALLOWED_HOSTS.append(RENDER_HOST)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",
    "corsheaders",
    "rest_framework",
    "catalogo",
    "calculadora",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

if not os.environ.get("DATABASE_URL"):
    raise ImproperlyConfigured("Falta DATABASE_URL. Ver backend/.env.example.")
# Local: PostgreSQL en Docker. Supabase: session pooler con sslmode=require.
DATABASES = {"default": dj_database_url.config(conn_max_age=60, conn_health_checks=True)}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-co"
TIME_ZONE = "America/Bogota"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"  # collectstatic; whitenoise sirve el CSS del administrador
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    # En producción, archivos comprimidos con huella (requiere collectstatic). En local y en pruebas, los de siempre.
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        if DEBUG
        else "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}

# Para el administrador detrás de HTTPS. Lista separada por comas, con https://.
CSRF_TRUSTED_ORIGINS = _lista("CSRF_TRUSTED_ORIGINS") + ([f"https://{RENDER_HOST}"] if RENDER_HOST else [])

if not DEBUG:
    # Render termina HTTPS en su proxy y avisa con X-Forwarded-Proto.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = int(os.environ.get("SECURE_HSTS_SECONDS", "3600"))  # subir a 31536000 cuando todo esté estable
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "same-origin"
    X_FRAME_OPTIONS = "DENY"

# Registros: solo avisos y errores en la consola. Nunca se registran cuerpos de petición (ahí van los pesos).
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"consola": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["consola"], "level": "WARNING"},
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# React (otro origen) solo habla con esta API. Lista separada por comas.
CORS_ALLOWED_ORIGINS = _lista("CORS_ALLOWED_ORIGINS")

# API pública y sin cuentas: sin autenticación ni CSRF. Nada se guarda.
# Los pesos viajan solo en el cuerpo del POST y no se escriben en registros (CLAUDE.md, regla 6).
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    "UNAUTHENTICATED_USER": None,
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"]
    + (["rest_framework.renderers.BrowsableAPIRenderer"] if DEBUG else []),
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_THROTTLE_RATES": {"calculo": os.environ.get("CALCULO_PSI_LIMITE", "30/minute")},
    # Detrás de un proxy (Render, Railway, etc.) poner cuántos hay para que el límite use la IP real.
    "NUM_PROXIES": int(os.environ["NUM_PROXIES"]) if os.environ.get("NUM_PROXIES") else None,
}
