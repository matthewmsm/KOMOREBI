from django.test import TestCase
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from core.models import Item, Wallet, Transaction, Profile, Preferences

User = get_user_model()
BASE = '/api/v1/'

# (метод, адрес, тело запроса, ожидаемый код, ключи, которые должны быть в ответе)
ENDPOINTS = [
    ('post', 'auth/register/', {'username': 'masha', 'password': 'secret123'}, 201, ['token', 'user']),
    ('post', 'auth/login/', {'username': 'masha', 'password': 'secret123'}, 200, ['token']),
    ('get', 'me/', None, 200, ['id', 'username', 'garden_level', 'balance']),
    ('get', 'tasks/', None, 200, ['id', 'title', 'status', 'difficulty', 'steps']),
    ('post', 'tasks/', {'title': 'Тест'}, 201, ['id', 'title', 'status', 'steps']),
    ('post', 'tasks/bulk/', {'tasks': []}, 201, ['id', 'title', 'steps']),
    ('get', 'tasks/12/', None, 200, ['id', 'title', 'steps']),
    ('patch', 'tasks/12/', {'title': 'Новое'}, 200, ['id', 'title']),
    ('delete', 'tasks/12/', None, 204, None),
    ('post', 'tasks/12/start/', None, 200, ['id', 'status', 'started_at']),
    ('post', 'tasks/12/complete/', None, 200, ['task', 'reward', 'balance']),
    ('post', 'ai/parse/', {'text': 'завтра лаба'}, 200, ['tasks', 'assumptions', 'message']),
    ('post', 'ai/first-step/', {'task_id': 12, 'reason': 'too_hard'}, 200, ['step', 'message', 'saved']),
    ('post', 'sessions/', {'duration_min': 15, 'energy': 'normal'}, 201, ['id', 'duration_min', 'energy']),
    ('post', 'sessions/5/finish/', {'helped': True}, 200, ['session', 'reward', 'balance']),
    ('get', 'wallet/', None, 200, ['balance', 'earned_today']),
    ('get', 'wallet/transactions/', None, 200, ['id', 'amount', 'reason']),
    ('get', 'items/', None, 200, ['id', 'key', 'name', 'price', 'owned_count']),
    ('get', 'garden/', None, 200, ['level', 'grid', 'items', 'next_level']),
    ('post', 'garden/items/', {'item_id': 1, 'x': 4, 'y': 6}, 201, ['garden_item', 'balance']),
    ('get', 'preferences/', None, 200, ['reminders_enabled', 'adaptation_enabled', 'preferred_session_min']),
    ('patch', 'preferences/', {'reminders_enabled': False}, 200, ['reminders_enabled']),
    ('post', 'visit/', None, 200, ['welcome_back', 'reward', 'balance']),
]


class StubApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        
        # Создаем пользователя (наш код _get_user подхватит его)
        self.user = User.objects.create_user(username='masha', password='secret123')
        
        # Убеждаемся, что профиль, кошелек и настройки созданы
        Profile.objects.get_or_create(user=self.user)
        wallet, _ = Wallet.objects.get_or_create(user=self.user)
        wallet.balance = 100
        wallet.save()
        Preferences.objects.get_or_create(user=self.user)

        # Создаем предметы:
        # id=1 для успешной покупки
        self.item = Item.objects.create(id=1, key='clover', name='Росток', price=5, sprite='plant_clover.png', growth_days=0, min_garden_level=1)
        # id=999 для теста нехватки семечек (цена огромная)
        self.expensive_item = Item.objects.create(id=999, key='expensive', name='Дорогой', price=9999, sprite='expensive.png', growth_days=0, min_garden_level=1)

        # Создаем транзакцию, чтобы список wallet/transactions/ не был пустым
        Transaction.objects.create(user=self.user, amount=10, reason='task_done', balance_after=10)

    def test_every_endpoint_answers_in_contract_format(self):
        for method, path, body, expected_status, keys in ENDPOINTS:
            with self.subTest(endpoint=f'{method.upper()} {path}'):
                request = getattr(self.client, method)
                response = request(BASE + path, body, format='json') if body else request(BASE + path)
                self.assertEqual(response.status_code, expected_status)
                if keys:
                    data = response.json()
                    item = data[0] if isinstance(data, list) else data
                    for key in keys:
                        self.assertIn(key, item)

    def test_ai_parse_requires_text(self):
        response = self.client.post(BASE + 'ai/parse/', {'text': '  '}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('text', response.json())

    def test_ai_parse_error_mode(self):
        response = self.client.post(BASE + 'ai/parse/', {'text': 'error'}, format='json')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()['code'], 'ai_unavailable')

    def test_not_enough_seeds_mode(self):
        response = self.client.post(BASE + 'garden/items/', {'item_id': 999, 'x': 0, 'y': 0}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['code'], 'not_enough_seeds')

    def test_cors_allows_the_frontend(self):
        response = self.client.get(BASE + 'tasks/', HTTP_ORIGIN='http://localhost:5173')
        self.assertEqual(response.headers.get('Access-Control-Allow-Origin'), 'http://localhost:5173')

    def test_cors_blocks_other_sites(self):
        response = self.client.get(BASE + 'tasks/', HTTP_ORIGIN='http://evil.example')
        self.assertIsNone(response.headers.get('Access-Control-Allow-Origin'))