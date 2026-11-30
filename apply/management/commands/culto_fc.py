from decimal import Decimal
from django.core.management.base import BaseCommand
from apply.models import Producto  # <-- Cambia 'tu_app' por el nombre real de tu app


CATALOGO_FUTBOL = [
    {
        "marca": "Adidas",
        "nombre": "Jersey adidas Club América 26/27 Local",
        "precio": Decimal("1899.00"),
        "descripcion": "Jersey oficial local Club América temporada 26/27 con tejido transpirable.",
    },
    {
        "marca": "Adidas",
        "nombre": "Jersey adidas Club América 26/27 110 Aniversario",
        "precio": Decimal("3199.00"),
        "descripcion": "Jersey edición aniversario para hombres con detalles clásicos.",
    },
    {
        "marca": "Nike",
        "nombre": "Jersey Nike Chivas Tercero 26/27 Match",
        "precio": Decimal("2999.00"),
        "descripcion": "Jersey tercer uniforme Chivas versión Match de alto rendimiento.",
    },
    {
        "marca": "Nike",
        "nombre": "Jersey Nike FC Barcelona Visita 26/27 Match",
        "precio": Decimal("2999.00"),
        "descripcion": "Jersey de visita FC Barcelona temporada 26/27 para hombre.",
    },
    {
        "marca": "Adidas",
        "nombre": "Jersey adidas Selección de Alemania Tercero 26",
        "precio": Decimal("1999.00"),
        "descripcion": "Jersey tercero de la Selección de Alemania para hombre.",
    },
    {
        "marca": "Nike",
        "nombre": "Tenis de Fútbol Nike Mercurial Superfly 11 Elite FG",
        "precio": Decimal("7599.00"),
        "descripcion": "Calzado de fútbol Nike Mercurial Superfly 11 Elite suela FG para pasto natural.",
    },
]


class Command(BaseCommand):
    help = "Carga o actualiza el catálogo inicial de Culto Fútbol 5F"

    def handle(self, *args, **options):
        creados = 0
        actualizados = 0

        for data in CATALOGO_FUTBOL:
            _, created = Producto.objects.update_or_create(
                nombre=data["nombre"],
                defaults={
                    "marca": data["marca"],
                    "precio": data["precio"],
                    "descripcion": data["descripcion"],
                },
            )
            if created:
                creados += 1
            else:
                actualizados += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Listo: {creados} creados, {actualizados} actualizados. Total en catálogo: {Producto.objects.count()}"
            )
        )