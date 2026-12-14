from datetime import timedelta
from django.contrib.auth import authenticate, get_user_model
from django.db import transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from core.models import (
    FocusSession,
    GardenLevel,
    Item,
    Preferences,
    Profile,
    Task,
    Transaction,
    UserItem,
    Wallet,
)
from .llm_client import (
    ALLOWED_REASONS,
    LLMBadResponseError,
    LLMUnavailableError,
    parse_free_text,
    suggest_first_step,
)
from .rewards import (
    RETURN_MIN_DAYS,
    grant_return_reward,
    grant_session_reward,
    grant_task_reward,
    spend_seeds_for_purchase,
)
from .serializers import (
    FocusSessionSerializer,
    ItemSerializer,
    PreferencesSerializer,
    TaskSerializer,
    TransactionSerializer,
)

User = get_user_model()

GRID_COLS = 10
GRID_ROWS = 10


def _ensure_user_records(user):
    Profile.objects.get_or_create(user=user)
    Wallet.objects.get_or_create(user=user, defaults={'balance': 25})
    Preferences.objects.get_or_create(user=user)


def _get_or_create_demo_user():
    user = User.objects.order_by('id').first()
    if user:
        return user
    username = 'demo'
    user = User.objects.filter(username=username).first()
    if not user:
        user = User.objects.create_user(username=username)
    return user


def _resolve_user(request):
    if getattr(request, 'user', None) and request.user.is_authenticated:
        _ensure_user_records(request.user)
        return request.user

    auth_header = request.META.get('HTTP_AUTHORIZATION', '')
    if auth_header.startswith('Token '):
        token_key = auth_header.split(' ', 1)[1].strip()
        token_obj = Token.objects.select_related('user').filter(key=token_key).first()
        if token_obj:
            _ensure_user_records(token_obj.user)
            return token_obj.user

    demo_user = _get_or_create_demo_user()
    _ensure_user_records(demo_user)
    return demo_user


def _get_garden_level_number(user) -> int:
    profile = Profile.objects.filter(user=user).first()
    return int(profile.garden_level) if profile else 1


def _compute_stage(planted_at, growth_days: int, now) -> int:
    if not planted_at or not growth_days or growth_days <= 0:
        return 2
    elapsed_days = (now - planted_at).total_seconds() / 86400.0
    if elapsed_days >= growth_days:
        return 2
    if elapsed_days >= growth_days * 0.5:
        return 1
    return 0


def _serialize_garden_item(ui: UserItem, now) -> dict:
    planted_at = ui.planted_at or now
    growth_days = int(ui.item.growth_days or 0)
    stage = _compute_stage(planted_at, growth_days, now)
    ready_at = planted_at + timedelta(days=growth_days)
    return {
        'id': ui.id,
        'item': ui.item.key,
        'x': ui.x,
        'y': ui.y,
        'stage': stage,
        'planted_at': planted_at.isoformat().replace('+00:00', 'Z'),
        'ready_at': ready_at.isoformat().replace('+00:00', 'Z'),
    }

# --- Пользователь ---


