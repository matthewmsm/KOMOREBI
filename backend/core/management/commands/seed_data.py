from django.core.management.base import BaseCommand
from core.models import GardenLevel, Item, RewardRule

class Command(BaseCommand):
    help = 'Заполняет справочники уровней сада, предметов и правил наград по финальной таблице'

    def handle(self, *args, **options):
        # Таблица 3. Уровни сада: (level, min_days, min_items)
        levels = [
            (1, 0, 0),
            (2, 3, 3),
            (3, 7, 5),
            (4, 14, 8),
        ]
        for level, min_days, min_items in levels:
            GardenLevel.objects.update_or_create(
                level=level,
                defaults={
                    'min_days': min_days,
                    'min_items': min_items,
                },
            )

        # Таблица 2. Предметы: (key, name, price, sprite, growth_days, min_garden_level)
        items = [
            ('clover', 'Росток клевера', 2, 'plant_clover.png', 0, 1),
            ('flowers', 'Полевые ромашки', 8, 'plant_flowers.png', 2, 1),
            ('garlands', 'Гирлянды и садовые камушки', 8, 'decor_garlands.png', 0, 1),
            ('pollen', 'Удобрение «Солнечная пыльца»', 10, 'item_pollen.png', 0, 2),
            ('dew', 'Эликсир «Утренняя роса»', 12, 'item_dew.png', 0, 2),
            ('bench', 'Деревянная скамейка', 15, 'decor_bench.png', 0, 2),
            ('sakura', 'Сезонные цветы (Сакура)', 15, 'plant_sakura.png', 0, 2),
            ('blueberry', 'Куст черники', 25, 'plant_blueberry.png', 4, 3),
            ('tree', 'Элитное дерево Коморэби', 60, 'plant_tree.png', 7, 3),
        ]
        for key, name, price, sprite, growth_days, min_garden_level in items:
            Item.objects.update_or_create(
                key=key,
                defaults={
                    'name': name,
                    'price': price,
                    'sprite': sprite,
                    'growth_days': growth_days,
                    'min_garden_level': min_garden_level,
                },
            )

        # Таблица 1. Награды: (action, difficulty, amount, daily_limit)
        rules = [
            ('daily_checkin', None, 1, 1),
            ('ai_brain_dump', None, 1, 1),
            ('step_done', 'easy', 1, 8),
            ('task_done', 'easy', 2, None),
            ('task_done_decay', 'easy', 1, 7),
            ('task_done_limit', 'easy', 0, None),
            ('task_done', 'medium', 5, None),
            ('task_done', 'hard', 8, 3),
            ('session_done', None, 6, 4),
            ('evening_water', None, 2, 1),
            ('return_bonus', None, 5, 1),
        ]
        for action, difficulty, amount, daily_limit in rules:
            RewardRule.objects.update_or_create(
                action=action,
                difficulty=difficulty,
                defaults={
                    'amount': amount,
                    'daily_limit': daily_limit,
                },
            )

        self.stdout.write(self.style.SUCCESS('Справочники успешно обновлены по таблице'))