from django.urls import path
from . import views

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("productos/", views.catalogo_view, name="lista_productos"),
    path("nosotros/", views.nosotros, name="nosotros"),
    path("carrito/", views.carrito_view, name="carrito"),
    path("carrito/agregar/", views.agregar_al_carrito, name="agregar_al_carrito"),
    path("carrito/quitar/", views.quitar_del_carrito, name="quitar_del_carrito"),
    path("carrito/finalizar/", views.finalizar_compra, name="finalizar_compra"),
    path("catalogo/", views.catalogo_view, name="catalogo"),
    path("catalogo/<str:marca>/", views.catalogo_view, name="catalogo_marca"),
    path("ficha/", views.ficha, name="ficha"),
    path("ficha/ticket/<int:compra_id>/", views.descargar_ticket, name="descargar_ticket"),
    path("mis-compras/", views.mis_compras, name="mis_compras"),
    path("usuario/", views.usuario_view, name="usuario"),
    path("usuario/editar/", views.editar_usuario, name="editar_usuario"),
    path("usuario/eliminar/", views.eliminar_usuario, name="eliminar_usuario"),
    path("logout/", views.cerrar_sesion, name="logout"),
    path("producto/ver/", views.abrir_producto_inicio, name="abrir_producto_inicio"),
    path("producto/<int:producto_id>/", views.detalle_producto, name="detalle_producto"),
]