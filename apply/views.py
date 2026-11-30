import re
from decimal import Decimal, InvalidOperation
from io import BytesIO

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.db.models import Avg, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from .models import (
    ComentarioProducto,
    Compra,
    DetalleCompra,
    Perfil,
    Producto,
)

MARCAS_CULTO_5F = [
    "Adidas",
    "Nike",
    "Puma",
    "New Era",
    "Rinat",
    "Elite Sport",
    "Pirma",
    "Charly",
    "New Balance",
    "Joma",
]

SINONIMOS_BUSQUEDA = {
    "jersey": ["jersey", "playera", "camiseta", "uniforme"],
    "jerseys": ["jersey", "playera", "camiseta", "uniforme"],
    "playera": ["jersey", "playera", "camiseta", "uniforme"],
    "playeras": ["jersey", "playera", "camiseta", "uniforme"],
    "tachon": ["tachon", "tachones", "botas", "tenis", "mercurial", "predator", "f50", "future", "ultra"],
    "tachones": ["tachon", "tachones", "botas", "tenis", "mercurial", "predator", "f50", "future", "ultra"],
    "tenis": ["tachon", "tachones", "botas", "tenis", "mercurial", "predator", "f50", "future", "ultra"],
    "balon": ["balon", "balones", "pelota"],
    "balones": ["balon", "balones", "pelota"],
    "guante": ["guante", "guantes", "portero"],
    "guantes": ["guante", "guantes", "portero"],
    "accesorio": ["accesorio", "accesorios", "gorra", "espinillera", "calceta", "termo"],
    "accesorios": ["accesorio", "accesorios", "gorra", "espinillera", "calceta", "termo"],
}

PALABRAS_EXCLUIR_JERSEY = [
    "tachon",
    "tachones",
    "tenis",
    "botas",
    "balon",
    "balón",
    "balones",
    "guante",
    "guantes",
    "gorra",
    "espinillera",
    "sudadera",
]

TERMINOS_EQUIPO = {
    "américa": ["américa", "america"],
    "america": ["américa", "america"],
    "chivas": ["chivas"],
    "cruz azul": ["cruz azul", "pirma"],
    "real madrid": ["real madrid", "madrid"],
    "barcelona": ["barcelona"],
    "alemania": ["alemania"],
    "méxico": ["méxico", "mexico"],
    "mexico": ["méxico", "mexico"],
}

