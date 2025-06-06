from django.shortcuts import render, redirect, get_object_or_404
from app.models import usuarios, detalleInsumos, insumos, equipos, codigoBarras, prestamos, rol, soporte
from datetime import date
import re
from django.core.mail import send_mail
from django.conf import settings
from django.http import JsonResponse
import json
import random
import string
from django.core.mail import send_mail
from django.shortcuts import render
from django.contrib.auth.models import User, Group
from django.shortcuts import get_object_or_404

def inicio(request):
   
    return render(request, "inicio.html")

def administrarRol(request):
    mensaje = ""

    usuario_id = request.session.get('usuario_id')
    if not usuario_id:
        return redirect('login')

    usuario_actual = get_object_or_404(usuarios, id=usuario_id)
    if usuario_actual.rol is None or usuario_actual.rol.nombre != 'Administrador':
        return redirect('inicio')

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
            usuarios_lista = usuarios.objects.all()
            return render(request, "roles.html", {
                "roles": resultado,  # antes decía "rol": resultado
                "usuarios": usuarios_lista,
                "mensaje": f"Resultados para '{nombre}'"
            })


        elif "actualizar" in request.POST:
            id_rol = request.POST.get("id_rol")
            r = get_object_or_404(rol, id=id_rol)
            r.nombre = request.POST.get("nombre")
            r.permisos = request.POST.get("permisos")
            r.save()
            mensaje = "Rol actualizado exitosamente."

        elif "asignar" in request.POST:
            id_usuario = request.POST.get("id_usuario")
            id_rol = request.POST.get("id_rol")
            usuario = get_object_or_404(usuarios, id=id_usuario)
            r = get_object_or_404(rol, id=id_rol)
            usuario.rol = r
            usuario.save()
            mensaje = f"Rol '{r.nombre}' asignado a {usuario.nombre} correctamente."

        elif "desasignar" in request.POST:
            id_usuario = request.POST.get("desasignar")
            usuario = get_object_or_404(usuarios, id=id_usuario)
            usuario.rol = None
            usuario.save()
            mensaje = f"Rol desasignado de {usuario.nombre} correctamente."

    roles_lista = rol.objects.all()
    usuarios_lista = usuarios.objects.all()

    return render(request, "roles.html", {
        "roles": roles_lista,
        "usuarios": usuarios_lista,
        "mensaje": mensaje
    })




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
        
        elif "actualizar" in request.POST:
            rut = request.POST.get("actualizar")
            try:
                usuario = usuarios.objects.get(rut_usuario=rut)
                usuario.nombre = request.POST.get("nombre")
                usuario.apellido = request.POST.get("apellido")
                usuario.correo = request.POST.get("correo")
                usuario.telefono = request.POST.get("telefono")
                usuario.save()
                mensaje = "Usuario actualizado exitosamente."
            except usuarios.DoesNotExist:
                mensaje = "El usuario no existe."

        elif "cambiar_estado" in request.POST:
            id_usuario = request.POST.get("id_usuario")
            usuario = get_object_or_404(usuarios, id=id_usuario)
            usuario.estado = not usuario.estado
            usuario.save()
            mensaje = f"Usuario {'habilitado' if usuario.estado else 'deshabilitado'}."


    usuarios_lista = usuarios.objects.all()
    return render(request, "usuarios.html", {"usuarios": usuarios_lista, "mensaje": mensaje, "roles": roles})

def login(request):
    if request.method == 'POST':
        rut = request.POST.get('rut_usuario')
        password = request.POST.get('password')

        try:
            user = usuarios.objects.get(rut_usuario=rut)

            if user.check_password(password):
                request.session['usuario_id'] = user.id
                request.session['usuario_nombre'] = user.nombre
                return redirect('inicio')
            else:
                raise ValueError("Contraseña inválida")

        except usuarios.DoesNotExist:
            return render(request, 'login.html', {'error': 'Usuario no encontrado'})

        except Exception as e:
            return render(request, 'login.html', {'error': str(e)})

    return render(request, 'login.html')


def registrarse(request):
    roles = rol.objects.all()

    if request.method == "POST":
        rut = request.POST.get('rut_usuario')
        password = request.POST.get("contraseña")
        nombre = request.POST.get('nombre')
        apellido = request.POST.get('apellido')
        correo = request.POST.get('correo')
        numero = request.POST.get('numero')
        rol_id = request.POST.get('rol')

        if not password:
            return render(request, "registrar.html", {'error': 'Debe ingresar una contraseña', 'roles': roles})
        if usuarios.objects.filter(rut_usuario=rut).exists():
            return render(request, "registrar.html", {'error': 'El RUT ya está registrado', 'roles': roles})
        if usuarios.objects.filter(correo=correo).exists():
            return render(request, "registrar.html", {'error': 'El correo ya está registrado', 'roles': roles})

        nuevo_usuario = usuarios(
            rut_usuario=rut,
            nombre=nombre,
            apellido=apellido,
            correo=correo,
            telefono=numero,
            rol_id=rol_id,
        )
        nuevo_usuario.set_password(password)
        nuevo_usuario.save()

        return render(request, 'registrar.html', {'success': True, 'roles': roles})

    return render(request, 'registrar.html', {'is_register': True, 'roles': roles})



def generar_contraseña_aleatoria(longitud=8):
    caracteres = string.ascii_letters + string.digits
    return ''.join(random.choice(caracteres) for _ in range(longitud))

def recuperar_contraseña(request):
    if request.method == 'POST':
        rut = request.POST.get('rut_usuario')
        try:
            user = usuarios.objects.get(rut_usuario=rut)
            nueva_password = generar_contraseña_aleatoria()
            user.set_password(nueva_password)
            user.save()

            send_mail(
                subject='Recuperación de Contraseña - Sistema BodegaTI',
                message=f'Tu nueva contraseña es: {nueva_password}\nTe recomendamos cambiarla después de iniciar sesión.',
                from_email='tucorreo@gmail.com',
                recipient_list=[user.correo],
                fail_silently=False,
            )

            return render(request, 'recuperar.html', {'exito': 'Se ha enviado una nueva contraseña a tu correo.'})

        except usuarios.DoesNotExist:
            return render(request, 'recuperar.html', {'error': 'El RUT no está registrado.'})

    return render(request, 'recuperar.html')