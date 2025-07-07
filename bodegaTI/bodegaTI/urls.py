from django.contrib import admin
from django.urls import path
from app import views as v
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [
    path('admin/', admin.site.urls),
    path('inicio/', v.inicio, name='inicio'),
    path('rol/', v.administrarRol, name='rol'),
    path('usuarios/', v.administrar_usuarios, name='usuarios'),
    path('', v.login, name="login"),
    path("registrarse/", v.registrarse , name="registrarse"),
    path("recuperar_contraseña/", v.recuperar_contraseña, name="recuperar_contraseña"),
    path('recuperar/', v.recuperar_contraseña, name='recuperar'),
    path('equipos/', v.administrar_equipos, name='equipo'),
    path('insumos/', v.administrar_insumos, name='insumo'),
    path('reporte/', v.reporteStock, name='stock'),
    path('reporte/exportar/', v.exportarStock, name='exportar'),
    path('prestamos/', v.administrar_prestamos, name='prestamo'),
    path('cerrar_sesion/', v.cerrar_sesion, name='cerrar_sesion'),
    path('perfil/', v.perfil, name='perfil'),
    path('soporte/', v.administrar_soporte, name='soporte'),
] 
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