PRODUCTOS_INICIALES_FUTBOL = [
    # Jerseys (7)
    ("Jersey adidas Club América 26/27 Local", "Adidas", "Jersey oficial local Club América temporada 26/27 con tejido transpirable.", Decimal("1899.00"), "America3.jpg"),
    ("Jersey adidas Club América 26/27 110 Aniversario", "Adidas", "Jersey edición aniversario para hombres con detalles clásicos.", Decimal("3199.00"), "America4.jpg"),
    ("Jersey Nike Chivas Tercero 26/27 Match", "Nike", "Jersey tercer uniforme Chivas versión Match de alto rendimiento.", Decimal("2999.00"), "Chivas3.jpg"),
    ("Jersey Nike FC Barcelona Visita 26/27 Match", "Nike", "Jersey de visita FC Barcelona temporada 26/27 para hombre.", Decimal("2999.00"), "Barcelona5.jpg"),
    ("Jersey adidas Real Madrid Local 26/27", "Adidas", "Jersey local Real Madrid temporada 26/27 con corte clásico.", Decimal("2199.00"), "Madrid.jpg"),
    ("Jersey adidas Selección de Alemania Tercero 26", "Adidas", "Jersey tercero de la Selección de Alemania para hombre.", Decimal("1999.00"), "Alemania3.webp"),
    ("Jersey adidas Selección de México Local", "Adidas", "Jersey oficial de la Selección de México con diseño conmemorativo.", Decimal("1899.00"), "Mexico.jpg"),

    # Tachones (6)
    ("Tenis de Fútbol Nike Mercurial Superfly 11 Elite FG", "Nike", "Calzado de fútbol Nike Mercurial Superfly 11 Elite suela FG para pasto natural.", Decimal("7599.00"), "Tachones2.webp"),
    ("Tenis de Fútbol Nike Phantom GX 2 Academy TF", "Nike", "Tachones Nike Phantom GX 2 Academy suela multitaco TF para pasto sintético.", Decimal("2399.00"), "Tachones3.jpg"),
    ("Tenis de Fútbol adidas Predator Elite FG", "Adidas", "Calzado adidas Predator Elite suela FG con elementos de control en el empeine.", Decimal("5899.00"), "Tachones4.webp"),
    ("Tenis de Fútbol adidas F50 League TF", "Adidas", "Tachones ligeros adidas F50 League suela multitaco TF para cancha rápida.", Decimal("1999.00"), "Tachones5.jpg"),
    ("Tenis de Fútbol Puma Future 7 Match FG/AG", "Puma", "Calzado Puma Future 7 Match con ajuste adaptable y suela FG/AG.", Decimal("2299.00"), "Tachones6.jpg"),
    ("Tenis de Fútbol Puma Ultra Match IT", "Puma", "Calzado para fútbol sala y cancha cubierta Puma Ultra Match suela IT.", Decimal("1899.00"), "Tachones7.webp"),

    # Balones, Guantes y Accesorios base (4)
    ("Balón de Fútbol adidas Champions League Pro", "Adidas", "Balón oficial de partido con paneles termosellados y excelente aerodinámica.", Decimal("3499.00"), "Balon.jpg"),
    ("Guantes de Portero Rinat Asimetrik Pro", "Rinat", "Guantes de portero con látex de alto agarre y corte ergonómico.", Decimal("1699.00"), "Guantes2.jpg"),
    ("Gorra New Era 9FORTY Clubes y Selecciones", "New Era", "Gorra ajustable New Era 9FORTY con escudo bordado para uso diario.", Decimal("799.00"), "Gorra.jpg"),
    ("Espinilleras adidas Tiro Club con Tobillera", "Adidas", "Espinilleras ligeras con placa rígida y protección en el tobillo.", Decimal("549.00"), "Rodilleras.jpg"),

    # Pirma (3)
    ("Jersey Pirma Local Temporada 26/27", "Pirma", "Jersey Pirma oficial de local con corte cómodo y tela ligera.", Decimal("1299.00"), "Cruz azul.webp"),
    ("Tenis de Fútbol Pirma Multitaco TF", "Pirma", "Tachones Pirma con suela multitaco TF ideal para pasto sintético.", Decimal("1199.00"), "Tachones8.webp"),
    ("Balón de Fútbol Pirma Entrenamiento No. 5", "Pirma", "Balón Pirma tamaño oficial No. 5 para entrenamientos y cascaritas.", Decimal("599.00"), "Balon2.jpg"),

    # Charly (3)
    ("Jersey Charly Local Temporada 26/27", "Charly", "Jersey Charly de local con diseño deportivo y ajuste clásico.", Decimal("1299.00"), "atlas.webp"),
    ("Tenis de Fútbol Charly Cancha TF", "Charly", "Calzado deportivo Charly con tracción firme en canchas sintéticas.", Decimal("1149.00"), "Tachones9.webp"),
    ("Sudadera Charly Deportiva con Cierre", "Charly", "Sudadera Charly ideal para antes y después del entrenamiento.", Decimal("999.00"), "Sudadera.jpg"),

    # New Balance (3)
    ("Jersey New Balance Local Temporada 26/27", "New Balance", "Jersey New Balance con tecnología de ventilación para partidos.", Decimal("1799.00"), "Camisa2.webp"),
    ("Tenis de Fútbol New Balance Furon v7+ FG", "New Balance", "Tachones New Balance Furon diseñados para velocidad y aceleración.", Decimal("3299.00"), "Tachones10.png"),
    ("Tenis New Balance Lifestyle Deportivos", "New Balance", "Calzado casual New Balance cómodo para uso diario y urbano.", Decimal("2199.00"), "Tachones11.jpg"),

    # Joma (3)
    ("Jersey Joma Local Temporada 26/27", "Joma", "Jersey Joma de fútbol con diseño moderno y costuras reforzadas.", Decimal("1199.00"), "Camisa.jpg"),
    ("Tenis de Fútbol Joma Sala / TF", "Joma", "Calzado Joma para fútbol sala y cancha sintética con gran control.", Decimal("1299.00"), "Tachones12.jpg"),
    ("Balón de Fútbol Joma Oficial Partido", "Joma", "Balón Joma de gran durabilidad para entrenamientos y torneos.", Decimal("699.00"), "Balon4.webp"),
]

IMAGEN_INICIAL_POR_NOMBRE = {
    nombre.lower(): imagen
    for nombre, _, _, _, imagen in PRODUCTOS_INICIALES_FUTBOL
}