@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    username = str(request.data.get('username', '')).strip()
    password = str(request.data.get('password', '')).strip()
    if not username or not password:
        return Response(
            {'detail': 'Укажите username и password.'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if len(password) < 6:
        return Response(
            {'password': ['Пароль слишком короткий (минимум 6 символов).']},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if User.objects.filter(username=username).exists():
        return Response(
            {'username': ['Пользователь с таким именем уже существует.']},
            status=status.HTTP_400_BAD_REQUEST,
        )
    user = User.objects.create_user(username=username, password=password)
    _ensure_user_records(user)
    token, _ = Token.objects.get_or_create(user=user)
    return Response(
        {'token': token.key, 'user': {'id': user.id, 'username': user.username}},
        status=status.HTTP_201_CREATED,
    )


@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    username = str(request.data.get('username', '')).strip()
    password = str(request.data.get('password', '')).strip()
    user = authenticate(request, username=username, password=password)
    if not user:
        return Response(
            {'detail': 'Неверный логин или пароль.'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    _ensure_user_records(user)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({'token': token.key}, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([AllowAny])
def me(request):
    user = _resolve_user(request)
    wallet_obj, _ = Wallet.objects.get_or_create(user=user)
    return Response({
        'id': user.id,
        'username': user.username,
        'garden_level': _get_garden_level_number(user),
        'balance': wallet_obj.balance,
    })

# --- Задачи ---


@api_view(['GET', 'POST'])
@permission_classes([AllowAny])
def tasks(request):
    user = _resolve_user(request)

    if request.method == 'GET':
        qs = Task.objects.filter(user=user, parent__isnull=True).order_by('order_index', '-created_at', '-id')
        status_param = request.query_params.get('status')
        if status_param:
            statuses = [s.strip() for s in status_param.split(',') if s.strip()]
            if statuses:
                qs = qs.filter(status__in=statuses)
        return Response(TaskSerializer(qs, many=True).data, status=status.HTTP_200_OK)

    serializer = TaskSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    parent_obj = serializer.validated_data.get('parent')
    if parent_obj and parent_obj.user_id != user.id:
        return Response(
            {'detail': 'Родительская задача не найдена.'},
            status=status.HTTP_404_NOT_FOUND,
        )

    difficulty_val = serializer.validated_data.get('difficulty') or Task.Difficulty.MEDIUM
    difficulty_ai_val = serializer.validated_data.get('difficulty_ai') or difficulty_val

    task_obj = serializer.save(
        user=user,
        difficulty=difficulty_val,
        difficulty_ai=difficulty_ai_val,
    )
    return Response(TaskSerializer(task_obj).data, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([AllowAny])
def tasks_bulk(request):
    user = _resolve_user(request)
    raw_tasks = request.data.get('tasks')
    if not isinstance(raw_tasks, list) or not raw_tasks:
        return Response(
            {'tasks': ['Передайте непустой список задач.']},
            status=status.HTTP_400_BAD_REQUEST,
        )

    created_parents = []
    with transaction.atomic():
        for item in raw_tasks:
            if not isinstance(item, dict):
                continue
            steps_data = item.get('steps', [])
            item_copy = dict(item)
            item_copy.pop('steps', None)

            serializer = TaskSerializer(data=item_copy)
            serializer.is_valid(raise_exception=True)

            diff_val = serializer.validated_data.get('difficulty') or Task.Difficulty.MEDIUM
            diff_ai_val = serializer.validated_data.get('difficulty_ai') or diff_val

            parent_task = serializer.save(
                user=user,
                parent=None,
                source='llm',
                difficulty=diff_val,
                difficulty_ai=diff_ai_val,
            )

            if isinstance(steps_data, list):
                for s in steps_data:
                    s_title = (
                        str(s.get('title', '')).strip()
                        if isinstance(s, dict)
                        else str(s).strip()
                    )
                    if s_title:
                        Task.objects.create(
                            user=user,
                            parent=parent_task,
                            title=s_title[:255],
                            status=Task.Status.TODO,
                            source='llm',
                            difficulty=Task.Difficulty.EASY,
                            difficulty_ai=Task.Difficulty.EASY,
                            estimate_min=(
                                int(s.get('estimate_min', 2))
                                if isinstance(s, dict) and s.get('estimate_min')
                                else 2
                            ),
                        )

            created_parents.append(parent_task)

    return Response(TaskSerializer(created_parents, many=True).data, status=status.HTTP_201_CREATED)


@api_view(['GET', 'PATCH', 'DELETE'])
@permission_classes([AllowAny])
def task_detail(request, task_id: int):
    user = _resolve_user(request)
    task_obj = get_object_or_404(Task, id=task_id, user=user)

    if request.method == 'GET':
        return Response(TaskSerializer(task_obj).data, status=status.HTTP_200_OK)

    if request.method == 'DELETE':
        Task.objects.filter(parent=task_obj).delete()
        task_obj.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    allowed_fields = {'title', 'difficulty', 'estimate_min', 'due_date', 'status'}
    payload = {k: v for k, v in request.data.items() if k in allowed_fields}

    if 'status' in payload and payload['status'] not in (Task.Status.TODO, Task.Status.POSTPONED):
        return Response(
            {'status': ['Через PATCH допустимы только статусы todo и postponed.']},
            status=status.HTTP_400_BAD_REQUEST,
        )

    serializer = TaskSerializer(task_obj, data=payload, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(TaskSerializer(task_obj).data, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([AllowAny])
def task_start(request, task_id: int):
    user = _resolve_user(request)
    task_obj = get_object_or_404(Task, id=task_id, user=user)

    if not task_obj.started_at:
        task_obj.started_at = timezone.now()
    task_obj.status = Task.Status.IN_PROGRESS
    task_obj.save(update_fields=['started_at', 'status'])
    return Response(TaskSerializer(task_obj).data, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([AllowAny])
def task_complete(request, task_id: int):
    user = _resolve_user(request)
    with transaction.atomic():
        task_obj = get_object_or_404(Task.objects.select_for_update(), id=task_id, user=user)
        now = timezone.now()
        if not task_obj.completed_at:
            task_obj.completed_at = now
        task_obj.status = Task.Status.DONE
        task_obj.save(update_fields=['completed_at', 'status'])

        reward_payload = grant_task_reward(user, task_obj)

    completed_iso = task_obj.completed_at.isoformat().replace('+00:00', 'Z')
    return Response(
        {
            'task': {
                'id': task_obj.id,
                'status': task_obj.status,
                'completed_at': completed_iso,
            },
            'reward': reward_payload['reward'],
            'balance': reward_payload['balance'],
        },
        status=status.HTTP_200_OK,
    )

# --- ИИ ---


@api_view(['POST'])
@permission_classes([AllowAny])
def ai_parse(request):
    text = request.data.get('text')
    if not isinstance(text, str) or not text.strip():
        return Response(
            {'text': ['Обязательное поле.']},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if len(text) > 2000:
        return Response(
            {'text': ['Текст не должен превышать 2000 символов.']},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        result = parse_free_text(text)
    except LLMUnavailableError as exc:
        return Response(
            {
                'detail': str(exc) or 'Не получилось разобрать. Добавь дела вручную, так тоже можно',
                'code': 'ai_unavailable',
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except LLMBadResponseError as exc:
        return Response(
            {
                'detail': str(exc) or 'Не совсем понял. Напиши чуть проще или разбей на пару фраз',
                'code': 'ai_bad_response',
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    return Response(result, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([AllowAny])
def ai_first_step(request):
    user = _resolve_user(request)
    task_id = request.data.get('task_id')
    reason = str(request.data.get('reason', '')).strip()

    if reason and reason not in ALLOWED_REASONS:
        return Response(
            {'reason': ['Недопустимая причина.']},
            status=status.HTTP_400_BAD_REQUEST,
        )

    task_title = 'задача'
    if task_id is not None:
        task_obj = Task.objects.filter(id=task_id, user=user).first()
        if not task_obj:
            return Response(
                {'detail': 'Задача не найдена.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        task_title = task_obj.title
        Task.objects.filter(id=task_obj.id).update(stuck_count=task_obj.stuck_count + 1)

    result = suggest_first_step(task_title=task_title, reason=reason)
    return Response(result, status=status.HTTP_200_OK)

# --- Сессии таймера ---


@api_view(['POST'])
@permission_classes([AllowAny])
def sessions_create(request):
    user = _resolve_user(request)
    serializer = FocusSessionSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    task_obj = serializer.validated_data.get('task')
    if task_obj and task_obj.user_id != user.id:
        return Response(
            {'detail': 'Задача не найдена.'},
            status=status.HTTP_404_NOT_FOUND,
        )

    session_obj = serializer.save(user=user)
    return Response(FocusSessionSerializer(session_obj).data, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([AllowAny])
def session_finish(request, session_id: int):
    user = _resolve_user(request)
    with transaction.atomic():
        session_obj = get_object_or_404(
            FocusSession.objects.select_for_update(),
            id=session_id,
            user=user,
        )
        now = timezone.now()
        helped = request.data.get('helped', None)
        if helped is not None and not isinstance(helped, bool):
            return Response(
                {'helped': ['Допустимы значения true, false или null.']},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not session_obj.finished_at:
            session_obj.finished_at = now
        if not session_obj.ended_at:
            session_obj.ended_at = now
        if 'helped' in request.data:
            session_obj.helped = helped
        session_obj.save(update_fields=['finished_at', 'ended_at', 'helped'])

        started = session_obj.started_at or now
        elapsed_sec = max(0.0, (session_obj.finished_at - started).total_seconds())
        planned_sec = max(0.0, float(session_obj.duration_min or 15) * 60.0)

        reward_payload = grant_session_reward(user, session_obj, elapsed_sec, planned_sec)

    finished_iso = session_obj.finished_at.isoformat().replace('+00:00', 'Z')
    return Response(
        {
            'session': {
                'id': session_obj.id,
                'finished_at': finished_iso,
                'helped': session_obj.helped,
            },
            'reward': reward_payload['reward'],
            'balance': reward_payload['balance'],
        },
        status=status.HTTP_200_OK,
    )

# --- Кошелёк ---


@api_view(['GET'])
@permission_classes([AllowAny])
def wallet(request):
    user = _resolve_user(request)
    wallet_obj, _ = Wallet.objects.get_or_create(user=user)
    today = timezone.now().date()

    positive_txs = Transaction.objects.filter(
        user=user,
        created_at__date=today,
        amount__gt=0,
    ).values_list('amount', flat=True)
    earned_today = sum(int(x) for x in positive_txs)

    return Response(
        {
            'balance': wallet_obj.balance,
            'earned_today': earned_today,
        },
        status=status.HTTP_200_OK,
    )


@api_view(['GET'])
@permission_classes([AllowAny])
def wallet_transactions(request):
    user = _resolve_user(request)
    try:
        limit = int(request.query_params.get('limit', 20))
    except (TypeError, ValueError):
        limit = 20
    limit = max(1, min(limit, 100))

    qs = Transaction.objects.filter(user=user).order_by('-created_at', '-id')[:limit]
    return Response(TransactionSerializer(qs, many=True).data, status=status.HTTP_200_OK)

# --- Сад и предметы ---


@api_view(['GET'])
@permission_classes([AllowAny])
def items(request):
    user = _resolve_user(request)
    owned_rows = (
        UserItem.objects.filter(user=user)
        .values('item_id')
        .annotate(cnt=Count('id'))
    )
    owned_map = {row['item_id']: row['cnt'] for row in owned_rows}

    qs = Item.objects.order_by('min_garden_level', 'price', 'id')
    serializer = ItemSerializer(qs, many=True, context={'owned_count_map': owned_map})
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([AllowAny])
def garden(request):
    user = _resolve_user(request)
    now = timezone.now()
    current_level_num = _get_garden_level_number(user)

    placed_qs = UserItem.objects.select_related('item').filter(user=user).order_by('id')
    placed_items = [_serialize_garden_item(ui, now) for ui in placed_qs]

    next_level_obj = (
        GardenLevel.objects.filter(level__gt=current_level_num).order_by('level').first()
    )
    if next_level_obj:
        min_days = int(next_level_obj.min_days or 0)
        min_items = int(next_level_obj.min_items or 0)

        profile = Profile.objects.filter(user=user).first()
        base_time = profile.registered_at if (profile and profile.registered_at) else now
        days_passed = max(0, int((now - base_time).total_seconds() // 86400))
        unique_items_count = UserItem.objects.filter(user=user).values('item_id').distinct().count()

        next_level_payload = {
            'level': int(next_level_obj.level),
            'min_days': min_days,
            'days_left': max(0, min_days - days_passed),
            'min_items': min_items,
            'items_left': max(0, min_items - unique_items_count),
        }
    else:
        next_level_payload = None

    return Response(
        {
            'level': current_level_num,
            'grid': {'cols': GRID_COLS, 'rows': GRID_ROWS},
            'items': placed_items,
            'next_level': next_level_payload,
        },
        status=status.HTTP_200_OK,
    )


@api_view(['POST'])
@permission_classes([AllowAny])
def garden_items_create(request):
    user = _resolve_user(request)
    item_id = request.data.get('item_id')
    x = request.data.get('x')
    y = request.data.get('y')

    if isinstance(x, bool) or isinstance(y, bool) or not isinstance(x, int) or not isinstance(y, int):
        return Response(
            {'detail': 'Координаты x и y должны быть целыми числами.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if x < 0 or x >= GRID_COLS or y < 0 or y >= GRID_ROWS:
        return Response(
            {'detail': 'Координаты выходят за пределы сетки сада.', 'code': 'out_of_grid'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    item_obj = Item.objects.filter(id=item_id).first()
    if not item_obj:
        return Response(
            {'detail': 'Предмет не найден.'},
            status=status.HTTP_404_NOT_FOUND,
        )

    current_level = _get_garden_level_number(user)
    required_level = int(item_obj.min_garden_level or 1)
    if current_level < required_level:
        return Response(
            {'detail': 'Недостаточный уровень сада для этого предмета.', 'code': 'level_too_low'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    with transaction.atomic():
        if UserItem.objects.select_for_update().filter(user=user, x=x, y=y).exists():
            return Response(
                {'detail': 'Эта клетка уже занята.', 'code': 'cell_occupied'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        ok, new_balance = spend_seeds_for_purchase(user=user, price=int(item_obj.price))
        if not ok:
            return Response(
                {'detail': 'Недостаточно семечек.', 'code': 'not_enough_seeds'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        now = timezone.now()
        ui = UserItem.objects.create(
            user=user,
            item=item_obj,
            x=x,
            y=y,
            planted_at=now,
        )

    serialized_ui = _serialize_garden_item(ui, now)
    return Response(
        {
            'garden_item': {
                'id': serialized_ui['id'],
                'item': serialized_ui['item'],
                'x': serialized_ui['x'],
                'y': serialized_ui['y'],
                'stage': serialized_ui['stage'],
            },
            'balance': new_balance,
        },
        status=status.HTTP_201_CREATED,
    )

# --- Настройки ---


@api_view(['GET', 'PATCH'])
@permission_classes([AllowAny])
def preferences(request):
    user = _resolve_user(request)
    prefs_obj, _ = Preferences.objects.get_or_create(user=user)

    if request.method == 'GET':
        return Response(PreferencesSerializer(prefs_obj).data, status=status.HTTP_200_OK)

    serializer = PreferencesSerializer(prefs_obj, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(PreferencesSerializer(prefs_obj).data, status=status.HTTP_200_OK)

# --- Возвращение после перерыва ---


@api_view(['POST'])
@permission_classes([AllowAny])
def visit(request):
    user = _resolve_user(request)
    profile, _ = Profile.objects.get_or_create(user=user)
    wallet_obj, _ = Wallet.objects.get_or_create(user=user)
    now = timezone.now()

    last_seen = profile.last_visit_at
    days_away = 0
    if last_seen:
        delta_days = int((now - last_seen).total_seconds() // 86400)
        if delta_days >= RETURN_MIN_DAYS:
            days_away = delta_days

    reward_data = grant_return_reward(user=user, days_away=days_away)
    profile.last_visit_at = now
    profile.save(update_fields=['last_visit_at'])
    wallet_obj.refresh_from_db()

    if reward_data:
        return Response(
            {
                'welcome_back': True,
                'days_away': days_away,
                'reward': reward_data,
                'balance': wallet_obj.balance,
            },
            status=status.HTTP_200_OK,
        )

    return Response(
        {
            'welcome_back': False,
            'days_away': 0,
            'reward': None,
            'balance': wallet_obj.balance,
        },
        status=status.HTTP_200_OK,
    )


@api_view(['PATCH', 'POST'])
@permission_classes([AllowAny])
def garden_item_move(request, garden_item_id: int):
    user = _resolve_user(request)
    x = request.data.get('x')
    y = request.data.get('y')

    if isinstance(x, bool) or isinstance(y, bool) or not isinstance(x, int) or not isinstance(y, int):
        return Response(
            {'detail': 'Координаты x и y должны быть целыми числами.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if x < 0 or x >= GRID_COLS or y < 0 or y >= GRID_ROWS:
        return Response(
            {'detail': 'Координаты выходят за пределы сетки сада.', 'code': 'out_of_grid'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    with transaction.atomic():
        ui = get_object_or_404(
            UserItem.objects.select_for_update().select_related('item'),
            id=garden_item_id,
            user=user,
        )

        occupied_elsewhere = (
            UserItem.objects.select_for_update()
            .filter(user=user, x=x, y=y)
            .exclude(id=ui.id)
            .exists()
        )
        if occupied_elsewhere:
            return Response(
                {'detail': 'Эта клетка уже занята.', 'code': 'cell_occupied'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        ui.x = x
        ui.y = y
        ui.save(update_fields=['x', 'y'])

    now = timezone.now()
    serialized_ui = _serialize_garden_item(ui, now)
    return Response({'garden_item': serialized_ui}, status=status.HTTP_200_OK)

