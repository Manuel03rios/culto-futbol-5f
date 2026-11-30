from django.contrib import admin

from .models import (
    ComentarioProducto,
    Compra,
    DetalleCompra,
    Perfil,
    Producto,
    ejemplo,
    empleado,
)


class DetalleCompraInline(admin.TabularInline):
    model = DetalleCompra
    extra = 0


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre", "marca", "precio")
    list_filter = ("marca",)
    search_fields = ("nombre", "marca", "descripcion")


@admin.register(ComentarioProducto)
class ComentarioProductoAdmin(admin.ModelAdmin):
    list_display = ("id", "producto", "usuario", "calificacion", "fecha")
    list_filter = ("calificacion", "fecha")
    search_fields = ("producto__nombre", "usuario__username", "comentario")


@admin.register(Compra)
class CompraAdmin(admin.ModelAdmin):
    list_display = ("id", "usuario", "total", "fecha")
    list_filter = ("fecha",)
    search_fields = ("usuario__username", "usuario__first_name", "usuario__email")
    inlines = [DetalleCompraInline]


@admin.register(DetalleCompra)
class DetalleCompraAdmin(admin.ModelAdmin):
    list_display = ("id", "compra", "nombre_producto", "cantidad", "precio_unitario", "subtotal")
    search_fields = ("nombre_producto", "compra__usuario__username")


@admin.register(Perfil)
class PerfilAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "direccion", "codigo_postal", "telefono")
    search_fields = ("user__username", "user__first_name", "direccion", "codigo_postal")


admin.site.register(ejemplo)
admin.site.register(empleado)