IMAGENES_POR_CLAVE = [
    ("110 aniversario", "America4.jpg"),
    ("américa", "America3.jpg"),
    ("america", "America3.jpg"),
    ("chivas", "Chivas3.jpg"),
    ("barcelona", "Barcelona5.jpg"),
    ("madrid", "Madrid.jpg"),
    ("alemania", "Alemania3.webp"),
    ("méxico", "Mexico.jpg"),
    ("mexico", "Mexico.jpg"),
    ("atlas", "atlas.webp"),
    ("cruz azul", "Cruz azul.webp"),
    ("mercurial", "Tachones2.webp"),
    ("phantom", "Tachones3.jpg"),
    ("predator", "Tachones4.webp"),
    ("f50", "Tachones5.jpg"),
    ("future", "Tachones6.jpg"),
    ("ultra", "Tachones7.webp"),
    ("champions", "Balon.jpg"),
    ("rinat", "Guantes2.jpg"),
    ("gorra", "Gorra.jpg"),
    ("espinillera", "Rodilleras.jpg"),
    ("pirma", "Cruz azul.webp"),
    ("charly", "atlas.webp"),
    ("cancha tf", "Tachones9.webp"),
    ("sudadera", "Sudadera.jpg"),
    ("new balance", "Camisa2.webp"),
    ("furon", "Tachones10.png"),
    ("lifestyle", "Tachones11.jpg"),
    ("joma", "Camisa.jpg"),
    ("sala / tf", "Tachones12.jpg"),
    ("balón de fútbol joma", "Balon4.webp"),
]

IMAGEN_POR_MARCA = {
    "adidas": "America3.jpg",
    "nike": "Chivas3.jpg",
    "puma": "Tachones6.jpg",
    "new era": "Gorra.jpg",
    "rinat": "Guantes2.jpg",
    "pirma": "Cruz azul.webp",
    "charly": "atlas.webp",
    "new balance": "Camisa2.webp",
    "joma": "Camisa.jpg",
}


def _asegurar_productos_futbol(request=None):
    """Asegura que los productos base de Culto Fútbol 5F existan en la BD."""
    for nombre, marca, descripcion, precio, imagen in PRODUCTOS_INICIALES_FUTBOL:
        Producto.objects.get_or_create(
            nombre=nombre,
            defaults={
                "marca": marca,
                "descripcion": descripcion,
                "precio": precio,
            },
        )
        if request is not None:
            clave = f"img_prod_{nombre.lower()}"
            request.session[clave] = imagen

    if request is not None:
        request.session.modified = True


def _resolver_imagen_producto(nombre, marca=""):
    nombre_limpio = (nombre or "").lower().strip()
    if nombre_limpio in IMAGEN_INICIAL_POR_NOMBRE:
        return IMAGEN_INICIAL_POR_NOMBRE[nombre_limpio]

    for clave, archivo in IMAGENES_POR_CLAVE:
        if clave in nombre_limpio:
            return archivo

    texto_marca = (marca or "").lower().strip()
    return IMAGEN_POR_MARCA.get(texto_marca, "")


def _obtener_imagen_producto(request, producto):
    nombre_limpio = (producto.nombre or "").lower().strip()
    if nombre_limpio in IMAGEN_INICIAL_POR_NOMBRE:
        return IMAGEN_INICIAL_POR_NOMBRE[nombre_limpio]

    imagen_sesion = request.session.get(f"img_prod_{nombre_limpio}", "")
    return imagen_sesion or _resolver_imagen_producto(producto.nombre, producto.marca)


def _limpiar_precio(valor):
    texto = str(valor or "0").replace("$", "").replace(",", "").strip()
    return Decimal(texto)


def _aplicar_filtro_solo_jerseys(queryset):
    """Devuelve únicamente productos que sean jerseys y excluye tachones/accesorios."""
    qs = queryset.filter(nombre__icontains="jersey")
    for palabra in PALABRAS_EXCLUIR_JERSEY:
        qs = qs.exclude(nombre__icontains=palabra)
    return qs


def _aplicar_filtro_solo_balones(queryset):
    """Devuelve únicamente productos que sean balones."""
    return queryset.filter(
        Q(nombre__icontains="balón") | Q(nombre__icontains="balon")
    )


def _aplicar_filtro_equipo(queryset, equipo):
    """Filtra por el equipo solicitado buscando en nombre, descripción o marca."""
    clave = (equipo or "").strip().lower()
    if not clave:
        return queryset

    variantes = TERMINOS_EQUIPO.get(clave, [equipo.strip()])
    filtro_equipo = Q()
    for termino in variantes:
        filtro_equipo |= (
            Q(nombre__icontains=termino)
            | Q(descripcion__icontains=termino)
            | Q(marca__icontains=termino)
        )
    return queryset.filter(filtro_equipo)


def obtener_resumen_carrito(request):
    """Devuelve el conteo total de artículos y montos del carrito en sesión."""
    carrito_sesion = request.session.get("carrito", [])
    return _calcular_resumen_carrito(carrito_sesion)


