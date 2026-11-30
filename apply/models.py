from django.contrib.auth.models import User
from django.db import models


class ejemplo(models.Model):
    nombre = models.CharField(max_length=100)

    def __str__(self):
        return self.nombre


class empleado(models.Model):
    nombre = models.CharField(max_length=100)
    edad = models.IntegerField()

    def __str__(self):
        return f"{self.nombre} ({self.edad})"


class Perfil(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="perfil",
    )
    direccion = models.CharField(max_length=255)
    codigo_postal = models.CharField(max_length=20)
    telefono = models.CharField(max_length=30)

    def __str__(self):
        nombre = self.user.first_name or self.user.username
        return f"Perfil de {nombre} ({self.user.username})"


class Producto(models.Model):
    nombre = models.CharField(max_length=200)
    marca = models.CharField(max_length=100, blank=True, default="")
    descripcion = models.TextField(blank=True, default="")
    precio = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.nombre} - ${self.precio}"


class Compra(models.Model):
    usuario = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="compras",
    )
    fecha = models.DateTimeField(auto_now_add=True)
    total = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ["-fecha", "-id"]

    def __str__(self):
        nombre = self.usuario.first_name or self.usuario.username
        return f"Orden #{self.id} - {nombre} (${self.total})"


class DetalleCompra(models.Model):
    compra = models.ForeignKey(
        Compra,
        on_delete=models.CASCADE,
        related_name="detalles",
    )
    producto = models.ForeignKey(
        Producto,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    nombre_producto = models.CharField(max_length=200)
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    cantidad = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.nombre_producto} x{self.cantidad} (Orden #{self.compra.id})"

    @property
    def subtotal(self):
        return self.precio_unitario * self.cantidad


class ComentarioProducto(models.Model):
    producto = models.ForeignKey(
        Producto,
        on_delete=models.CASCADE,
        related_name="comentarios",
    )
    usuario = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="comentarios_productos",
    )
    calificacion = models.PositiveSmallIntegerField(default=5)
    comentario = models.TextField()
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha", "-id"]

    def __str__(self):
        nombre = self.usuario.first_name or self.usuario.username
        return f"{self.producto.nombre} - {self.calificacion}★ ({nombre})"