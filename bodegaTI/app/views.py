from django.shortcuts import render, redirect, get_object_or_404
from app.models import usuarios, insumos, equipos, codigoBarras, prestamos, rol, soporte, detallePrestamo
from datetime import date
import re
from django.core.mail import send_mail
from django.conf import settings
from django.http import JsonResponse, HttpResponse
import json
import random
import string
from django.core.mail import send_mail
from django.shortcuts import render
from django.contrib.auth.models import User, Group
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db import transaction
from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from openpyxl.styles import Border, Side, Font, Alignment, PatternFill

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

def administrar_equipos(request):
    mensaje = ""
    listarE=equipos.objects.all()

    if request.method == "POST":
        if "crear" in request.POST:
            categoria = request.POST.get("categoria")
            modelo = request.POST.get("modelo")
            numeroSerie = request.POST.get("numero_serie")
            caracteristicas = request.POST.get("caracteristicas")
            estado = request.POST.get("estado")
            cantidad = request.POST.get("cantidad")

            nuevoE= equipos(
                categoria=categoria,
                modelo=modelo,
                numeroSerie=numeroSerie,
                caracteristicas=caracteristicas,
                estado=estado,
                cantidad=cantidad
            )
            nuevoE.save()
            mensaje = "Equipo creado exitosamente."

        elif "buscar" in request.POST:
            codigo = request.POST.get("buscar_codigo")
            try:
                codigo_barras = codigoBarras.objects.get(codigo_barras_id=int(codigo))
                eq = equipos.objects.filter(codigo=codigo_barras)
                mensaje = f"Resultados para el código de barras '{codigo}':"
                listarE = eq
            except codigoBarras.DoesNotExist:
                listarE = []
                mensaje = "Equipo no encontrado."

        elif "actualizar" in request.POST:
            id_equipo = request.POST.get("id_equipo")
            equipo = get_object_or_404(equipos, id=id_equipo)
            equipo.categoria = request.POST.get("categoria")
            equipo.modelo = request.POST.get("modelo")
            equipo.caracteristicas = request.POST.get("caracteristicas")
            equipo.save()
            mensaje = "Equipo actualizado exitosamente."

        elif "actualizarStock" in request.POST:
            id_equipo = request.POST.get("id_equipo")
            nCantidad = request.POST.get("nueva_cantidad")
            try:
                equipo = equipos.objects.get(id=id_equipo)
                equipo.cantidad = nCantidad
                equipo.save()
                mensaje = "Cantidad de equipo actualizada exitosamente."
            except equipos.DoesNotExist:
                mensaje = "Equipo no encontrado."

        elif "cambiarEstado" in request.POST:
            id_equipo = request.POST.get("id_equipo")
            equipo = get_object_or_404(equipos, id=id_equipo)
            equipo.estado = "noDisponible" if equipo.estado == "disponible" else "disponible"
            equipo.save()
            mensaje = f"Equipo {'Disponible' if equipo.estado == 'disponible' else 'No disponible'}."

        elif "mantencion" in request.POST:
            id_equipo = request.POST.get("id_equipo")
            equipo = get_object_or_404(equipos, id=id_equipo)
            equipo.estado = "mantencion"
            equipo.save()
            mensaje = f"Equipo en Mantencion."

    return render(request, "equipos.html", {"equipos": listarE, "mensaje": mensaje})

def administrar_insumos(request):
    mensaje = ""
    listarI=insumos.objects.all()

    if request.method == "POST":
        if "crear" in request.POST:
            nombre = request.POST.get("nombre")
            categoria = request.POST.get("categoria")
            cantidad = request.POST.get("cantidad")
            estado = request.POST.get("estado")

            nuevoI= insumos(
                nombre=nombre,
                categoria=categoria,
                cantidad=cantidad,
                estado=estado
            )
            nuevoI.save()
            mensaje = "Insumo creado exitosamente."

        elif "buscar" in request.POST:
            codigo = request.POST.get("buscar_codigo")
            try:
                codigo_barras = codigoBarras.objects.get(codigo_barras_id=int(codigo))
                ins = insumos.objects.filter(codigo=codigo_barras)
                mensaje = f"Resultados para el código de barras '{codigo}':"
            except codigoBarras.DoesNotExist:
                listarI = []
                mensaje = "Insumo no encontrado."

        elif "actualizar" in request.POST:
            id_insumo = request.POST.get("id_insumo")
            insumo = get_object_or_404(insumos, id=id_insumo)
            insumo.nombre = request.POST.get("nombre")
            insumo.categoria = request.POST.get("categoria")
            insumo.save()
            mensaje = "Insumo actualizado exitosamente."

        elif "actualizarStock" in request.POST:
            id_insumo = request.POST.get("id_insumo")
            nInsumo = request.POST.get("nuevo_insumo")
            try:
                insumo = insumos.objects.get(id=id_insumo)
                insumo.cantidad = nInsumo
                insumo.save()
                mensaje = "Cantidad de insumos actualizada exitosamente."
            except insumos.DoesNotExist:
                mensaje = "Insumo no encontrado."

        elif "cambiarEstado" in request.POST:
            id_insumo = request.POST.get("id_insumo")
            insumo = get_object_or_404(insumos, id=id_insumo)
            insumo.estado = "noDisponible" if insumo.estado == "disponible" else "disponible"
            insumo.save()
            mensaje = f"Insumo {'Disponible' if insumo.estado == 'disponible' else 'No disponible'}."

    return render(request, "insumo.html", {"insumos": listarI, "mensaje": mensaje})

