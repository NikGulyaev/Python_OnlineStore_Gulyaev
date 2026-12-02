import json

from django.core.management.base import BaseCommand

from shop.models import StockBalance


class Command(BaseCommand):
    help = "Выгружает остатки товаров на складе в JSON-файл"

    def add_arguments(self, parser):
        parser.add_argument("json_file", type=str)

    def handle(self, *args, **options):
        data = []
        for balance in StockBalance.objects.select_related("product"):
            data.append(
                {
                    "product": balance.product.name,
                    "category": balance.product.category.name,
                    "quantity": balance.quantity,
                }
            )

        with open(options["json_file"], "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        self.stdout.write(
            self.style.SUCCESS(f'Выгружено {len(data)} позиций в файл {options["json_file"]}')
        )
