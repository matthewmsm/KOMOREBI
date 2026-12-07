from django.core.management.base import BaseCommand

from core.models import GardenLevel, Item, RewardRule

class Command(BaseCommand):
    help = 'Заполняет справочники: уровни сада, предметы, правила наград'

    def handle(self, *args, **options):
        # --- ТАБЛИЦА 3. Уровни сада ---
        # (уровень, минимум дней, минимум предметов)
        levels = [
            (1, 0, 0),
            (2, 3, 3),
            (3, 7, 5),
            (4, 14, 8),
        ]
        for level, min_days, min_items in levels:
            GardenLevel.objects.update_or_create(
                level=level,
                defaults={'min_days': min_days, 'min_items': min_items},
            )

        # --- ТАБЛИЦА 2. Предметы ---
        # (key, название, цена, файл картинки, дней роста, минимальный уровень сада)
        items = [
            ('clover', 'Росток клевера', 2, 'plant_clover.png', 0, 1),
            ('flowers', 'Полевые ромашки', 8, 'plant_flowers.png', 2, 1),
            ('gardens', 'Гирлянды и садовые камушки', 8, 'decor_gardens.png', 0, 1),
            ('pollen', 'Удобрение «Солнечная пыльца»', 10, 'item_pollen.png', 0, 2),
            ('dew', 'Эликсир «Утренняя роса»', 12, 'item_dew.png', 0, 2),
            ('bench', 'Деревянная скамейка', 15, 'decor_bench.png', 0, 2),
            ('sakura', 'Сезонные цветы (Сакура)', 15, 'plant_sakura.png', 0, 2),
            ('blueberry', 'Куст черники', 25, 'plant_blueberry.png', 4, 3),
            ('tree', 'Элитное дерево Коморэби', 60, 'plant_tree.png', 7, 3),
        ]
        for key, name, price, sprite, growth_days, min_level in items:
            Item.objects.update_or_create(
                key=key,
                defaults={
                    'name': name,
                    'price': price,
                    'sprite': sprite,
                    'growth_days': growth_days,
                    'min_garden_level': min_level,
                },
            )

        # --- ТАБЛИЦА 1. Награды ---
        # (действие, сложность, награда, лимит в день)
        rules = [
            ('step_done', 'easy', 1, 8),
            ('task_done', 'easy', 2, None), # У Арины лимит для легких пустой
            ('task_done', 'medium', 5, 5),
            ('task_done', 'hard', 8, 3),
            ('session_done', None, 6, 4),
            ('return_bonus', None, 5, 1),
        ]
        for action, difficulty, amount, daily_limit in rules:
            RewardRule.objects.update_or_create(
                action=action,
                difficulty=difficulty,
                defaults={'amount': amount, 'daily_limit': daily_limit},
            )

        self.stdout.write(self.style.SUCCESS('Справочники заполнены по данным Арины'))