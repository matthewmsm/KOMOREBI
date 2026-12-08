from datetime import timedelta
from django.contrib.auth import get_user_model
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from . import stub_data as data
from core.models import GardenLevel, Item, Preferences, Profile, Transaction, UserItem, Wallet

User = get_user_model()
GRID_COLS = 10
GRID_ROWS = 10

def _get_user(request):
    if getattr(request, 'user', None) and request.user.is_authenticated:
        user = request.user
    else:
        user = User.objects.order_by('id').first()
        if not user:
            user = User.objects.create_user(username='demo_student', password='komorebi123')
    Profile.objects.get_or_create(user=user)
    Wallet.objects.get_or_create(user=user)
    Preferences.objects.get_or_create(user=user)
    return user

def _calc_stage(user_item: UserItem, now=None) -> int:
    now = now or timezone.now()
    growth_days = user_item.item.growth_days or 0
    if growth_days <= 0:
        return 2
    elapsed_days = (now - user_item.planted_at).total_seconds() / 86400.0
    if elapsed_days >= growth_days:
        return 2
    if elapsed_days >= growth_days * 0.5:
        return 1
    return 0


@api_view(['GET'])
def me(request):
    user = _get_user(request)
    profile = user.profile
    wallet = user.wallet
    return Response({
        'id': user.id,
        'username': user.username,
        'garden_level': profile.garden_level,
        'balance': wallet.balance,
    })

@api_view(['GET'])
def wallet(request):
    user = _get_user(request)
    w = user.wallet
    today = timezone.now().date()
    earned_today = sum(
        t.amount
        for t in Transaction.objects.filter(user=user, created_at__date=today, amount__gt=0)
    )
    return Response({
        'balance': w.balance,
        'earned_today': earned_today,
    })

@api_view(['GET'])
def wallet_transactions(request):
    user = _get_user(request)
    try:
        limit = int(request.query_params.get('limit', 20))
    except (TypeError, ValueError):
        limit = 20
    limit = max(1, min(limit, 100))

    qs = Transaction.objects.filter(user=user).order_by('-created_at', '-id')[:limit]
    return Response([
        {
            'id': t.id,
            'amount': t.amount,
            'reason': t.reason,
            'task': t.task_id,
            'created_at': t.created_at.isoformat(),
        }
        for t in qs
    ])

@api_view(['GET'])
def items(request):
    user = _get_user(request)
    owned_map = {}
    for item_id in UserItem.objects.filter(user=user).values_list('item_id', flat=True):
        owned_map[item_id] = owned_map.get(item_id, 0) + 1

    qs = Item.objects.all().order_by('min_garden_level', 'price', 'id')
    return Response([
        {
            'id': it.id,
            'key': it.key,
            'name': it.name,
            'price': it.price,
            'sprite': it.sprite,
            'growth_days': it.growth_days,
            'min_garden_level': it.min_garden_level,
            'owned_count': owned_map.get(it.id, 0),
        }
        for it in qs
    ])