def inicio(request):
    _asegurar_productos_futbol(request)

    query = (request.GET.get("q") or "").strip()
    categoria = (request.GET.get("categoria") or "").strip()
    productos_busqueda = None

    if query or categoria:
        qs = Producto.objects.all()
        if query:
            qs = qs.filter(
                Q(nombre__icontains=query)
                | Q(marca__icontains=query)
                | Q(descripcion__icontains=query)
            )
        if categoria:
            qs = qs.filter(descripcion__icontains=categoria)
        productos_busqueda = list(qs)
        for prod in productos_busqueda:
            prod.imagen_archivo = _obtener_imagen_producto(request, prod)

    _, cantidad_articulos, _, _, _ = obtener_resumen_carrito(request)

    context = {
        "query": query,
        "categoria": categoria,
        "productos_busqueda": productos_busqueda,
        "cantidad_articulos": cantidad_articulos,
    }
    return render(request, "inicio.html", context)


def catalogo_view(request, marca=None):
    _asegurar_productos_futbol(request)

    marca_seleccionada = (marca or request.GET.get("marca") or "").strip()
    query = (request.GET.get("q") or "").strip()
    tipo = (request.GET.get("tipo") or "").strip().lower()
    equipo = (request.GET.get("equipo") or "").strip()

    productos_bd = Producto.objects.all().order_by("id")

    if marca_seleccionada and marca_seleccionada.lower() != "todas":
        productos_bd = productos_bd.filter(marca__iexact=marca_seleccionada)

    if tipo == "jersey" or equipo:
        productos_bd = _aplicar_filtro_solo_jerseys(productos_bd)
        if equipo:
            productos_bd = _aplicar_filtro_equipo(productos_bd, equipo)
        elif query:
            productos_bd = _aplicar_filtro_equipo(productos_bd, query)
    elif tipo == "balon":
        productos_bd = _aplicar_filtro_solo_balones(productos_bd)
    elif query:
        termino = query.lower().strip()
        if termino in ("jersey", "jerseys", "playera", "playeras"):
            productos_bd = _aplicar_filtro_solo_jerseys(productos_bd)
        elif termino in ("balon", "balones", "pelota"):
            productos_bd = _aplicar_filtro_solo_balones(productos_bd)
        else:
            terminos_clave = SINONIMOS_BUSQUEDA.get(termino)

            if not terminos_clave and termino.endswith("s") and len(termino) > 3:
                singular = termino[:-1]
                terminos_clave = SINONIMOS_BUSQUEDA.get(singular, [singular, termino])

            if terminos_clave:
                filtro = Q()
                for palabra in terminos_clave:
                    filtro |= (
                        Q(nombre__icontains=palabra)
                        | Q(descripcion__icontains=palabra)
                        | Q(marca__icontains=palabra)
                    )
                productos_bd = productos_bd.filter(filtro)
            else:
                productos_bd = productos_bd.filter(
                    Q(nombre__icontains=query)
                    | Q(marca__icontains=query)
                    | Q(descripcion__icontains=query)
                )

    lista_productos = list(productos_bd)
    for prod in lista_productos:
        prod.imagen_archivo = _obtener_imagen_producto(request, prod)

    _, cantidad_articulos, _, _, _ = obtener_resumen_carrito(request)

    etiqueta_filtro = equipo or query or (
        "Jerseys" if tipo == "jersey" else ("Balones" if tipo == "balon" else "")
    )

    context = {
        "marca": marca_seleccionada,
        "marca_activa": marca_seleccionada,
        "query": etiqueta_filtro,
        "tipo": tipo,
        "equipo": equipo,
        "marcas": MARCAS_CULTO_5F,
        "productos_bd": lista_productos,
        "total_productos": len(lista_productos),
        "cantidad_articulos": cantidad_articulos,
    }
    return render(request, "catalogo.html", context)


def abrir_producto_inicio(request):
    nombre = (request.GET.get("nombre") or "").strip()
    precio_raw = (request.GET.get("precio") or "0").strip()
    marca = (request.GET.get("marca") or "Culto Fútbol 5F").strip()
    descripcion = (request.GET.get("descripcion") or "").strip()
    imagen = (request.GET.get("imagen") or "").strip()

    if not nombre:
        return redirect("catalogo")

    if imagen:
        request.session[f"img_prod_{nombre.lower()}"] = imagen
        request.session.modified = True

    producto = Producto.objects.filter(nombre__iexact=nombre).first()
    if not producto:
        try:
            precio_limpio = _limpiar_precio(precio_raw)
        except InvalidOperation:
            precio_limpio = Decimal("0.00")

        producto = Producto.objects.create(
            nombre=nombre,
            marca=marca,
            descripcion=descripcion or f"{nombre} disponible en Culto Fútbol 5F.",
            precio=precio_limpio,
        )

    return redirect("detalle_producto", producto_id=producto.id)


