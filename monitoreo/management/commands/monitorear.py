import time
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from monitoreo import servicios
from monitoreo.models import Chequeo


class Command(BaseCommand):
    help = "Comprueba los sitios cada tanto y borra el historial viejo. Con --una-vez hace una sola ronda."

    def add_arguments(self, parser):
        parser.add_argument("--una-vez", action="store_true")
        parser.add_argument("--pausa", type=int, default=15, help="Segundos entre rondas.")
        parser.add_argument("--retencion-dias", type=int, default=90)

    def handle(self, *args, una_vez, pausa, retencion_dias, **options):
        while True:
            ahora = timezone.now()
            comprobados = servicios.ejecutar_ronda(ahora)
            borrados, _ = Chequeo.objects.filter(momento__lt=ahora - timedelta(days=retencion_dias)).delete()
            self.stdout.write(f"{ahora:%H:%M:%S} comprobados: {comprobados}, borrados: {borrados}")
            if una_vez:
                return
            try:
                time.sleep(pausa)
            except KeyboardInterrupt:
                return
