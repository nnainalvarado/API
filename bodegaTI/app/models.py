import os
from django.db import models
from django.contrib.auth.hashers import make_password, check_password
from django.conf import settings
import barcode
from barcode.writer import ImageWriter

class rol(models.Model):
    nombre=models.CharField(max_length=20)
    permisos=models.CharField(max_length=30)

    class Meta:
        db_table= "rol"

class usuarios(models.Model):
    rut_usuario = models.CharField(max_length=12)
    contraseña = models.CharField(max_length=128)
    nombre = models.CharField(max_length=20)
    apellido = models.CharField(max_length=20)
    correo = models.EmailField(max_length=50)
    telefono = models.IntegerField()
    rol = models.ForeignKey(rol, on_delete=models.SET_NULL, null=True, blank=True)
    estado = models.BooleanField(default=True)

    def set_password(self, raw_password):
        self.contraseña = make_password(raw_password)

    def check_password(self, raw_password):
        return check_password(raw_password, self.contraseña)

    class Meta:
        db_table = "usuarios"

class codigoBarras(models.Model):
    codigo_barras_id = models.AutoField(primary_key=True)
    imagen=models.ImageField(upload_to="barcodes/", blank=True)

    def generar_codigo(self, subcarpeta=None):
        codigo=str(self.codigo_barras_id).zfill(8)
        destino=os.path.join(settings.MEDIA_ROOT, "barcodes", subcarpeta)
        os.makedirs(destino, exist_ok=True)
        archivo=f"codigo_{codigo}.png"
        rutaFinal=os.path.join(destino, archivo)
        sinExtension=os.path.splitext(rutaFinal)[0]

        barcode_class=barcode.get_barcode_class("code128")
        codigoBarra=barcode_class(codigo, writer=ImageWriter())
        codigoBarra.save(sinExtension)

        self.imagen=f"barcodes/{subcarpeta}/{archivo}" if subcarpeta else f"barcodes/{archivo}"
        self.save(update_fields=["imagen"])

    class Meta: 
        db_table= "codigoBarras"

class equipos(models.Model):
    categoria = models.CharField(max_length=30)
    modelo = models.CharField(max_length=30)
    numeroSerie = models.CharField(max_length=20)
    caracteristicas = models.TextField()
    estado = models.CharField(max_length=15)
    cantidad = models.IntegerField()
    codigo = models.ForeignKey(codigoBarras, on_delete=models.CASCADE, null=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.codigo:
            nuevoCodigo=codigoBarras.objects.create()
            super().save(*args, **kwargs)
            nuevoCodigo.generar_codigo("equipos")
            self.codigo=nuevoCodigo
        super().save(*args, **kwargs)

    class Meta:
        db_table="equipos"

class insumos(models.Model):
    nombre = models.CharField(max_length=20)
    categoria = models.CharField(max_length=20)
    cantidad = models.IntegerField()
    estado = models.CharField(max_length=15)
    codigo = models.ForeignKey(codigoBarras, on_delete=models.CASCADE, null=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.codigo:
            nuevoCodigo=codigoBarras.objects.create()
            super().save(*args, **kwargs)
            nuevoCodigo.generar_codigo("insumos")
            self.codigo=nuevoCodigo
        super().save(*args, **kwargs)

    class Meta:
        db_table="insumos"

class soporte(models.Model):
    descripcion = models.TextField()
    fechaInicio = models.DateField()    
    fechaFin = models.DateField()
    responsable = models.ForeignKey(usuarios, on_delete=models.CASCADE)
    equipo = models.ForeignKey(equipos, on_delete=models.CASCADE)

    class Meta:
        db_table="soporte"

class prestamos(models.Model):
    areaDestino = models.CharField(max_length=50)
    motivo = models.TextField()
    fechaEntrega = models.DateField()
    fechaDevolucion= models.DateField()
    estado = models.CharField(max_length=15)
    usuario = models.ForeignKey(usuarios, on_delete=models.CASCADE, related_name='prestamos_usuario')
    representante = models.ForeignKey(usuarios, on_delete=models.CASCADE, related_name='encargado_area_destino', null=True, blank=True)

    class Meta:
        db_table="prestamos"


TIPO=[
    ("equipo", "Equipo"),
    ("insumo", "Insumo"),
]

class detallePrestamo(models.Model):
    prestamo = models.ForeignKey(prestamos, on_delete=models.CASCADE)
    tipo= models.CharField(max_length=30, choices=TIPO)
    codigo= models.ForeignKey(codigoBarras, on_delete=models.CASCADE)
    cantidad = models.IntegerField()

    class Meta:
        db_table="detallePrestamos"
    codigo= models.ForeignKey(codigoBarras, on_delete=models.CASCADE)
    cantidad = models.IntegerField()

    class Meta:
        db_table="detallePrestamos"
