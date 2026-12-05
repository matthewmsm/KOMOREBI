from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from . import stub_data as data

# Это ЗАГЛУШКИ: они всегда отвечают одними и теми же данными в формате docs/api.md.
# Настоящую логику будем подставлять вместо return, эндпоинт за эндпоинтом.


# ---------- Пользователь ----------

@api_view(['POST'])
def register(request):
    return Response(data.AUTH_REGISTER, status=status.HTTP_201_CREATED)


@api_view(['POST'])
def login(request):
    return Response(data.AUTH_LOGIN)


@api_view(['GET'])
def me(request):
    return Response(data.ME)


# ---------- Задачи ----------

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


# ---------- ИИ ----------

@api_view(['POST'])
def ai_parse(request):
    text = str(request.data.get('text', '')).strip()
    if not text:
        return Response({'text': ['Обязательное поле.']}, status=status.HTTP_400_BAD_REQUEST)
    # Чтобы фронтенд мог проверить экран ошибки, текст «error» имитирует недоступный ИИ
    if text.lower() == 'error':
        return Response(
            {'detail': 'ИИ сейчас недоступен.', 'code': 'ai_unavailable'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    return Response(data.AI_PARSE)


@api_view(['POST'])
def ai_first_step(request):
    return Response(data.AI_FIRST_STEP)


# ---------- Сессии таймера ----------

@api_view(['POST'])
def sessions_create(request):
    return Response(data.SESSION, status=status.HTTP_201_CREATED)


@api_view(['POST'])
def session_finish(request, session_id):
    return Response(data.SESSION_FINISHED)


# ---------- Кошелёк ----------

@api_view(['GET'])
def wallet(request):
    return Response(data.WALLET)


@api_view(['GET'])
def wallet_transactions(request):
    return Response(data.TRANSACTIONS)


# ---------- Сад ----------

@api_view(['GET'])
def items(request):
    return Response(data.ITEMS)


@api_view(['GET'])
def garden(request):
    return Response(data.GARDEN)


@api_view(['POST'])
def garden_items_create(request):
    # Чтобы фронтенд мог проверить ошибку, item_id=999 имитирует нехватку семечек
    if request.data.get('item_id') == 999:
        return Response(
            {'detail': 'Недостаточно семечек.', 'code': 'not_enough_seeds'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return Response(data.GARDEN_ITEM_CREATED, status=status.HTTP_201_CREATED)


# ---------- Настройки и возвращение ----------

@api_view(['GET', 'PATCH'])
def preferences(request):
    return Response(data.PREFERENCES)


@api_view(['POST'])
def visit(request):
    return Response(data.VISIT_WELCOME_BACK)
