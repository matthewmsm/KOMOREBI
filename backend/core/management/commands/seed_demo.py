from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from core.models import Item, Task, UserItem

User = get_user_model()

class Command(BaseCommand):
    help = 'Создаёт демо-пользователя и стартовые данные для защиты MVP'

    def handle(self, *args, **options):
        user, created = User.objects.get_or_create(username='demo_student')
        if created:
            user.set_password('komorebi123')
            user.save()

        wallet = user.wallet
        wallet.balance = 22
        wallet.save(update_fields=['balance'])

        starter_item = Item.objects.filter(key='clover').first() or Item.objects.first()
        if starter_item and not UserItem.objects.filter(user=user).exists():
            UserItem.objects.create(user=user, item=starter_item, x=2, y=3)
            UserItem.objects.create(user=user, item=starter_item, x=5, y=5)

        if not Task.objects.filter(user=user).exists():
            lab = Task.objects.create(
                user=user,
                title='Сделать лабораторную по программированию',
                difficulty_ai='medium',
                difficulty='medium',
                estimate_min=90,
            )
            Task.objects.create(
                user=user,
                parent=lab,
                title='Открой редактор кода. Пока больше ничего не нужно.',
                difficulty='easy',
                estimate_min=2,
            )
            Task.objects.create(
                user=user,
                parent=lab,
                title='Прочитай условие задачи',
                difficulty='easy',
                estimate_min=5,
            )
            Task.objects.create(
                user=user,
                title='Ответить подруге',
                difficulty_ai='easy',
                difficulty='easy',
                estimate_min=5,
            )

        self.stdout.write(self.style.SUCCESS('Демо-данные для защиты готовы'))