@api_view(['GET'])
def garden(request):
    user = _get_user(request)
    now = timezone.now()
    profile = user.profile
    placed = UserItem.objects.filter(user=user).select_related('item').order_by('id')

    garden_items = [
        {
            'id': ui.id,
            'item': ui.item.key,
            'sprite': ui.item.sprite,
            'x': ui.x,
            'y': ui.y,
            'stage': _calc_stage(ui, now),
            'planted_at': ui.planted_at.isoformat(),
            'ready_at': (ui.planted_at + timedelta(days=ui.item.growth_days or 0)).isoformat(),
        }
        for ui in placed
    ]

    next_lvl = GardenLevel.objects.filter(level__gt=profile.garden_level).order_by('level').first()
    next_level_data = None
    if next_lvl:
        # ИСПРАВЛЕНА ОПЕЧАТКА из файла задания (profil e -> profile)
        days_passed = max(int((now - profile.registered_at).total_seconds() // 86400), 0)
        items_count = len(garden_items)
        next_level_data = {
            'level': next_lvl.level,
            'min_days': next_lvl.min_days,
            'days_left': max(next_lvl.min_days - days_passed, 0),
            'min_items': next_lvl.min_items,
            'items_left': max(next_lvl.min_items - items_count, 0),
        }

    return Response({
        'level': profile.garden_level,
        'grid': {'cols': GRID_COLS, 'rows': GRID_ROWS},
        'items': garden_items,
        'next_level': next_level_data,
    })

@api_view(['POST'])
def garden_items_create(request):
    user = _get_user(request)
    item_id = request.data.get('item_id')
    x = request.data.get('x')
    y = request.data.get('y')

    if not isinstance(x, int) or isinstance(x, bool) or not isinstance(y, int) or isinstance(y, bool):
        return Response({'detail': 'Укажи координаты x и y.'}, status=status.HTTP_400_BAD_REQUEST)

    if x < 0 or y < 0 or x >= GRID_COLS or y >= GRID_ROWS:
        return Response(
            {'detail': 'Клетка вне поля сада.', 'code': 'out_of_grid'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    item = get_object_or_404(Item, id=item_id)
    profile = user.profile

    if item.min_garden_level > profile.garden_level:
        return Response(
            {'detail': 'Недостаточный уровень сада.', 'code': 'level_too_low'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if UserItem.objects.filter(user=user, x=x, y=y).exists():
        return Response(
            {'detail': 'Клетка уже занята.', 'code': 'cell_occupied'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    with transaction.atomic():
        w = Wallet.objects.select_for_update().get(pk=user.wallet.pk)
        if w.balance < item.price:
            return Response(
                {'detail': 'Недостаточно семечек.', 'code': 'not_enough_seeds'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        w.balance -= item.price
        w.save(update_fields=['balance'])

        created_ui = UserItem.objects.create(user=user, item=item, x=x, y=y)
        Transaction.objects.create(
            user=user,
            amount=-item.price,
            reason=Transaction.Reason.PURCHASE,
            balance_after=w.balance,
        )

    return Response({
        'garden_item': {
            'id': created_ui.id,
            'item': item.key,
            'sprite': item.sprite,
            'x': created_ui.x,
            'y': created_ui.y,
            'stage': _calc_stage(created_ui),
        },
        'balance': w.balance,
    }, status=status.HTTP_201_CREATED)

@api_view(['GET', 'PATCH'])
def preferences(request):
    user = _get_user(request)
    prefs = user.preferences

    if request.method == 'PATCH':
        if 'reminders_enabled' in request.data:
            prefs.reminders_enabled = bool(request.data['reminders_enabled'])
        if 'adaptation_enabled' in request.data:
            prefs.adaptation_enabled = bool(request.data['adaptation_enabled'])
        if 'preferred_session_min' in request.data:
            val = request.data['preferred_session_min']
            if isinstance(val, int) and not isinstance(val, bool) and val > 0:
                prefs.preferred_session_min = val
        prefs.save()

    return Response({
        'reminders_enabled': prefs.reminders_enabled,
        'adaptation_enabled': prefs.adaptation_enabled,
        'preferred_session_min': prefs.preferred_session_min,
    })


@api_view(['POST'])
def register(request):
    return Response(data.AUTH_REGISTER, status=status.HTTP_201_CREATED)

@api_view(['POST'])
def login(request):
    return Response(data.AUTH_LOGIN)

@api_view(['GET', 'POST'])
def tasks(request):
    if request.method == 'POST':
        return Response(data.TASK, status=status.HTTP_201_CREATED)
    return Response([data.TASK])

@api_view(['POST'])
def tasks_bulk(request):
    return Response([data.TASK], status=status.HTTP_201_CREATED)

@api_view(['GET', 'PATCH', 'DELETE'])
def task_detail(request, task_id):
    if request.method == 'DELETE':
        return Response(status=status.HTTP_204_NO_CONTENT)
    return Response(data.TASK)

@api_view(['POST'])
def task_start(request, task_id):
    return Response(data.TASK_STARTED)

@api_view(['POST'])
def task_complete(request, task_id):
    return Response(data.TASK_COMPLETED)

@api_view(['POST'])
def ai_parse(request):
    text = str(request.data.get('text', '')).strip()
    if not text:
        return Response({'text': ['Обязательное поле.']}, status=status.HTTP_400_BAD_REQUEST)
    if text.lower() == 'error':
        return Response(
            {'detail': 'ИИ сейчас недоступен.', 'code': 'ai_unavailable'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    return Response(data.AI_PARSE)

@api_view(['POST'])
def ai_first_step(request):
    return Response(data.AI_FIRST_STEP)

@api_view(['POST'])
def sessions_create(request):
    return Response(data.SESSION, status=status.HTTP_201_CREATED)

@api_view(['POST'])
def session_finish(request, session_id):
    return Response(data.SESSION_FINISHED)

@api_view(['POST'])
def visit(request):
    return Response(data.VISIT_WELCOME_BACK)