def buscar_codigo_barras(request):
    res=None
    mensaje = ""

    if request.method == "POST":
        codigo = request.POST.get("codigo_barras", "").strip()
        try:
            codigo_barras = codigoBarras.objects.get(codigo_barras_id=int(codigo))
            res = equipos.objects.filter(codigoB=codigo_barras).first()
            tipo= "Equipo"
            if not res:
                res = insumos.objects.filter(codigoB=codigo_barras).first()
                tipo = "Insumo"
            if res:
                mensaje = f"{tipo} Encontrado"
            else:
                mensaje = "No se encontró ningún equipo o insumo con ese código de barras."
        except codigoBarras.DoesNotExist:
            mensaje = "Código de barras no encontrado."
    return render(request, 'buscar_codigo.html', {"resultado": res, "mensaje": mensaje})

def color_fila(fila, cantidad, borde):
    for celda in fila:
        celda.border = borde
        celda.alignment = Alignment(horizontal="center")

    if cantidad == 0:
        color = "FFC7CE"
    elif cantidad < 5:
        color = "FFEB9C"
    else:
        color = "C6EFCE"

    for celda in fila:
        celda.fill = PatternFill(start_color=color, end_color=color, fill_type="solid")

def reporteStock(request):
    listarE = equipos.objects.all()
    listarI = insumos.objects.all()
    return render(request, "reporte.html", {"equipos": listarE, "insumos": listarI})

def exportarStock(request):
    listarE = equipos.objects.select_related('codigo').all()
    listarI = insumos.objects.select_related('codigo').all()

    wb = Workbook()
    ws = wb.active
    ws.title = "Reporte de Stock"

    borde= Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    ws.merge_cells('A1:E1')
    celda_titulo = ws['A1']
    celda_titulo.value = "Reporte General de Stock"
    celda_titulo.font = Font(size=14, bold=True)
    celda_titulo.alignment = Alignment(horizontal="center")
    celda_titulo.fill = PatternFill(start_color="A9D08E", end_color="A9D08E", fill_type="solid")

    encabezado= ["Tipo", "Codigo", "Nombre/Modelo", "Categoria","Cantidad", "Estado"]
    ws.append(encabezado)

    for col_num, encabezado in enumerate (encabezado, 1):
        celda = ws.cell(row=2, column=col_num)
        celda.value = encabezado
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = PatternFill(start_color="4F81BD", end_color="4F81BD", fill_type="solid")
        celda.alignment = Alignment(horizontal="center")
        celda.border = borde

    filaActual = 3

    for insu in listarI:
        ws.append([
            "Insumo",
            insu.codigo.codigo_barras_id if insu.codigo else "Sin código",
            insu.nombre,
            insu.categoria,
            insu.cantidad,
            insu.estado
        ])
        fila= ws[filaActual]
        color_fila(fila, insu.cantidad, borde)
        filaActual += 1

    for eq in listarE:
        ws.append([
            "Equipo",
            eq.codigo.codigo_barras_id if eq.codigo else "Sin código",
            eq.modelo,
            eq.categoria,
            eq.cantidad,
            eq.estado
        ])
        fila = ws[filaActual]
        color_fila(fila, eq.cantidad, borde)
        filaActual += 1

    for row in ws.iter_rows(min_row=2, min_col=1, max_col=5, max_row=ws.max_row):
        for cell in row:
            cell.border = borde

    for col in ws.columns:
        max_length = 0
        columna = get_column_letter(col[0].column)
        for cell in col:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        ws.column_dimensions[columna].width = max_length + 2


    fecha_actual = timezone.localtime().date().isoformat()
    nombre_archivo = f"reporte_stock_{fecha_actual}.xlsx"

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="{nombre_archivo}"'
    wb.save(response)
    return response

