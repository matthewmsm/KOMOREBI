from django.conf import settings
from django.db import models

class GardenLevel(models.Model):
    level = models.PositiveSmallIntegerField(primary_key=True)
    min_days = models.PositiveIntegerField(default=0, help_text='Минимум дней с регистрации')
    min_items = models.PositiveIntegerField(default=0, help_text='Сколько предметов нужно в саду')
    reward_amount = models.IntegerField(default=0, help_text='Семечки за повышение')

    def __str__(self):
        return f'Уровень {self.level}'

class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    garden_level = models.PositiveSmallIntegerField(default=1)
    registered_at = models.DateTimeField(auto_now_add=True)
    last_visit_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'Профиль {self.user}'

class Task(models.Model):
    class Status(models.TextChoices):
        TODO = 'todo', 'Нужно сделать'
        IN_PROGRESS = 'in_progress', 'В процессе'
        DONE = 'done', 'Готово'
        POSTPONED = 'postponed', 'Отложено'

    class Difficulty(models.TextChoices):
        EASY = 'easy', 'Лёгкое'
        MEDIUM = 'medium', 'Среднее'
        HARD = 'hard', 'Сложное'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='tasks')
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.CASCADE, related_name='steps')
    title = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.TODO)
    source = models.CharField(max_length=20, default='manual', help_text='llm, manual')
    difficulty_ai = models.CharField(max_length=10, choices=Difficulty.choices, null=True, blank=True)
    difficulty = models.CharField(max_length=10, choices=Difficulty.choices, null=True, blank=True)
    estimate_min = models.PositiveIntegerField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    plan_date = models.DateField(null=True, blank=True)
    order_index = models.IntegerField(default=0, help_text='при равенстве сортировать по created_at')
    stuck_count = models.IntegerField(default=0, help_text='сколько раз нажали «Мне трудно начать»')
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.title

class FocusSession(models.Model):
    class Energy(models.TextChoices):
        LOW = 'low', 'Мало сил'
        NORMAL = 'normal', 'Обычно'
        HIGH = 'high', 'Много сил'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sessions')
    task = models.ForeignKey(Task, null=True, blank=True, on_delete=models.SET_NULL, related_name='sessions')
    duration_min = models.PositiveIntegerField()
    energy = models.CharField(max_length=10, choices=Energy.choices, default=Energy.NORMAL)
    helped = models.BooleanField(null=True, blank=True)
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

class Wallet(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='wallet')
    balance = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f'{self.user}: {self.balance}'

class Transaction(models.Model):
    class Reason(models.TextChoices):
        STEP_DONE = 'step_done', 'Шаг выполнен'
        TASK_DONE = 'task_done', 'Задача выполнена'
        SESSION_DONE = 'session_done', 'Сессия закончена'
        RETURN_BONUS = 'return_bonus', 'Возвращение'
        PURCHASE = 'purchase', 'Покупка'
        LEVEL_UP = 'level_up', 'Повышение уровня'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='transactions')
    amount = models.IntegerField(help_text='Плюс: заработал, минус: потратил')
    balance_after = models.IntegerField(help_text='баланс после операции')
    reason = models.CharField(max_length=20, choices=Reason.choices)
    task = models.ForeignKey(Task, null=True, blank=True, on_delete=models.SET_NULL, related_name='transactions')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']

class RewardRule(models.Model):
    action = models.CharField(max_length=20, choices=Transaction.Reason.choices)
    difficulty = models.CharField(max_length=10, choices=Task.Difficulty.choices, null=True, blank=True)
    amount = models.PositiveIntegerField()
    daily_limit = models.PositiveIntegerField(null=True, blank=True, help_text='Сколько раз в день платим. Пусто: без лимита')
    active = models.BooleanField(default=True)

    def __str__(self):
        difficulty = self.difficulty or 'любая'
        return f'{self.action} / {difficulty}: {self.amount}'

class Item(models.Model):
    key = models.SlugField(max_length=50, unique=True, help_text='Имя предмета в игре, например sprout')
    name = models.CharField(max_length=100)
    price = models.PositiveIntegerField(default=0)
    category = models.CharField(max_length=50, null=True, blank=True)
    sprite = models.CharField(max_length=100, blank=True, help_text='Имя файла картинки')
    growth_days = models.PositiveIntegerField(default=0, help_text='За сколько дней вырастает. 0: сразу')
    min_garden_level = models.PositiveSmallIntegerField(default=1)

    def __str__(self):
        return self.name

class UserItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='garden_items')
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name='placed')
    x = models.PositiveSmallIntegerField()
    y = models.PositiveSmallIntegerField()
    planted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'x', 'y'], name='unique_cell_per_user'),
        ]

class Preferences(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='preferences')
    reminders_enabled = models.BooleanField(default=True)
    adaptation_enabled = models.BooleanField(default=True)
    preferred_session_min = models.PositiveSmallIntegerField(default=15)