def detalle_producto(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id)

    if request.method == "POST":
        if not request.user.is_authenticated:
            return redirect(f"/usuario/?action=login&next=/producto/{producto.id}/")

        try:
            calificacion = int(request.POST.get("calificacion", "5"))
        except ValueError:
            calificacion = 5

        calificacion = max(1, min(5, calificacion))
        texto_comentario = (request.POST.get("comentario") or "").strip()

        if texto_comentario:
            ComentarioProducto.objects.create(
                producto=producto,
                usuario=request.user,
                calificacion=calificacion,
                comentario=texto_comentario,
            )

        return redirect("detalle_producto", producto_id=producto.id)

    comentarios = producto.comentarios.select_related("usuario").all()
    total_opiniones = comentarios.count()
    promedio_raw = comentarios.aggregate(promedio=Avg("calificacion"))["promedio"]
    promedio_estrellas = round(promedio_raw, 1) if promedio_raw else 0.0

    distribucion = []
    for estrellas in [5, 4, 3, 2, 1]:
        cantidad = comentarios.filter(calificacion=estrellas).count()
        porcentaje = (
            int(round((cantidad / total_opiniones) * 100))
            if total_opiniones > 0
            else 0
        )
        distribucion.append({
            "estrellas": estrellas,
            "cantidad": cantidad,
            "porcentaje": porcentaje,
        })

    relacionados = list(
        Producto.objects.filter(marca__iexact=producto.marca)
        .exclude(id=producto.id)[:4]
    )
    if len(relacionados) < 4:
        faltantes = 4 - len(relacionados)
        ids_excluidos = [producto.id] + [p.id for p in relacionados]
        extras = (
            Producto.objects.exclude(id__in=ids_excluidos)
            .order_by("id")[:faltantes]
        )
        relacionados.extend(list(extras))

    for rel in relacionados:
        rel.imagen_archivo = _obtener_imagen_producto(request, rel)

    imagen_archivo = _obtener_imagen_producto(request, producto)
    _, cantidad_articulos, _, _, _ = obtener_resumen_carrito(request)

    return render(
        request,
        "producto_detalle.html",
        {
            "producto": producto,
            "imagen_archivo": imagen_archivo,
            "comentarios": comentarios,
            "promedio_estrellas": promedio_estrellas,
            "total_opiniones": total_opiniones,
            "distribucion": distribucion,
            "relacionados": relacionados,
            "rango_estrellas": [1, 2, 3, 4, 5],
            "cantidad_articulos": cantidad_articulos,
        },
    )


def nosotros(request):
    _, cantidad_articulos, _, _, _ = obtener_resumen_carrito(request)
    return render(request, "inicio.html", {"cantidad_articulos": cantidad_articulos})


def ficha(request):
    ultima_compra = None
    compras = Compra.objects.none()

    if request.user.is_authenticated:
        compras = (
            Compra.objects.filter(usuario=request.user)
            .prefetch_related("detalles")
            .order_by("-fecha", "-id")
        )
        ultima_id = request.session.get("ultima_compra_id")
        if ultima_id:
            ultima_compra = compras.filter(id=ultima_id).first()
        if not ultima_compra:
            ultima_compra = compras.first()

    _, cantidad_articulos, _, _, _ = obtener_resumen_carrito(request)

    return render(
        request,
        "ficha.html",
        {
            "ultima_compra": ultima_compra,
            "compras": compras,
            "cantidad_articulos": cantidad_articulos,
        },
    )


