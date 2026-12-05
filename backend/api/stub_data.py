# Данные-заглушки. Формат совпадает с docs/api.md.
# Когда у эндпоинта появится настоящая логика, его данные отсюда можно удалить.

TOKEN = '9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b'

AUTH_REGISTER = {'token': TOKEN, 'user': {'id': 1, 'username': 'masha'}}
AUTH_LOGIN = {'token': TOKEN}
ME = {'id': 1, 'username': 'masha', 'garden_level': 1, 'balance': 22}

# ---------- Задачи ----------

STEP_OPEN_EDITOR = {
    'id': 13,
    'parent': 12,
    'title': 'Открой редактор кода. Пока больше ничего не нужно.',
    'status': 'todo',
    'difficulty': 'easy',
    'estimate_min': 2,
    'due_date': None,
    'started_at': None,
    'completed_at': None,
}

STEP_READ = {
    'id': 14,
    'parent': 12,
    'title': 'Прочитай условие',
    'status': 'todo',
    'difficulty': 'easy',
    'estimate_min': 5,
    'due_date': None,
    'started_at': None,
    'completed_at': None,
}

TASK = {
    'id': 12,
    'parent': None,
    'title': 'Сделать лабораторную по программированию',
    'status': 'todo',
    'difficulty_ai': 'medium',
    'difficulty': 'medium',
    'estimate_min': 90,
    'due_date': '2026-11-10',
    'created_at': '2026-11-08T10:00:00Z',
    'started_at': None,
    'completed_at': None,
    'steps': [STEP_OPEN_EDITOR, STEP_READ],
}

TASK_STARTED = {**TASK, 'status': 'in_progress', 'started_at': '2026-11-08T14:00:00Z'}

TASK_DONE = {
    **TASK,
    'status': 'done',
    'started_at': '2026-11-08T14:00:00Z',
    'completed_at': '2026-11-08T15:20:00Z',
}

TASK_COMPLETED = {
    'task': TASK_DONE,
    'reward': {'amount': 5, 'reason': 'task_done', 'message': 'Готово! +5 семечек', 'limited': False},
    'balance': 27,
}

# ---------- ИИ ----------

AI_PARSE = {
    'tasks': [
        {
            'title': 'Сделать лабораторную',
            'difficulty_ai': 'medium',
            'estimate_min': 90,
            'due_date': '2026-11-09',
            'steps': [{'title': 'Открой редактор кода'}, {'title': 'Прочитай условие'}],
        },
        {
            'title': 'Купить продукты',
            'difficulty_ai': 'easy',
            'estimate_min': 30,
            'due_date': '2026-11-09',
            'steps': [],
        },
    ],
    'assumptions': ['Оценка времени примерная.', 'Срок «завтра» понят как 2026-11-09.'],
    'message': 'Вижу три дела. Предлагаю начать с самого короткого.',
}

AI_FIRST_STEP = {
    'step': {'title': 'Открой редактор кода. Пока больше ничего не нужно.', 'estimate_min': 2},
    'message': 'Давай начнём с самого маленького.',
    'saved': False,
}

# ---------- Сессии таймера ----------

SESSION = {
    'id': 5,
    'task': 12,
    'duration_min': 15,
    'energy': 'normal',
    'started_at': '2026-11-08T15:00:00Z',
    'finished_at': None,
    'helped': None,
}

SESSION_FINISHED = {
    'session': {**SESSION, 'finished_at': '2026-11-08T15:15:00Z', 'helped': True},
    'reward': {'amount': 3, 'reason': 'session_done', 'message': 'Сессия закончена! +3 семечка', 'limited': False},
    'balance': 30,
}

# ---------- Кошелёк ----------

WALLET = {'balance': 30, 'earned_today': 12}

TRANSACTIONS = [
    {'id': 41, 'amount': 3, 'reason': 'session_done', 'task': 12, 'created_at': '2026-11-08T15:15:00Z'},
    {'id': 40, 'amount': -5, 'reason': 'purchase', 'task': None, 'created_at': '2026-11-08T14:00:00Z'},
]

# ---------- Сад ----------

ITEMS = [
    {'id': 1, 'key': 'sprout', 'name': 'Росток', 'price': 5, 'growth_days': 0, 'min_garden_level': 1, 'owned_count': 2},
    {'id': 2, 'key': 'flowers', 'name': 'Цветы', 'price': 10, 'growth_days': 1, 'min_garden_level': 1, 'owned_count': 0},
    {'id': 3, 'key': 'bench', 'name': 'Скамейка', 'price': 15, 'growth_days': 0, 'min_garden_level': 1, 'owned_count': 0},
    {'id': 4, 'key': 'blueberry', 'name': 'Куст черники', 'price': 25, 'growth_days': 3, 'min_garden_level': 2, 'owned_count': 0},
    {'id': 5, 'key': 'tree', 'name': 'Дерево', 'price': 40, 'growth_days': 7, 'min_garden_level': 2, 'owned_count': 0},
]

GARDEN = {
    'level': 1,
    'grid': {'cols': 10, 'rows': 10},
    'items': [
        {'id': 7, 'item': 'sprout', 'x': 2, 'y': 3, 'stage': 2,
         'planted_at': '2026-11-05T09:00:00Z', 'ready_at': '2026-11-05T09:00:00Z'},
        {'id': 8, 'item': 'sprout', 'x': 5, 'y': 5, 'stage': 2,
         'planted_at': '2026-11-06T09:00:00Z', 'ready_at': '2026-11-06T09:00:00Z'},
    ],
    'next_level': {'level': 2, 'min_days': 3, 'days_left': 2, 'min_items': 3, 'items_left': 1},
}

GARDEN_ITEM_CREATED = {
    'garden_item': {'id': 9, 'item': 'sprout', 'x': 4, 'y': 6, 'stage': 2},
    'balance': 25,
}

# ---------- Настройки и возвращение ----------

PREFERENCES = {'reminders_enabled': True, 'adaptation_enabled': True, 'preferred_session_min': 15}

VISIT_WELCOME_BACK = {
    'welcome_back': True,
    'days_away': 5,
    'reward': {'amount': 5, 'reason': 'return_bonus',
               'message': 'Рады тебя видеть! Выберем одну вещь на сегодня?', 'limited': False},
    'balance': 35,
}
