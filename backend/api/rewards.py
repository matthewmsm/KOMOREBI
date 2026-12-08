import math
from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from core.models import RewardRule, Task, Transaction, Wallet

MIN_SECONDS = {
    'easy': 10,
    'medium': 180,
    'hard': 600,
}

FAST_COMPLETE_AS_EASY = True
SESSION_MIN_RATIO = 0.8
RETURN_MIN_DAYS = 3
RETURN_COOLDOWN_DAYS = 7

DECAY_FULL_COUNT = 2
DECAY_HALF_COUNT = 3

DEFAULT_AMOUNTS = {
    ('step_done', 'easy'): 1,
    ('task_done', 'easy'): 2,
    ('task_done', 'medium'): 5,
    ('task_done', 'hard'): 8,
    ('session_done', None): 6,
    ('return_bonus', None): 5,
}

DEFAULT_DAILY_LIMITS = {
    ('step_done', 'easy'): 8,
    ('task_done', 'hard'): 3,
    ('session_done', None): 4,
}

def effective_difficulty(task: Task, now=None) -> str:
    """
    Возвращает эффективную сложность задачи с учётом защиты от быстрого закрытия
    (пороговые секунды из таблицы параметров Арины).
    """
    now = now or timezone.now()
    diff = (task.difficulty or task.difficulty_ai or 'medium').lower()
    if diff not in MIN_SECONDS:
        diff = 'medium'

    if diff == 'easy':
        return 'easy'

    if not FAST_COMPLETE_AS_EASY:
        return diff

    if not task.started_at:
        return 'easy'

    elapsed_seconds = (now - task.started_at).total_seconds()
    if elapsed_seconds < MIN_SECONDS[diff]:
        return 'easy'

    return diff

def calc_decay_multiplier(completed_today_count: int, difficulty: str = 'medium') -> float:
    """
    Убывающая шкала наград за выполненные задачи за день:
    - первые DECAY_FULL_COUNT (0, 1) -> 1.0 (100%)
    - следующие DECAY_HALF_COUNT (2, 3, 4) -> 0.5 (50%), для easy — до 10-го дела (2..8 -> 0.5, 9+ -> 0.0)
    - далее -> 0.0 (0%)
    """
    if completed_today_count < DECAY_FULL_COUNT:
        return 1.0
    if difficulty == 'easy':
        if completed_today_count < 9:
            return 0.5
        return 0.0
    if completed_today_count < DECAY_FULL_COUNT + DECAY_HALF_COUNT:
        return 0.5
    return 0.0

def _get_rule_amount_and_limit(action: str, difficulty: str | None = None) -> tuple[int, int | None]:
    rule = None
    if difficulty:
        rule = RewardRule.objects.filter(
            action=action,
            difficulty=difficulty,
            active=True,
        ).first()
    if not rule:
        rule = RewardRule.objects.filter(
            action=action,
            difficulty__isnull=True,
            active=True,
        ).first()

    default_amount = DEFAULT_AMOUNTS.get(
        (action, difficulty),
        DEFAULT_AMOUNTS.get((action, None), 1),
    )
    default_limit = DEFAULT_DAILY_LIMITS.get(
        (action, difficulty),
        DEFAULT_DAILY_LIMITS.get((action, None), None),
    )

    if not rule:
        return default_amount, default_limit

    amount = int(rule.amount) if rule.amount is not None else default_amount
    daily_limit = int(rule.daily_limit) if rule.daily_limit is not None else default_limit
    return amount, daily_limit

