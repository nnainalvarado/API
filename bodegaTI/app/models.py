from django.db import models
from django.contrib.auth.hashers import make_password, check_password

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
    codigo_barras_id = models.IntegerField(primary_key=True)

    class Meta: 
        db_table= "codigoBarras"

class equipos(models.Model):
    categoria = models.CharField(max_length=30)
    modelo = models.CharField(max_length=30)
    numeroSerie = models.IntegerField()
    caracteristicas = models.TextField()
    estado = models.CharField(max_length=15)
    codigo = models.ForeignKey(codigoBarras, on_delete=models.CASCADE)

    class Meta:
        db_table="equipos"

class insumos(models.Model):
    nombre = models.CharField(max_length=20)
    categoria = models.CharField(max_length=20)
    cantidad = models.IntegerField()
    
    class Meta:
        db_table="insumos"

class detalleInsumos(models.Model):
    tipo = models.CharField(max_length=30)
    cantidad = models.IntegerField()
    fecha = models.DateField()
    comentario = models.TextField()
    insumo = models.ForeignKey(insumos, on_delete=models.CASCADE)
    usuario = models.ForeignKey(usuarios, on_delete=models.CASCADE)

    class Meta:
        db_table="detalleInsumos"

class soporte(models.Model):
    tipo = models.CharField(max_length=30)
    descripcion = models.TextField()
    fechaInicio = models.DateField()    
    fechaFin = models.DateField(    )
    responsable = models.ForeignKey(usuarios, on_delete=models.CASCADE)
    equipo = models.ForeignKey(equipos, on_delete=models.CASCADE)

    class Meta:
        db_table="soporte"

class prestamos(models.Model):
    areaDestino = models.CharField(max_length=50)
    motivo = models.TextField()
    fechaEntrega = models.DateField()
    fechaDevolucion= models.DateField()
    usuario = models.ForeignKey(usuarios, on_delete=models.CASCADE)

    class Meta:
        db_table="prestamos"
