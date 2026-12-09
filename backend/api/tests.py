from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from core.models import Item, Task, Wallet
from .llm_client import LLMBadResponseError, LLMUnavailableError, parse_free_text
from .rewards import calc_decay_multiplier, effective_difficulty

User = get_user_model()


class LLMClientTests(TestCase):
    def test_mock_parse_returns_tasks_and_steps(self):
        result = parse_free_text('завтра лаба по питону, купить хлеб')
        self.assertEqual(len(result['tasks']), 2)
        self.assertEqual(result['tasks'][0]['difficulty_ai'], 'medium')
        self.assertTrue(len(result['tasks'][0]['steps']) >= 1)
        self.assertEqual(result['tasks'][1]['difficulty_ai'], 'easy')

    def test_error_keyword_raises_unavailable(self):
        with self.assertRaises(LLMUnavailableError):
            parse_free_text('error')

    def test_bad_json_keyword_raises_bad_response(self):
        with self.assertRaises(LLMBadResponseError):
            parse_free_text('bad_json')


class RewardsLogicTests(TestCase):
    def test_decay_multiplier_schedule(self):
        self.assertEqual(calc_decay_multiplier(0, 'medium'), 1.0)
        self.assertEqual(calc_decay_multiplier(1, 'medium'), 1.0)
        self.assertEqual(calc_decay_multiplier(2, 'medium'), 0.5)
        self.assertEqual(calc_decay_multiplier(5, 'medium'), 0.0)
        self.assertEqual(calc_decay_multiplier(8, 'easy'), 0.5)
        self.assertEqual(calc_decay_multiplier(9, 'easy'), 0.0)

    def test_effective_difficulty_downgrades_fast_hard_task(self):
        user = User.objects.create_user(username='tester', password='secret123')
        now = timezone.now()
        fast_task = Task.objects.create(
            user=user,
            title='Сложная задача',
            difficulty=Task.Difficulty.HARD,
            difficulty_ai=Task.Difficulty.HARD,
            started_at=now - timedelta(seconds=30),
        )
        self.assertEqual(effective_difficulty(fast_task, now=now), 'easy')

        slow_task = Task.objects.create(
            user=user,
            title='Долгая сложная задача',
            difficulty=Task.Difficulty.HARD,
            difficulty_ai=Task.Difficulty.HARD,
            started_at=now - timedelta(seconds=700),
        )
        self.assertEqual(effective_difficulty(slow_task, now=now), 'hard')


class LiveApiFlowTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='demo_user', password='secret123')
        Wallet.objects.get_or_create(user=self.user, defaults={'balance': 20})
        self.item = Item.objects.create(
            key='clover',
            name='Росток клевера',
            price=2,
            growth_days=0,
            min_garden_level=1,
        )

    def test_ai_error_codes_and_full_task_to_garden_flow(self):
        res_err = self.client.post('/api/v1/ai/parse/', {'text': 'error'}, format='json')
        self.assertEqual(res_err.status_code, 503)
        self.assertEqual(res_err.data.get('code'), 'ai_unavailable')

        res_bad = self.client.post('/api/v1/ai/parse/', {'text': 'bad_json'}, format='json')
        self.assertEqual(res_bad.status_code, 503)
        self.assertEqual(res_bad.data.get('code'), 'ai_bad_response')

        res_parse = self.client.post(
            '/api/v1/ai/parse/',
            {'text': 'полить цветы, прочитать главу'},
            format='json',
        )
        self.assertEqual(res_parse.status_code, 200)

        res_bulk = self.client.post(
            '/api/v1/tasks/bulk/',
            {'tasks': res_parse.data['tasks']},
            format='json',
        )
        self.assertEqual(res_bulk.status_code, 201)
        task_id = res_bulk.data[0]['id']

        self.assertEqual(self.client.post(f'/api/v1/tasks/{task_id}/start/').status_code, 200)
        res_comp = self.client.post(f'/api/v1/tasks/{task_id}/complete/')
        self.assertEqual(res_comp.status_code, 200)
        self.assertEqual(res_comp.data['reward']['amount'], 2)

        res_buy = self.client.post(
            '/api/v1/garden/items/',
            {'item_id': self.item.id, 'x': 2, 'y': 3},
            format='json',
        )
        self.assertEqual(res_buy.status_code, 201)
        self.assertEqual(res_buy.data['garden_item']['item'], 'clover')