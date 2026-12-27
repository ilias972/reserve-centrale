"""Vérification M7 en lecture seule ; aucune correction automatique."""

from django.core.management.base import BaseCommand
from django.db import connection, transaction

from apps.purchasing.models import OrderLine, PurchaseOrder


class Command(BaseCommand):
    help = "Check the quantities of the supplier orders, without changing any data."

    def handle(self, *args, **options):
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            count = 0
            for identifier in (
                PurchaseOrder.objects.order_by("pk").values_list("pk", flat=True).iterator()
            ):
                cursor.execute("SELECT public.reserve_m7_assert_order(%s)", [identifier])
                count += 1
            lines = OrderLine.objects.count()
        self.stdout.write(
            f"Consistent supplier orders: {count} order(s), {lines} line(s). Qf=F+A+W. No data was changed."
        )