def administrar_prestamos(request):
    mensaje = ""
    prestamos_lista = prestamos.objects.select_related("usuario").all()
    usuarios_lista = usuarios.objects.filter(estado=True)
    codigos_lista = codigoBarras.objects.all()
    equipos_lista = equipos.objects.select_related('codigo').all()
    insumos_lista = insumos.objects.select_related('codigo').all()

    if request.method == "POST":
        if "crear" in request.POST:
            usuario_id = request.POST.get("id_usuario")
            areaDestino = request.POST.get("areaDestino")
            motivo = request.POST.get("motivo")
            fechaEntrega = request.POST.get("fechaEntrega")
            fechaDevolucion = request.POST.get("fechaDevolucion")
            estado = request.POST.get("estado")

            tipos = request.POST.getlist("tipo")
            codigos = request.POST.getlist("codigo_barras")
            cantidades = request.POST.getlist("cantidad")

            if not tipos or not codigos or not cantidades or len(tipos) != len(codigos) or len(tipos) != len(cantidades):
                mensaje = "❌ Debe agregar al menos un equipo o insumo y especificar la cantidad."
            else:
                try:
                    with transaction.atomic():
                        nPrestamo = prestamos.objects.create(
                            usuario_id=usuario_id,
                            areaDestino=areaDestino,
                            motivo=motivo,
                            fechaEntrega=fechaEntrega,
                            fechaDevolucion=fechaDevolucion,
                            estado=estado
                        )
                        for tipo, codigo_id, cantidad_str in zip(tipos, codigos, cantidades):
                            cantidad = int(cantidad_str)
                            detallePrestamo.objects.create(
                                prestamo=nPrestamo,
                                tipo=tipo,
                                codigo_id=codigo_id,
                                cantidad=cantidad
                            )
                            if tipo == "equipo":
                                equipo = get_object_or_404(equipos, codigo_id=codigo_id)
                                if equipo.cantidad < cantidad:
                                    raise ValueError(f"No hay suficiente stock de '{equipo.modelo}'. Disponible: {equipo.cantidad}")
                                equipo.cantidad -= cantidad
                                equipo.estado = "noDisponible"
                                equipo.save()
                            elif tipo == "insumo":
                                insumo = get_object_or_404(insumos, codigo_id=codigo_id)
                                if insumo.cantidad < cantidad:
                                    raise ValueError(f"No hay suficiente stock de '{insumo.nombre}'. Disponible: {insumo.cantidad}")
                                insumo.cantidad -= cantidad
                                insumo.save()
                        mensaje = "✅ Préstamo registrado exitosamente."
                except Exception as e:
                    mensaje = f"❌ Error: {str(e)}"

        elif "actualizar" in request.POST:
            id_prestamo = request.POST.get("id_prestamo")
            fecha_devolucion = request.POST.get("fecha_devolucion")
            try:
                prestamo = get_object_or_404(prestamos, id=id_prestamo)
                prestamo.fechaDevolucion = fecha_devolucion
                prestamo.save()
                mensaje = "Fecha de devolución actualizada."
            except Exception as e:
                mensaje = f"Error al actualizar: {str(e)}"

        elif "finalizar" in request.POST:
            id_prestamo = request.POST.get("id_prestamo")
            try:
                with transaction.atomic():
                    prestamo = get_object_or_404(prestamos, id=id_prestamo)
                    detalles = detallePrestamo.objects.filter(prestamo=prestamo)
                    for detalle in detalles:
                        if detalle.tipo == "equipo":
                            equipo = get_object_or_404(equipos, codigo_id=detalle.codigo_id)
                            equipo.cantidad += detalle.cantidad
                            equipo.estado = "disponible"
                            equipo.save()
                        elif detalle.tipo == "insumo":
                            insumo = get_object_or_404(insumos, codigo_id=detalle.codigo_id)
                            insumo.cantidad += detalle.cantidad
                            insumo.save()
                    prestamo.estado = "devuelto"
                    prestamo.save()
                    mensaje = "Préstamo finalizado y stock actualizado."
            except Exception as e:
                mensaje = f"Error al finalizar: {str(e)}"

        elif "buscar" in request.POST:
            buscar_usuario = request.POST.get("buscar_usuario")
            prestamos_lista = prestamos.objects.filter(usuario_id=buscar_usuario)
            mensaje = f"Resultados para usuario ID {buscar_usuario}"

    return render(request, "prestamos.html", {
        "prestamos": prestamos_lista,
        "usuarios": usuarios_lista,
        "codigos": codigos_lista,
        "equipos": equipos_lista,
        "insumos": insumos_lista,
        "mensaje": mensaje
    })

def cerrar_sesion(request):
    request.session.flush()
    return redirect('login')