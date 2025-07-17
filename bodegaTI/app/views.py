from django.shortcuts import render, redirect, get_object_or_404
from app.models import usuarios, insumos, equipos, codigoBarras, prestamos, rol, soporte, detallePrestamo
from datetime import date, datetime, timedelta
import re
from django.core.mail import send_mail
from django.conf import settings
from django.http import JsonResponse, HttpResponse
import json
import random
import string
from django.core.mail import send_mail
from django.shortcuts import render
from django.contrib.auth.models import User, Group, make_password
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db import transaction
from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from openpyxl.styles import Border, Side, Font, Alignment, PatternFill
from django.db.models import Q, Count, Sum
from django.core.paginator import Paginator
from app.decoradore import permiso_requerido


from django.shortcuts import redirect

def login_requerido(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.session.get('usuario_id'):
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return wrapper

@login_requerido
def inicio(request):
    return render(request, "inicio.html")

@permiso_requerido(["Todo el sistema"])
def administrarRol(request, solo_lectura=False):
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
                "roles": resultado,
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

@permiso_requerido(["Todo el sistema"])
def administrar_usuarios(request, solo_lectura=False):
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
            contraseña=request.POST.get("contraseña")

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
                    estado=True,
                    contraseña= make_password(contraseña)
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

                nueva_contraseña = request.POST.get("contraseña")
                if nueva_contraseña:
                    usuario.contraseña=make_password(nueva_contraseña)
                    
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
                request.session['usuario_permiso'] = user.rol.permisos.strip()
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
        if len(password) < 8 or not any(c.isdigit() for c in password) or not any(c.isupper() for c in password):
            return render(request, "registrar.html", {
                'error': 'La contraseña debe tener al menos 8 caracteres, incluir un número y una letra mayúscula.',
                'roles': roles
            })
        if usuarios.objects.filter(rut_usuario=rut).exists():
            return render(request, "registrar.html", {
                'error': 'El RUT ya está registrado',
                'roles': roles,
                'rut_usuario': rut,
                'nombre': nombre,
                'apellido': apellido,
                'correo': correo,
                'numero': numero,
            })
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

def usuario_actual(request):
    usuario_id = request.session.get('usuario_id')
    if not usuario_id:
        return redirect(None)
    
    return get_object_or_404(usuarios, id=usuario_id)

def perfil(request):
    usuario = usuario_actual(request)
    if not usuario:
        return redirect('login')
    
    if request.method == "POST":
        nombre = request.POST.get("nombre", '').strip()
        apellido = request.POST.get("apellido", '').strip()
        correo = request.POST.get("correo", '').strip()
        telefono = request.POST.get("telefono")

        usuario.nombre = nombre
        usuario.apellido = apellido
        usuario.correo = correo
        usuario.telefono = telefono
        usuario.save()

        return render(request, "perfil.html", {"usuario": usuario, "mensaje": "Perfil actualizado exitosamente."})

    return render(request, "perfil.html", {"usuario": usuario})

def cambiar_contraseña(request):
    usuario = usuario_actual(request)
    if not usuario:
        return redirect('login')

    if request.method == "POST":
        contraseña_actual = request.POST.get("contraseña_actual", '').strip()
        nueva_contraseña = request.POST.get("nueva_contraseña", '').strip()
        confirmar_contraseña = request.POST.get("confirmar_contraseña", '').strip()

        if not usuario.check_password(contraseña_actual):
            return render(request, "cambiar_contraseña.html", {"usuario": usuario, "error": "Contraseña actual incorrecta."})

        if nueva_contraseña != confirmar_contraseña:
            return render(request, "cambiar_contraseña.html", {"usuario": usuario, "error": "Las contraseñas no coinciden."})

        usuario.set_password(nueva_contraseña)
        usuario.save()
        return render(request, "cambiar_contraseña.html", {"usuario": usuario, "mensaje": "Contraseña cambiada exitosamente."})

    return render(request, "cambiar_contraseña.html", {"usuario": usuario})

@permiso_requerido(["Todo el sistema", "Solo equipos, insumos y stock"],permisos_solo_lectura=["Solo lectura"])

def administrar_equipos(request, solo_lectura=False):
    mensaje = ""
    listarE=equipos.objects.all()

    if request.method == "POST":
        if "buscar" in request.POST:
            codigo = request.POST.get("buscar_codigo")
            try:
                codigo_barras = codigoBarras.objects.get(codigo_barras_id=int(codigo))
                eq = equipos.objects.filter(codigo=codigo_barras)
                mensaje = f"Resultados para el código de barras '{codigo}':"
                listarE = eq
            except codigoBarras.DoesNotExist:
                listarE = []
                mensaje = "Equipo no encontrado."
        elif solo_lectura:
            mensaje = "No tienes permiso para realizar esta acción."
            return render(request, "equipos.html", {"equipos": listarE, "mensaje": mensaje, "solo_lectura": solo_lectura})
        else:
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

    return render(request, "equipos.html", {"equipos": listarE, "mensaje": mensaje, "solo_lectura": solo_lectura})

@permiso_requerido(["Todo el sistema", "Solo equipos, insumos y stock"], permisos_solo_lectura=["Solo lectura"])
def administrar_insumos(request, solo_lectura=False):
    mensaje = ""
    listarI=insumos.objects.all()
    if request.method == "POST":
        if "buscar" in request.POST:    
            codigo = request.POST.get("buscar_codigo")
            try:
                codigo_barras = codigoBarras.objects.get(codigo_barras_id=int(codigo))
                ins = insumos.objects.filter(codigo=codigo_barras)
                mensaje = f"Resultados para el código de barras '{codigo}':"
            except codigoBarras.DoesNotExist:
                listarI = []
                mensaje = "Insumo no encontrado."
        elif solo_lectura:
            mensaje = "No tienes permiso para realizar esta acción."
            return render(request, "insumo.html", {"insumos": listarI, "mensaje": mensaje, "solo_lectura": solo_lectura})
        else:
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

            elif "actualizar" in request.POST:
                id_insumo = request.POST.get("id_insumo")
                insumo = get_object_or_404(insumos, id=id_insumo)
                insumo.nombre = request.POST.get("nombre")
                insumo.categoria = request.POST.get("categoria")
                insumo.cantidad = request.POST.get("cantidad")
                insumo.estado = request.POST.get("estado")
                insumo.save()
                mensaje = "Insumo actualizado exitosamente."

            elif "actualizarStock" in request.POST:
                id_insumo = request.POST.get("id_insumo")
                nInsumo = request.POST.get("nInsumo")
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
    return render(request, "insumo.html", {"insumos": listarI, "mensaje": mensaje, "solo_lectura": solo_lectura})

@permiso_requerido(["Todo el sistema", "Solo equipos, insumos y stock"], permisos_solo_lectura=["Solo lectura"])
def buscar_codigo_barras(request, solo_lectura=False):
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


@permiso_requerido(["Todo el sistema", "Solo equipos, insumos y stock"], permisos_solo_lectura=["Solo lectura"])
def reporteStock(request, solo_lectura=False):
    listarE = equipos.objects.all()
    listarI = insumos.objects.all()
    return render(request, "reporte.html", {"equipos": listarE, "insumos": listarI})

@permiso_requerido(["Todo el sistema", "Solo equipos, insumos y stock"], permisos_solo_lectura=["Solo lectura"])
def exportarStock(request, solo_lectura=False):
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

    ws.merge_cells('A1:F1')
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


@permiso_requerido(["Todo el sistema", "Solo préstamos"],permisos_solo_lectura=["Solo lectura"])
def administrar_prestamos(request, solo_lectura=False):
    mensaje = ""
    prestamos_lista = prestamos.objects.select_related("usuario").all()
    usuarios_lista = usuarios.objects.filter(estado=True)
    codigos_lista = codigoBarras.objects.all()
    equipos_lista = equipos.objects.select_related('codigo').all()
    insumos_lista = insumos.objects.select_related('codigo').all()

    filtros_aplicados = {}
    mostrar_estadisticas = False

    hoy = timezone.now().date()

    for p in prestamos_lista:
        if p.fechaDevolucion:
            p.dias_restantes=(p.fechaDevolucion - hoy).days
        else:
            p.dias_restantes = None

    if request.method == "POST":
        if "buscar_usuario" in request.POST:
            buscar_usuario = request.POST.get("buscar_usuario")
            prestamos_lista = prestamos.objects.filter(usuario_id=buscar_usuario).select_related("usuario")
            filtros_aplicados['usuario'] = buscar_usuario
            mensaje = f"📋 Resultados para usuario ID: {buscar_usuario}"

        elif "buscar_rut" in request.POST:
            buscar_rut = request.POST.get("buscar_rut")
            prestamos_lista = prestamos.objects.filter(usuario__rut_usuario__icontains=buscar_rut).select_related("usuario")
            filtros_aplicados['rut'] = buscar_rut
            mensaje = f"📋 Resultados para RUT: {buscar_rut}"

        elif "buscar_nombre" in request.POST:
            buscar_nombre = request.POST.get("buscar_nombre")
            prestamos_lista = prestamos.objects.filter(
                Q(usuario__nombre__icontains=buscar_nombre) | 
                Q(usuario__apellido__icontains=buscar_nombre)
            ).select_related("usuario")
            filtros_aplicados['nombre'] = buscar_nombre
            mensaje = f"📋 Resultados para nombre: {buscar_nombre}"

        elif "buscar_area" in request.POST:
            buscar_area = request.POST.get("buscar_area")
            prestamos_lista = prestamos.objects.filter(areaDestino__icontains=buscar_area).select_related("usuario")
            filtros_aplicados['area'] = buscar_area
            mensaje = f"📋 Resultados para área: {buscar_area}"

        elif "filtrar_estado" in request.POST:
            estado_filtro = request.POST.get("estado_filtro")
            prestamos_lista = prestamos.objects.filter(estado=estado_filtro).select_related("usuario")
            filtros_aplicados['estado'] = estado_filtro
            mensaje = f"📋 Préstamos con estado: {estado_filtro}"

        elif "filtrar_fecha" in request.POST:
            fecha_inicio = request.POST.get("fecha_inicio")
            fecha_fin = request.POST.get("fecha_fin")
            if fecha_inicio and fecha_fin:
                prestamos_lista = prestamos.objects.filter(
                    fechaEntrega__range=[fecha_inicio, fecha_fin]
                ).select_related("usuario")
                filtros_aplicados['fecha_inicio'] = fecha_inicio
                filtros_aplicados['fecha_fin'] = fecha_fin
                mensaje = f"📋 Préstamos entre {fecha_inicio} y {fecha_fin}"
            else:
                mensaje = "❌ Debe especificar ambas fechas"

        elif "prestamos_vencidos" in request.POST:
            hoy = timezone.now().date()
            prestamos_lista = prestamos.objects.filter(
                fechaDevolucion__lt=hoy,
                estado__in=['pendiente', 'entregado']
            ).select_related("usuario")
            filtros_aplicados['vencidos'] = True
            mensaje = f"🚨 Préstamos vencidos: {prestamos_lista.count()}"

        elif "prestamos_proximos" in request.POST:
            hoy = timezone.now().date()
            proximo_vencimiento = hoy + timedelta(days=3)
            prestamos_lista = prestamos.objects.filter(
                fechaDevolucion__range=[hoy, proximo_vencimiento],
                estado__in=['pendiente', 'entregado']
            ).select_related("usuario")
            filtros_aplicados['proximos'] = True
            mensaje = f"⏰ Préstamos próximos a vencer: {prestamos_lista.count()}"

        elif "buscar_motivo" in request.POST:
            buscar_motivo = request.POST.get("buscar_motivo")
            prestamos_lista = prestamos.objects.filter(motivo__icontains=buscar_motivo).select_related("usuario")
            filtros_aplicados['motivo'] = buscar_motivo
            mensaje = f"📋 Resultados para motivo: {buscar_motivo}"

        elif "busqueda_avanzada" in request.POST:
            query = Q()
            
            usuario_av = request.POST.get("usuario_avanzado")
            if usuario_av:
                query &= Q(usuario_id=usuario_av)
                filtros_aplicados['usuario_av'] = usuario_av
            
            estado_av = request.POST.get("estado_avanzado")
            if estado_av:
                query &= Q(estado=estado_av)
                filtros_aplicados['estado_av'] = estado_av
            
            area_av = request.POST.get("area_avanzada")
            if area_av:
                query &= Q(areaDestino__icontains=area_av)
                filtros_aplicados['area_av'] = area_av
            
            fecha_inicio_av = request.POST.get("fecha_inicio_avanzada")
            fecha_fin_av = request.POST.get("fecha_fin_avanzada")
            if fecha_inicio_av and fecha_fin_av:
                query &= Q(fechaEntrega__range=[fecha_inicio_av, fecha_fin_av])
                filtros_aplicados['fecha_inicio_av'] = fecha_inicio_av
                filtros_aplicados['fecha_fin_av'] = fecha_fin_av
            
            prestamos_lista = prestamos.objects.filter(query).select_related("usuario")
            mensaje = f"🔍 Búsqueda avanzada: {prestamos_lista.count()} resultados"

        elif "mostrar_estadisticas" in request.POST:
            mostrar_estadisticas = True
            mensaje = "📊 Estadísticas generales mostradas"

        elif "exportar_filtrado" in request.POST:
            return exportar_prestamos_excel(request)

        elif "limpiar_filtros" in request.POST:
            prestamos_lista = prestamos.objects.select_related("usuario").all()
            filtros_aplicados = {}
            mensaje = "🧹 Filtros limpiados"
        elif "buscar" in request.POST:    
            codigo = request.POST.get("buscar_codigo")
            try:
                prestamo = prestamos.objects.get(id=int(codigo))
                listarI = detallePrestamo.objects.filter(prestamo=prestamo)
                mensaje = f"Resultados para el ID de préstamo '{codigo}':"
            except prestamos.DoesNotExist:
                listarI = []
                mensaje = "Préstamo no encontrado."
        elif solo_lectura:
            mensaje = "No tienes permiso para realizar esta acción."
            return render(request, "prestamos.html", {
                "prestamos": prestamos_lista,
                "usuarios": usuarios_lista,
                "codigos": codigos_lista,
                "equipos": equipos_lista,
                "insumos": insumos_lista,
                "mensaje": mensaje,
                "solo_lectura": solo_lectura,
                "filtros_aplicados": filtros_aplicados,
                "mostrar_estadisticas": mostrar_estadisticas,
                "today": hoy,
                "today_plus": hoy + timedelta(days=3)
            })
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
                                if equipo.cantidad == 0:
                                    equipo.estado = "noDisponible"
                                equipo.save()
                            elif tipo == "insumo":
                                insumo = get_object_or_404(insumos, codigo_id=codigo_id)
                                if insumo.cantidad < cantidad:
                                    raise ValueError(f"No hay suficiente stock de '{insumo.nombre}'. Disponible: {insumo.cantidad}")
                                insumo.cantidad -= cantidad
                                if insumo.cantidad == 0:
                                    insumo.estado = "noDisponible"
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
                mensaje = "✅ Fecha de devolución actualizada."
            except Exception as e:
                mensaje = f"❌ Error al actualizar: {str(e)}"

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
                            if insumo.cantidad > 0:
                                insumo.estado = "disponible"
                            insumo.save()
                    prestamo.estado = "devuelto"
                    prestamo.fechaDevolucion = timezone.now().date()
                    prestamo.save()
                    mensaje = "✅ Préstamo finalizado y stock actualizado."
            except Exception as e:
                mensaje = f"❌ Error al finalizar: {str(e)}"

        elif "marcar_urgente" in request.POST:
            id_prestamo = request.POST.get("id_prestamo")
            prestamo = get_object_or_404(prestamos, id=id_prestamo)
            prestamo.urgente = not getattr(prestamo, 'urgente', False)
            prestamo.save()
            mensaje = f"{'🚨' if prestamo.urgente else '✅'} Préstamo {'marcado como urgente' if prestamo.urgente else 'desmarcado como urgente'}"

        elif "extender_plazo" in request.POST:
            id_prestamo = request.POST.get("id_prestamo")
            dias_extension = int(request.POST.get("dias_extension", 0))
            prestamo = get_object_or_404(prestamos, id=id_prestamo)
            prestamo.fechaDevolucion = prestamo.fechaDevolucion + timedelta(days=dias_extension)
            prestamo.save()
            mensaje = f"⏰ Plazo extendido {dias_extension} días"

    prestamos_lista = prestamos_lista.order_by('-id')

    paginator = Paginator(prestamos_lista, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    prestamos_gestionar_qs = prestamos.objects.select_related("usuario").order_by('-id')
    paginator_gestionar = Paginator(prestamos_gestionar_qs, 10)
    page_number_gestionar = request.GET.get('page_gestionar')
    page_obj_gestionar = paginator_gestionar.get_page(page_number_gestionar)

    today = timezone.now().date()
    today_plus3 = today + timedelta(days=3)
    dias_restantes_dict = {}
    for p in page_obj:
        if p.fechaDevolucion:
            dias_restantes_dict[p.id] = (p.fechaDevolucion - today).days
        else:
            dias_restantes_dict[p.id] = ''

    dias_restantes_dict_gestionar = {}
    for p in page_obj_gestionar:
        if p.fechaDevolucion:
            dias_restantes_dict_gestionar[p.id] = (p.fechaDevolucion - today).days
        else:
            dias_restantes_dict_gestionar[p.id] = ''

    estadisticas = {}
    if mostrar_estadisticas:
        total_prestamos = prestamos.objects.count()
        pendientes = prestamos.objects.filter(estado='pendiente').count()
        entregados = prestamos.objects.filter(estado='entregado').count()
        devueltos = prestamos.objects.filter(estado='devuelto').count()
        
        hoy = timezone.now().date()
        vencidos = prestamos.objects.filter(
            fechaDevolucion__lt=hoy,
            estado__in=['pendiente', 'entregado']
        ).count()
        
        areas_activas = prestamos.objects.values('areaDestino').annotate(
            total=Count('id')
        ).order_by('-total')[:5]
        
        usuarios_activos = prestamos.objects.values('usuario__nombre', 'usuario__apellido').annotate(
            total=Count('id')
        ).order_by('-total')[:5]
        
        estadisticas = {
            'total_prestamos': total_prestamos,
            'pendientes': pendientes,
            'entregados': entregados,
            'devueltos': devueltos,
            'vencidos': vencidos,
            'areas_activas': areas_activas,
            'usuarios_activos': usuarios_activos
        }

    return render(request, "prestamos.html", {
        "prestamos": prestamos_lista,
        "prestamos_gestionar": page_obj_gestionar,
        "usuarios": usuarios_lista,
        "codigos": codigos_lista,
        "equipos": equipos_lista,
        "insumos": insumos_lista,
        "mensaje": mensaje,
        "filtros_aplicados": filtros_aplicados,
        "estadisticas": estadisticas,
        "mostrar_estadisticas": mostrar_estadisticas,
        "today": today,
        "today_plus3": today_plus3,
        "dias_restantes_dict": dias_restantes_dict,
        "dias_restantes_dict_gestionar": dias_restantes_dict_gestionar,
        "solo_lectura": solo_lectura,
        "today": today,
        "today_plus": today + timedelta(days=3),
    })


@permiso_requerido(["Todo el sistema", "Solo préstamos"], permisos_solo_lectura=["Solo lectura"])
def exportar_prestamos_excel(prestamos_lista, solo_lectura=False):
    prestamos_lista = prestamos.objects.all()
    wb = Workbook()
    ws = wb.active
    ws.title = "Reporte de Préstamos"

    borde = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    ws.merge_cells('A1:H1')
    celda_titulo = ws['A1']
    celda_titulo.value = "Reporte de Préstamos"
    celda_titulo.font = Font(size=14, bold=True)
    celda_titulo.alignment = Alignment(horizontal="center")
    celda_titulo.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")

    encabezados = ["ID", "Usuario", "RUT", "Área", "Motivo", "F. Entrega", "F. Devolución", "Estado"]
    ws.append(encabezados)

    for col_num, encabezado in enumerate(encabezados, 1):
        celda = ws.cell(row=2, column=col_num)
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        celda.alignment = Alignment(horizontal="center")
        celda.border = borde

    hoy = timezone.now().date()
    fila_actual = 3

    for prestamo in prestamos_lista:
        dias_restantes = (prestamo.fechaDevolucion - hoy).days if prestamo.fechaDevolucion else 0

        valores = [
            prestamo.id,
            f"{prestamo.usuario.nombre} {prestamo.usuario.apellido}",
            prestamo.usuario.rut_usuario,
            prestamo.areaDestino,
            prestamo.motivo,
            prestamo.fechaEntrega,
            prestamo.fechaDevolucion,
            prestamo.estado,
        ]

        for col_num, valor in enumerate(valores, 1):
            celda = ws.cell(row=fila_actual, column=col_num, value=valor)
            celda.border = borde
            celda.alignment = Alignment(horizontal="center")

            if prestamo.estado == 'devuelto':
                celda.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
            elif dias_restantes < 0:
                celda.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
            elif dias_restantes <= 3:
                celda.fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")

        fila_actual += 1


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

    fecha_actual = timezone.now().strftime("%Y-%m-%d_%H-%M")
    nombre_archivo = f"reporte_prestamos_{fecha_actual}.xlsx"

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="{nombre_archivo}"'
    wb.save(response)
    return response

@permiso_requerido(["Todo el sistema", "Solo préstamos"], permisos_solo_lectura=["Solo lectura"])
def obtener_detalles_prestamo(request, prestamo_id, solo_lectura=False):
    prestamo = get_object_or_404(prestamos, id=prestamo_id)
    detalles = detallePrestamo.objects.filter(prestamo=prestamo).select_related('codigo')
    
    detalles_data = []
    for detalle in detalles:
        if detalle.tipo == 'equipo':
            equipo = equipos.objects.get(codigo_id=detalle.codigo_id)
            detalles_data.append({
                'tipo': 'Equipo',
                'codigo': detalle.codigo.codigo_barras_id,
                'nombre': equipo.modelo,
                'cantidad': detalle.cantidad,
                'categoria': equipo.categoria
            })
        elif detalle.tipo == 'insumo':
            insumo = insumos.objects.get(codigo_id=detalle.codigo_id)
            detalles_data.append({
                'tipo': 'Insumo',
                'codigo': detalle.codigo.codigo_barras_id,
                'nombre': insumo.nombre,
                'cantidad': detalle.cantidad,
                'categoria': insumo.categoria
            })
    
    return JsonResponse({
        'prestamo': {
            'id': prestamo.id,
            'usuario': f"{prestamo.usuario.nombre} {prestamo.usuario.apellido}",
            'rut': prestamo.usuario.rut_usuario,
            'area': prestamo.areaDestino,
            'motivo': prestamo.motivo,
            'fechaEntrega': prestamo.fechaEntrega.strftime('%Y-%m-%d'),
            'fechaDevolucion': prestamo.fechaDevolucion.strftime('%Y-%m-%d'),
            'estado': prestamo.estado
        },
        'detalles': detalles_data
    })

@permiso_requerido(["Todo el sistema", "Solo préstamos"],permisos_solo_lectura=["Solo lectura"])

def dashboard_prestamos(request, solo_lectura=False):
    hoy = timezone.now().date()
    
    total_prestamos = prestamos.objects.count()
    activos = prestamos.objects.filter(estado__in=['pendiente', 'entregado']).count()
    vencidos = prestamos.objects.filter(
        fechaDevolucion__lt=hoy,
        estado__in=['pendiente', 'entregado']
    ).count()
    
    proximos_vencer = prestamos.objects.filter(
        fechaDevolucion__range=[hoy, hoy + timedelta(days=7)],
        estado__in=['pendiente', 'entregado']
    ).count()
    
    prestamos_recientes = prestamos.objects.select_related('usuario').order_by('-id')[:5]
    
    areas_mas_activas = prestamos.objects.values('areaDestino').annotate(
        total=Count('id')
    ).order_by('-total')[:5]
    
    return render(request, 'dashboard_prestamos.html', {
        'total_prestamos': total_prestamos,
        'activos': activos,
        'vencidos': vencidos,
        'proximos_vencer': proximos_vencer,
        'prestamos_recientes': prestamos_recientes,
        'areas_mas_activas': areas_mas_activas
    })

@permiso_requerido(["Todo el sistema", "Solo equipos, insumos y stock"])
def administrar_soporte(request, solo_lectura=False):
    mensaje = ""

    soporte_lista = soporte.objects.all()
    usuarios_lista = usuarios.objects.all()
    equipos_lista = equipos.objects.all()

    if request.method == "POST":
        if "crear" in request.POST:
            descripcion = request.POST.get("descripcion")
            fechaInicio = request.POST.get("fechaInicio")
            fechaFin = request.POST.get("fechaFin")
            responsable_id = request.POST.get("responsable")
            equipo_id= request.POST.get("equipo")

            responsable = get_object_or_404(usuarios, pk=responsable_id)
            equipo= get_object_or_404(equipos, pk=equipo_id)

            nuevoS= soporte(
                descripcion=descripcion,
                fechaInicio=fechaInicio,
                fechaFin=fechaFin,
                responsable=responsable,
                equipo=equipo
            )
            nuevoS.save()
            mensaje = "Soporte creado exitosamente."

        elif "buscarRes" in request.POST:
            responsable = request.POST.get("buscarRes")
            resultado = soporte.objects.filter(responsable__icontains=responsable)
            usuarios_lista = usuarios.objects.all()
            return render(request, "roles.html", {
                "soporte": resultado,
                "usuarios": usuarios_lista,
                "mensaje": f"Resultados para '{responsable}': {resultado.count()} registros encontrados."
            })
        
        elif "buscarEquipo" in request.POST:
            equipo = request.POST.get("buscarEquipo")
            resultado = soporte.objects.filter(equipo__icontains=equipo)
            equipos_lista = equipos.objects.all()
            return render(request, "roles.html", {
                "soporte": resultado,
                "equipo": equipos_lista,
                "mensaje": f"Resultados para '{equipo}': {resultado.count()} registros encontrados."
            })

    soporte_lista = soporte.objects.all()
    usuarios_lista = usuarios.objects.all()

    return render(request, "soporte.html", {
        "soporte": soporte_lista,
        "usuarios": usuarios_lista,
        "equipos": equipos_lista,
        "mensaje": mensaje
    }) 

def cerrar_sesion(request):
    request.session.flush()
    return redirect('login')