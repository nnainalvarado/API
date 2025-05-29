from django.shortcuts import render, redirect, get_object_or_404
from app.models import usuarios, detalleInsumos, insumos, equipos, codigoBarras, prestamos, rol, soporte
from datetime import date

def inicio(request):
   
    return render(request, "inicio.html")

def administrarRol(request):
    mensaje = ""
    if request.method == "POST":
        if "crear" in request.POST:
            nombre = request.POST.get("nombre")
            permisos = request.POST.get("permisos")
            rol.objects.create(
                nombre=nombre,
                permisos=permisos
            )
            mensaje = "Rol creado exitosamente."

        elif "buscar" in request.POST:
            nombre = request.POST.get("buscarNombre")
            resultado = rol.objects.filter(nombre__icontains=nombre)
            return render(request, "roles.html", {"rol": resultado, "mensaje": f"Resultados para '{nombre}'"})


        elif "actualizar" in request.POST:
            id_rol = request.POST.get("id_rol")
            r = get_object_or_404(rol, id=id_rol)
            r.nombre = request.POST.get("nombre")
            r.permisos = request.POST.get("permisos")
            r.save()
            mensaje = "Rol actualizado exitosamente."

    roles_lista = rol.objects.all()
    return render(request, "roles.html", {"rol": roles_lista, "mensaje": mensaje})


def administrar_usuarios(request):
    mensaje = ""
    roles=rol.objects.all()

    if request.method == "POST":
        if "crear" in request.POST:
            rut = request.POST.get("rut_usuario")
            nombre = request.POST.get("nombre")
            apellido = request.POST.get("apellido")
            correo = request.POST.get("correo")
            telefono = request.POST.get("telefono")
            rol_id = request.POST.get("rol")   
            if usuarios.objects.filter(rut_usuario=rut).exists():
                mensaje = "El usuario ya existe."
            else:
                usuarios.objects.create(
                    rut_usuario=rut,
                    nombre=nombre,  
                    apellido=apellido,
                    correo=correo,
                    telefono=telefono,
                    rol= rol.objects.get(id=rol_id),
                    estado=True
                )
                mensaje = "Usuario creado exitosamente."

        elif "buscar" in request.POST:
            rut = request.POST.get("buscar_rut")
            resultado = usuarios.objects.filter(rut_usuario__icontains=rut)
            return render(request, "usuarios.html", {"usuarios": resultado, "mensaje": f"Resultados para '{rut}'", "roles": roles})

    usuarios_lista = usuarios.objects.all()
    return render(request, "usuarios.html", {"usuarios": usuarios_lista, "mensaje": mensaje, "roles": roles})