@transaction.atomic
def grant_task_reward(user, task: Task) -> dict:
    now = timezone.now()
    today = now.date()

    is_step = task.parent_id is not None
    reason = Transaction.Reason.STEP_DONE if is_step else Transaction.Reason.TASK_DONE
    diff = 'easy' if is_step else effective_difficulty(task, now)

    base_amount, daily_limit = _get_rule_amount_and_limit(reason, diff)

    same_today = Transaction.objects.filter(
        user=user,
        reason=reason,
        created_at__date=today,
    ).count()

    if daily_limit is not None and same_today >= daily_limit:
        amount = 0
        limited = True
    elif not is_step:
        mult = calc_decay_multiplier(same_today, difficulty=diff)
        amount = int(math.floor(base_amount * mult))
        limited = mult == 0.0
    else:
        amount = int(base_amount)
        limited = False

    wallet, _ = Wallet.objects.select_for_update().get_or_create(user=user)
    if amount > 0:
        wallet.balance += amount
        wallet.save(update_fields=['balance'])
        Transaction.objects.create(
            user=user,
            amount=amount,
            balance_after=wallet.balance,
            reason=reason,
            task=task,
        )

    if limited:
        message = 'На сегодня за такие дела достаточно. Дело всё равно сделано'
    elif is_step:
        message = f'Маленький шаг сделан! +{amount} семечко'
    else:
        message = f'Готово! +{amount} семечек'

    return {
        'reward': {
            'amount': amount,
            'reason': reason,
            'message': message,
            'limited': limited,
        },
        'balance': wallet.balance,
    }

@transaction.atomic
def grant_session_reward(user, session, elapsed_seconds: float, planned_seconds: float) -> dict:
    now = timezone.now()
    today = now.date()
    reason = Transaction.Reason.SESSION_DONE
    base_amount, daily_limit = _get_rule_amount_and_limit(reason, None)

    same_today = Transaction.objects.filter(
        user=user,
        reason=reason,
        created_at__date=today,
    ).count()

    ratio = (elapsed_seconds / planned_seconds) if planned_seconds > 0 else 0.0
    enough_time = planned_seconds > 0 and ratio >= SESSION_MIN_RATIO

    if not enough_time:
        amount = 0
        limited = False
        message = 'Сессия завершена. Прогресс засчитан, но до порога начисления не хватило времени'
    elif daily_limit is not None and same_today >= daily_limit:
        amount = 0
        limited = True
        message = 'На сегодня за такие дела достаточно. Сессия засчитана'
    else:
        amount = int(base_amount)
        limited = False
        message = f'Сессия завершена! +{amount} семечек'

    wallet, _ = Wallet.objects.select_for_update().get_or_create(user=user)
    if amount > 0:
        wallet.balance += amount
        wallet.save(update_fields=['balance'])
        Transaction.objects.create(
            user=user,
            amount=amount,
            balance_after=wallet.balance,
            reason=reason,
            task=session.task,
        )

    return {
        'reward': {
            'amount': amount,
            'reason': reason,
            'message': message,
            'limited': limited,
        },
        'balance': wallet.balance,
    }

@transaction.atomic
def grant_return_reward(user, days_away: int) -> dict | None:
    if days_away < RETURN_MIN_DAYS:
        return None

    now = timezone.now()
    reason = Transaction.Reason.RETURN_BONUS
    cooldown_since = now - timedelta(days=RETURN_COOLDOWN_DAYS)

    recent_bonus = Transaction.objects.filter(
        user=user,
        reason=reason,
        created_at__gte=cooldown_since,
    ).exists()
    if recent_bonus:
        return None

    base_amount, _ = _get_rule_amount_and_limit(reason, None)
    amount = int(base_amount)

    wallet, _ = Wallet.objects.select_for_update().get_or_create(user=user)
    if amount > 0:
        wallet.balance += amount
        wallet.save(update_fields=['balance'])
        Transaction.objects.create(
            user=user,
            amount=amount,
            balance_after=wallet.balance,
            reason=reason,
            task=None,
        )

    return {
        'amount': amount,
        'reason': reason,
        'message': 'Рады тебя видеть! Выберем одну вещь на сегодня?',
        'limited': False,
    }

@transaction.atomic
def spend_seeds_for_purchase(user, price: int, task=None) -> tuple[bool, int]:
    wallet, _ = Wallet.objects.select_for_update().get_or_create(user=user)
    if price <= 0:
        return True, wallet.balance
    if wallet.balance < price:
        return False, wallet.balance

    wallet.balance -= int(price)
    wallet.save(update_fields=['balance'])
    Transaction.objects.create(
        user=user,
        amount=-int(price),
        balance_after=wallet.balance,
        reason=Transaction.Reason.PURCHASE,
        task=task,
    )
    return True, wallet.balance