@login_required(login_url="/usuario/?action=login")
def descargar_ticket(request, compra_id):
    compra = get_object_or_404(Compra, id=compra_id, usuario=request.user)
    cliente = request.user.first_name or request.user.username

    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    _, alto = letter
    y = alto - 60

    p.setFont("Helvetica-Bold", 18)
    p.drawString(50, y, "CULTO FUTBOL 5F - TICKET DE COMPRA")
    y -= 24

    p.setFont("Helvetica", 11)
    p.drawString(
        50,
        y,
        f"Orden #: {compra.id}    |    Fecha: {compra.fecha.strftime('%d/%m/%Y %H:%M')}",
    )
    y -= 18
    p.drawString(50, y, f"Cliente: {cliente}")
    y -= 18

    if hasattr(request.user, "perfil") and request.user.perfil:
        perfil = request.user.perfil
        p.drawString(50, y, f"Envio: {perfil.direccion} (CP {perfil.codigo_postal})")
        y -= 18
        p.drawString(50, y, f"Telefono: {perfil.telefono}")
        y -= 18

    y -= 8
    p.line(50, y, 560, y)
    y -= 22

    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, y, "DETALLE DE PRODUCTOS")
    y -= 20

    p.setFont("Helvetica", 10)
    for det in compra.detalles.all():
        subtotal_linea = det.precio_unitario * det.cantidad
        if y < 100:
            p.showPage()
            y = alto - 60
            p.setFont("Helvetica", 10)

        p.drawString(50, y, f"- {det.nombre_producto}")
        y -= 15
        p.drawString(
            65,
            y,
            f"Cantidad: {det.cantidad}   |   Unitario: ${det.precio_unitario:.2f} MXN   |   Subtotal: ${subtotal_linea:.2f} MXN",
        )
        y -= 20

    y -= 6
    p.line(50, y, 560, y)
    y -= 24

    p.setFont("Helvetica-Bold", 13)
    p.drawString(50, y, f"TOTAL LIQUIDADO: ${compra.total:.2f} MXN")
    y -= 28

    p.setFont("Helvetica-Oblique", 10)
    p.drawString(50, y, "Gracias por tu compra en Culto Futbol 5F.")

    p.showPage()
    p.save()

    pdf_bytes = buffer.getvalue()
    buffer.close()

    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = (
        f'attachment; filename="ticket_culto_5f_orden_{compra.id}.pdf"'
    )
    return response


@login_required(login_url="/usuario/?action=login")
def mis_compras(request):
    return redirect("ficha")


def _calcular_resumen_carrito(carrito_sesion):
    items = []
    cantidad_articulos = 0
    subtotal = Decimal("0.00")

    for item in carrito_sesion:
        try:
            precio = _limpiar_precio(item.get("precio", "0"))
            cantidad = int(item.get("cantidad", 1))
        except (InvalidOperation, ValueError):
            continue

        if cantidad <= 0:
            continue

        line_subtotal = (precio * cantidad).quantize(Decimal("0.01"))
        cantidad_articulos += cantidad
        subtotal += line_subtotal

        items.append({
            "nombre": item.get("nombre", "Producto"),
            "precio": precio,
            "cantidad": cantidad,
            "subtotal": line_subtotal,
        })

    impuestos = (subtotal * Decimal("0.08")).quantize(Decimal("0.01"))
    total = (subtotal + impuestos).quantize(Decimal("0.01"))

    return items, cantidad_articulos, subtotal, impuestos, total


def _enviar_recibo_compra(usuario, compra, items, total):
    if not usuario.email:
        return

    lineas = [
        "========================================",
        "CULTO FUTBOL 5F - RECIBO / TICKET DE COMPRA",
        f"Orden #: {compra.id}",
        f"Cliente: {usuario.first_name or usuario.username}",
        "========================================",
        "Productos comprados:",
    ]

    for item in items:
        lineas.append(
            f"- {item['nombre']} | Cant: {item['cantidad']} | "
            f"Unit: ${item['precio']:.2f} | Subtotal: ${item['subtotal']:.2f} MXN"
        )

    lineas.extend([
        "========================================",
        f"TOTAL LIQUIDADO: ${total:.2f} MXN",
        "Gracias por comprar en Culto Futbol 5F.",
        "========================================",
    ])

    try:
        send_mail(
            subject=f"Culto Futbol 5F - Recibo de compra (Orden #{compra.id})",
            message="\n".join(lineas),
            from_email=None,
            recipient_list=[usuario.email],
            fail_silently=True,
        )
    except Exception:
        pass


def carrito_view(request):
    carrito_sesion = request.session.get("carrito", [])
    items, cantidad_articulos, subtotal, impuestos, total = _calcular_resumen_carrito(
        carrito_sesion
    )
    error_pago = request.session.pop("error_pago", "")
    if error_pago:
        request.session.modified = True

    return render(
        request,
        "carrito.html",
        {
            "carrito": items,
            "cantidad_articulos": cantidad_articulos,
            "subtotal": subtotal,
            "impuestos": impuestos,
            "total": total,
            "error_pago": error_pago,
        },
    )


