from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Item, Task, UserItem

User = get_user_model()

class ModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('masha', password='secret123')

    def test_new_user_gets_profile_wallet_and_preferences(self):
        self.assertEqual(self.user.wallet.balance, 0)
        self.assertEqual(self.user.profile.garden_level, 1)
        self.assertTrue(self.user.preferences.reminders_enabled)

    def test_wallet_balance_cannot_be_negative(self):
        wallet = self.user.wallet
        wallet.balance = -1
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                wallet.save()

    def test_one_item_per_cell(self):
        item = Item.objects.create(key='sprout', name='Росток', price=5)
        UserItem.objects.create(user=self.user, item=item, x=1, y=1)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                UserItem.objects.create(user=self.user, item=item, x=1, y=1)

    def test_steps_are_tasks_with_parent(self):
        task = Task.objects.create(user=self.user, title='Лабораторная')
        Task.objects.create(user=self.user, parent=task, title='Открыть редактор кода')
        self.assertEqual(task.steps.count(), 1)