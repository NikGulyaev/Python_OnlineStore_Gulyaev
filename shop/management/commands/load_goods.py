import json

from django.core.management.base import BaseCommand

from shop.models import Category, Product, StockBalance


class Command(BaseCommand):
    help = "Загружает товары и остатки из JSON-файла"

    def add_arguments(self, parser):
        parser.add_argument("json_file", type=str)

    def handle(self, *args, **options):
        with open(options["json_file"], "r", encoding="utf-8") as f:
            data = json.load(f)

        created = 0
        for item in data:
            category, _ = Category.objects.get_or_create(name=item["category"])
            product, product_created = Product.objects.get_or_create(
                name=item["name"],
                defaults={
                    "description": item["description"],
                    "price": item["price"],
                    "category": category,
                    "stock_quantity": item["quantity"],
                },
            )
            StockBalance.objects.update_or_create(
                product=product,
                defaults={"quantity": item["quantity"]},
            )
            if product_created:
                created += 1

        self.stdout.write(
            self.style.SUCCESS(f"Загружено: {created} новых товаров, остатки обновлены.")
        )