def agregar_al_carrito(request):
    if request.method == "POST":
        nombre = (request.POST.get("nombre") or "").strip()
        precio_raw = (request.POST.get("precio") or "").strip()

        if not nombre or not precio_raw:
            return redirect("carrito")

        try:
            precio_limpio = str(_limpiar_precio(precio_raw))
        except InvalidOperation:
            return redirect("carrito")

        carrito = request.session.get("carrito", [])

        encontrado = False
        for item in carrito:
            if item.get("nombre") == nombre:
                item["cantidad"] = int(item.get("cantidad", 1)) + 1
                item["precio"] = precio_limpio
                encontrado = True
                break

        if not encontrado:
            carrito.append({
                "nombre": nombre,
                "precio": precio_limpio,
                "cantidad": 1,
            })

        request.session["carrito"] = carrito
        request.session.modified = True

        return redirect("carrito")

    return redirect("carrito")


def quitar_del_carrito(request):
    if request.method == "POST":
        nombre = (request.POST.get("nombre") or "").strip()
        carrito = request.session.get("carrito", [])

        if nombre:
            request.session["carrito"] = [
                item for item in carrito if item.get("nombre") != nombre
            ]
            request.session.modified = True

        return redirect("carrito")

    return redirect("carrito")


@login_required(login_url="/usuario/?action=login")
def finalizar_compra(request):
    if request.method == "POST":
        carrito_sesion = request.session.get("carrito", [])
        items, cantidad_articulos, _, _, total = _calcular_resumen_carrito(
            carrito_sesion
        )

        if not items or cantidad_articulos <= 0:
            return redirect("carrito")

        numero_raw = (request.POST.get("numero_tarjeta") or "").strip()
        digitos_tarjeta = re.sub(r"\D", "", numero_raw)
        titular = (request.POST.get("nombre_titular") or "").strip()
        vencimiento = (request.POST.get("vencimiento_tarjeta") or "").strip()
        cvv = re.sub(r"\D", "", (request.POST.get("cvv_tarjeta") or "").strip())
        cuotas = (request.POST.get("cuotas") or "1").strip()

        if len(digitos_tarjeta) < 13 or len(digitos_tarjeta) > 19:
            request.session["error_pago"] = (
                "Debes ingresar un número de tarjeta válido (13 a 19 dígitos) para completar el pago."
            )
            request.session.modified = True
            return redirect("carrito")

        if len(titular) < 3:
            request.session["error_pago"] = (
                "Debes escribir el nombre completo del titular como aparece en la tarjeta."
            )
            request.session.modified = True
            return redirect("carrito")

        if not re.match(r"^(0[1-9]|1[0-2])\/\d{2}$", vencimiento):
            request.session["error_pago"] = (
                "Debes ingresar una fecha de vencimiento válida en formato MM/AA."
            )
            request.session.modified = True
            return redirect("carrito")

        if len(cvv) < 3 or len(cvv) > 4:
            request.session["error_pago"] = (
                "Debes ingresar el código de seguridad (CVV) de 3 o 4 dígitos."
            )
            request.session.modified = True
            return redirect("carrito")

        terminacion = digitos_tarjeta[-4:]

        with transaction.atomic():
            compra = Compra.objects.create(
                usuario=request.user,
                total=total,
            )
            for item in items:
                producto_obj = Producto.objects.filter(
                    nombre__iexact=item["nombre"]
                ).first()
                DetalleCompra.objects.create(
                    compra=compra,
                    producto=producto_obj,
                    nombre_producto=item["nombre"],
                    precio_unitario=item["precio"],
                    cantidad=item["cantidad"],
                )

        _enviar_recibo_compra(request.user, compra, items, total)

        request.session["carrito"] = []
        request.session["ultima_compra_id"] = compra.id
        request.session["ultimo_metodo_pago"] = {
            "metodo": "tarjeta",
            "terminacion": terminacion,
            "cuotas": cuotas,
        }
        request.session.pop("error_pago", None)
        request.session.modified = True
        return redirect("ficha")

    return redirect("carrito")


