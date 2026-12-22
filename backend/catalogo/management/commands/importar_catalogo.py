"""Importa motos o llantas desde un CSV. Por defecto solo revisa; con --guardar guarda si no hay errores.

Plantillas: docs/plantillas/motos.csv y docs/plantillas/llantas.csv (UTF-8, con coma o punto y coma).
"""

from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from catalogo.importador import TIPOS, importar


class Command(BaseCommand):
    help = __doc__

    def add_arguments(self, parser):
        parser.add_argument("tipo", choices=TIPOS)
        parser.add_argument("archivo", type=Path)
        parser.add_argument("--guardar", action="store_true", help="Guarda los cambios si el archivo no tiene errores.")

    def handle(self, tipo, archivo, guardar, **options):
        try:
            contenido = archivo.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as error:
            raise CommandError(f"No se pudo leer {archivo}: {error}. Guárdalo como CSV UTF-8.")
        informe = importar(tipo, contenido, guardar)
        for fila, mensaje in informe.errores:
            self.stderr.write(f"Fila {fila}: {mensaje}")
        if not informe.ok:
            raise CommandError(informe.resumen())
        self.stdout.write(self.style.SUCCESS(informe.resumen()))
        if not guardar:
            self.stdout.write("Para guardar, repite el comando con --guardar.")
