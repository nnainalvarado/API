from django.shortcuts import redirect
from functools import wraps
from django.conf import settings
from .models import usuarios

def permiso_requerido(permisos_permitidos, permisos_solo_lectura=None):
    if permisos_solo_lectura is None:
        permisos_solo_lectura = []

    def decorador(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            usuario_id = request.session.get("usuario_id")
            if not usuario_id:
                print("🔴 Usuario no logueado")
                return redirect("login")

            usuario = usuarios.objects.filter(id=usuario_id).first()
            if not usuario or not usuario.rol:
                print("🔴 Usuario no tiene rol")
                return redirect("inicio")

            permiso_usuario = usuario.rol.permisos.strip()
            permisos_permitidos_normalizados = [p.strip() for p in permisos_permitidos]
            permisos_solo_lectura_normalizados = [p.strip() for p in permisos_solo_lectura]

            print("✅ Permiso usuario:", permiso_usuario)
            print("✅ Permitidos:", permisos_permitidos_normalizados)
            print("✅ Solo lectura:", permisos_solo_lectura_normalizados)

            if permiso_usuario in permisos_permitidos_normalizados or permiso_usuario in permisos_solo_lectura_normalizados:
                es_solo_lectura = permiso_usuario in permisos_solo_lectura_normalizados
                return view_func(request, solo_lectura=es_solo_lectura, *args, **kwargs)

            print("🔴 Permiso no autorizado")
            return redirect("inicio")
        return _wrapped_view
    return decorador