def usuario_view(request):
    action = request.GET.get("action", "registro")
    next_url = (request.POST.get("next") or request.GET.get("next") or "").strip()

    if action not in ("registro", "login"):
        action = "registro"

    if request.method == "POST":
        form_type = request.POST.get("form_type", "").strip()

        if form_type not in ("registro", "login"):
            action_post = request.GET.get("action", "")
            if action_post in ("registro", "login"):
                form_type = action_post
            elif "direccion" in request.POST:
                form_type = "registro"
            else:
                form_type = "login"

        if form_type == "login":
            username_input = request.POST.get("username", "").strip()
            password = request.POST.get("password", "")

            if not username_input or not password:
                _, cantidad_articulos, _, _, _ = obtener_resumen_carrito(request)
                return render(
                    request,
                    "usuario.html",
                    {
                        "action": "login",
                        "next": next_url,
                        "error": "Ingresa tu usuario y contraseña.",
                        "cantidad_articulos": cantidad_articulos,
                    },
                )

            user_obj = User.objects.filter(username__iexact=username_input).first()
            if user_obj is None and "@" in username_input:
                user_obj = User.objects.filter(email__iexact=username_input).first()

            username_to_auth = user_obj.username if user_obj else username_input
            user = authenticate(request, username=username_to_auth, password=password)

            if user is not None:
                login(request, user)
                destino = next_url if next_url.startswith("/") else "inicio"
                return redirect(destino)

            _, cantidad_articulos, _, _, _ = obtener_resumen_carrito(request)
            return render(
                request,
                "usuario.html",
                {
                    "action": "login",
                    "next": next_url,
                    "error": "Usuario/correo o contraseña incorrectos.",
                    "cantidad_articulos": cantidad_articulos,
                },
            )

        elif form_type == "registro":
            username_input = request.POST.get("username", "").strip()
            nombre = (
                request.POST.get("first_name") or request.POST.get("nombre") or ""
            ).strip()
            password = request.POST.get("password", "")
            direccion = request.POST.get("direccion", "").strip()
            codigo_postal = request.POST.get("codigo_postal", "").strip()
            telefono = request.POST.get("telefono", "").strip()

            if not all([
                username_input,
                nombre,
                password,
                direccion,
                codigo_postal,
                telefono,
            ]):
                _, cantidad_articulos, _, _, _ = obtener_resumen_carrito(request)
                return render(
                    request,
                    "usuario.html",
                    {
                        "action": "registro",
                        "next": next_url,
                        "error": "Completa todos los campos obligatorios.",
                        "cantidad_articulos": cantidad_articulos,
                    },
                )

            if User.objects.filter(username__iexact=username_input).exists():
                _, cantidad_articulos, _, _, _ = obtener_resumen_carrito(request)
                return render(
                    request,
                    "usuario.html",
                    {
                        "action": "registro",
                        "next": next_url,
                        "error": "Ese nombre de usuario ya está registrado.",
                        "cantidad_articulos": cantidad_articulos,
                    },
                )

            email = username_input if "@" in username_input else ""

            if email and User.objects.filter(email__iexact=email).exists():
                _, cantidad_articulos, _, _, _ = obtener_resumen_carrito(request)
                return render(
                    request,
                    "usuario.html",
                    {
                        "action": "registro",
                        "next": next_url,
                        "error": "Ese correo electrónico ya está registrado.",
                        "cantidad_articulos": cantidad_articulos,
                    },
                )

            try:
                with transaction.atomic():
                    user = User.objects.create_user(
                        username=username_input,
                        email=email,
                        first_name=nombre,
                        password=password,
                    )

                    Perfil.objects.create(
                        user=user,
                        direccion=direccion,
                        codigo_postal=codigo_postal,
                        telefono=telefono,
                    )

                login(request, user)
                destino = next_url if next_url.startswith("/") else "inicio"
                return redirect(destino)

            except IntegrityError:
                _, cantidad_articulos, _, _, _ = obtener_resumen_carrito(request)
                return render(
                    request,
                    "usuario.html",
                    {
                        "action": "registro",
                        "next": next_url,
                        "error": "No se pudo completar el registro. Comprueba si el usuario ya existe.",
                        "cantidad_articulos": cantidad_articulos,
                    },
                )

    _, cantidad_articulos, _, _, _ = obtener_resumen_carrito(request)
    return render(
        request,
        "usuario.html",
        {
            "action": action,
            "next": next_url,
            "cantidad_articulos": cantidad_articulos,
        },
    )


@login_required
def editar_usuario(request):
    if request.method == "POST":
        user = request.user

        nombre = request.POST.get("first_name", "").strip()
        direccion = request.POST.get("direccion", "").strip()
        codigo_postal = request.POST.get("codigo_postal", "").strip()
        telefono = request.POST.get("telefono", "").strip()

        if not all([nombre, direccion, codigo_postal, telefono]):
            return redirect("usuario")

        with transaction.atomic():
            user.first_name = nombre
            user.save(update_fields=["first_name"])

            Perfil.objects.update_or_create(
                user=user,
                defaults={
                    "direccion": direccion,
                    "codigo_postal": codigo_postal,
                    "telefono": telefono,
                },
            )

        return redirect("usuario")

    return redirect("inicio")


@login_required
def eliminar_usuario(request):
    if request.method == "POST":
        user = request.user
        logout(request)
        user.delete()
        return redirect("inicio")

    return redirect("inicio")


def cerrar_sesion(request):
    if request.method == "POST":
        logout(request)

    return redirect("inicio")