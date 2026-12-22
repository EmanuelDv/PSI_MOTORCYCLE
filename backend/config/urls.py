from django.contrib import admin
from django.urls import include, path

from calculadora.views import CalculoPsi
from catalogo import views as catalogo
from catalogo.admin_importar import importar_catalogo

api = [
    path("motos/marcas/", catalogo.motos_marcas),
    path("motos/lineas/", catalogo.motos_lineas),
    path("motos/versiones/", catalogo.motos_versiones),
    path("llantas/marcas/", catalogo.llantas_marcas),
    path("llantas/lineas/", catalogo.llantas_lineas),
    path("llantas/referencias/", catalogo.llantas_referencias),
    path("usos/", catalogo.usos),
    path("calculo-psi/", CalculoPsi.as_view()),
]

urlpatterns = [
    path("admin/catalogo/importar/", importar_catalogo, name="catalogo_importar"),
    path("admin/", admin.site.urls),
    path("api/", include(api)),
]
