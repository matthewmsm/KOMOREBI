import json
import os
import re
import urllib.error
import urllib.request
from datetime import date, timedelta


class LLMUnavailableError(Exception):
    """Сервис ИИ недоступен, не настроен или превысил таймаут."""


class LLMBadResponseError(Exception):
    """Модель вернула невалидный JSON или данные не прошли проверку схемы."""


ALLOWED_DIFFICULTIES = {'easy', 'medium', 'hard'}
ALLOWED_REASONS = {
    'too_hard',
    'too_boring',
    'dont_know_where_to_start',
    'no_energy',
    'afraid_not_to_make_it',
}

SYSTEM_PARSE_PROMPT = (
    'Ты бережный помощник планировщика Komorebi для людей с СДВГ или проблемами с организацией времени.cd '
    'Разбери текст пользователя на задачи и короткие стартовые шаги. '
    'Верни СТРОГО валидный JSON без markdown-ограждений и пояснений вне JSON:\n'
    '{\n'
    '  "tasks": [\n'
    '    {\n'
    '      "title": "короткое название задачи",\n'
    '      "difficulty_ai": "easy|medium|hard",\n'
    '      "estimate_min": 15,\n'
    '      "due_date": "YYYY-MM-DD или null",\n'
    '      "steps": [{"title": "маленький конкретный шаг"}]\n'
    '    }\n'
    '  ],\n'
    '  "assumptions": ["короткое допущение"],\n'
    '  "message": "мягкая поддерживающая фраза до 80 символов"\n'
    '}\n'
    'Не ругай пользователя и не выдумывай лишних дел.'
)


def _strip_code_fences(raw_text: str) -> str:
    cleaned = raw_text.strip()
    cleaned = re.sub(r'^```(?:json)?\s*', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\s*```$', '', cleaned)
    return cleaned.strip()


def _normalize_due_date(value) -> str | None:
    if value is None or value == '':
        return None
    s = str(value).strip()
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', s):
        return s
    return None


def _validate_parse_payload(data: dict) -> dict:
    if not isinstance(data, dict) or not isinstance(data.get('tasks'), list):
        raise LLMBadResponseError('Ответ модели не содержит список tasks.')

    cleaned_tasks = []
    for raw in data['tasks']:
        if not isinstance(raw, dict):
            continue
        title = str(raw.get('title', '')).strip()
        if not title:
            continue

        diff = str(raw.get('difficulty_ai', 'medium')).strip().lower()
        if diff not in ALLOWED_DIFFICULTIES:
            diff = 'medium'

        est_raw = raw.get('estimate_min')
        if isinstance(est_raw, bool):
            est = 15
        elif isinstance(est_raw, (int, float)) and est_raw > 0:
            est = int(round(est_raw))
        else:
            est = 15

        steps = []
        raw_steps = raw.get('steps')
        if isinstance(raw_steps, list):
            for s in raw_steps[:8]:
                s_title = (
                    str(s.get('title', '')).strip()
                    if isinstance(s, dict)
                    else str(s).strip()
                )
                if s_title:
                    steps.append({'title': s_title[:255]})

        cleaned_tasks.append({
            'title': title[:255],
            'difficulty_ai': diff,
            'estimate_min': est,
            'due_date': _normalize_due_date(raw.get('due_date')),
            'steps': steps,
        })

    if not cleaned_tasks:
        raise LLMBadResponseError('Не удалось выделить ни одной задачи.')

    assumptions_raw = data.get('assumptions')
    assumptions = (
        [str(x).strip() for x in assumptions_raw if str(x).strip()][:5]
        if isinstance(assumptions_raw, list)
        else []
    )

    message = str(data.get('message') or '').strip()
    if not message:
        message = 'Разобрал мысли в спокойный план. Проверь и поправь, если нужно.'

    return {
        'tasks': cleaned_tasks,
        'assumptions': assumptions,
        'message': message[:140],
    }


def _mock_parse(clean_text: str) -> dict:
    parts = [p.strip() for p in re.split(r'[,;\n]+', clean_text) if p.strip()]
    today = date.today()
    tomorrow = (today + timedelta(days=1)).isoformat()

    tasks = []
    used_tomorrow = False
    for part in parts[:6]:
        lower = part.lower()
        is_big = any(
            w in lower
            for w in ('лаб', 'курсов', 'презентац', 'контрольн', 'проект', 'диплом', 'отчёт', 'отчет')
        )
        has_tomorrow = 'завтра' in lower
        if has_tomorrow:
            used_tomorrow = True

        title = part[0].upper() + part[1:] if len(part) > 1 else part.upper()
        tasks.append({
            'title': title[:255],
            'difficulty_ai': 'medium' if is_big else 'easy',
            'estimate_min': 60 if is_big else 15,
            'due_date': tomorrow if has_tomorrow else None,
            'steps': (
                [
                    {'title': 'Открой нужный файл или заметку. Пока больше ничего не нужно.'},
                    {'title': 'Сделай первый маленький черновик на 5 минут.'},
                ]
                if is_big
                else []
            ),
        })

    assumptions = ['Оценка времени примерная, её можно поправить перед сохранением.']
    if used_tomorrow:
        assumptions.append(f'Срок «завтра» понят как {tomorrow}.')

    count = len(tasks)
    word = 'дело' if count == 1 else ('дела' if 2 <= count <= 4 else 'дел')
    return _validate_parse_payload({
        'tasks': tasks,
        'assumptions': assumptions,
        'message': f'Вижу {count} {word}. Предлагаю начать с самого короткого.',
    })


def _call_yandex_gpt(clean_text: str) -> dict:
    folder_id = os.getenv('YANDEX_FOLDER_ID', '').strip()
    api_key = os.getenv('YANDEX_API_KEY', '').strip()
    iam_token = os.getenv('YANDEX_IAM_TOKEN', '').strip()
    model_name = os.getenv('YANDEX_MODEL', 'yandexgpt-lite').strip() or 'yandexgpt-lite'
    url = os.getenv(
        'YANDEX_COMPLETION_URL',
        'https://llm.api.cloud.yandex.net/foundationModels/v1/completion',
    ).strip()

    if not folder_id or (not api_key and not iam_token):
        raise LLMUnavailableError('Не заданы YANDEX_FOLDER_ID или ключ/токен YandexGPT.')

    auth_header = f'Api-Key {api_key}' if api_key else f'Bearer {iam_token}'
    today_str = date.today().isoformat()
    prompt_with_date = f'{SYSTEM_PARSE_PROMPT}\nСегодняшняя дата: {today_str}.'

    payload = {
        'modelUri': f'gpt://{folder_id}/{model_name}',
        'completionOptions': {
            'stream': False,
            'temperature': 0.2,
            'maxTokens': 1500,
        },
        'messages': [
            {'role': 'system', 'text': prompt_with_date},
            {'role': 'user', 'text': clean_text},
        ],
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers={
            'Content-Type': 'application/json',
            'Authorization': auth_header,
        },
        method='POST',
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw_body = json.loads(resp.read().decode('utf-8'))
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as exc:
        raise LLMUnavailableError('Ошибка обращения к YandexGPT.') from exc
    except json.JSONDecodeError as exc:
        raise LLMBadResponseError('Некорректный JSON-ответ от YandexGPT.') from exc

    try:
        content = raw_body['result']['alternatives'][0]['message']['text']
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMBadResponseError('Неожиданная структура ответа YandexGPT.') from exc

    try:
        parsed = json.loads(_strip_code_fences(content))
    except json.JSONDecodeError as exc:
        raise LLMBadResponseError('Модель вернула невалидный JSON.') from exc

    return _validate_parse_payload(parsed)


def _call_openai_compatible(clean_text: str) -> dict:
    api_key = os.getenv('LLM_API_KEY', '').strip()
    api_url = os.getenv('LLM_API_URL', 'https://api.openai.com/v1/chat/completions').strip()
    model = os.getenv('LLM_MODEL', 'gpt-4o-mini').strip()

    if not api_key:
        raise LLMUnavailableError('Не задан ключ LLM_API_KEY.')

    today_str = date.today().isoformat()
    system_prompt = f'{SYSTEM_PARSE_PROMPT}\nСегодняшняя дата: {today_str}.'

    body = json.dumps({
        'model': model,
        'messages': [
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': clean_text},
        ],
        'temperature': 0.2,
    }).encode('utf-8')

    req = urllib.request.Request(
        api_url,
        data=body,
        headers={
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {api_key}',
        },
        method='POST',
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            payload = json.loads(resp.read().decode('utf-8'))
            content = payload['choices'][0]['message']['content']
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as exc:
        raise LLMUnavailableError('Ошибка сети или API модели.') from exc
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        raise LLMBadResponseError('Некорректный ответ модели.') from exc

    try:
        parsed = json.loads(_strip_code_fences(content))
    except json.JSONDecodeError as exc:
        raise LLMBadResponseError('Невалидный JSON в тексте ответа модели.') from exc

    return _validate_parse_payload(parsed)


def parse_free_text(text: str) -> dict:
    clean = (text or '').strip()
    if not clean:
        raise LLMBadResponseError('Пустой текст для разбора.')

    if clean.lower() == 'error':
        raise LLMUnavailableError('ИИ сейчас недоступен.')
    if clean.lower() == 'bad_json':
        raise LLMBadResponseError('Ответ модели не прошёл проверку.')

    provider = os.getenv('LLM_PROVIDER', 'mock').strip().lower()
    if provider == 'mock':
        return _mock_parse(clean)
    if provider in ('yandex', 'yandexgpt'):
        return _call_yandex_gpt(clean)
    if provider in ('openai', 'openai_compatible'):
        return _call_openai_compatible(clean)

    raise LLMUnavailableError(f'Неизвестный провайдер LLM_PROVIDER: {provider}')


SYSTEM_FIRST_STEP_PROMPT = (
    'Ты бережный помощник планировщика Komorebi для людей с СДВГ. '
    'Предложи ОДИН конкретный, простой и выполнимый за 2–5 минут микрошаг, '
    'чтобы человек мог начать задачу прямо сейчас. '
    'Подстраивайся под суть задачи (кулинария, быт, учёба, работа, отдых — '
    'не навязывай код, файлы или рабочий стол, если задача не про это). '
    'Ответь ТОЛЬКО текстом самого микрошага (до 180 символов), без кавычек, '
    'списков и лишних пояснений.'
)

def _clean_first_step_text(raw: str) -> str:
    text = _strip_code_fences(raw or '').strip()
    text = text.splitlines()[0].strip() if text else ''
    text = text.strip('"\'«»').strip()
    if len(text) < 4 or text.startswith('{') or text.startswith('['):
        return ''
    return text[:255]

def _call_llm_text(system_prompt: str, user_prompt: str, max_tokens: int = 120) -> str:
    provider = os.getenv('LLM_PROVIDER', 'mock').strip().lower()
    if provider == 'mock':
        raise LLMUnavailableError('Используется мок-режим.')

    if provider in ('yandex', 'yandexgpt'):
        folder_id = os.getenv('YANDEX_FOLDER_ID', '').strip()
        api_key = os.getenv('YANDEX_API_KEY', '').strip()
        iam_token = os.getenv('YANDEX_IAM_TOKEN', '').strip()
        model_name = os.getenv('YANDEX_MODEL', 'yandexgpt-lite').strip() or 'yandexgpt-lite'
        url = os.getenv(
            'YANDEX_COMPLETION_URL',
            'https://llm.api.cloud.yandex.net/foundationModels/v1/completion',
        ).strip()

        if not folder_id or (not api_key and not iam_token):
            raise LLMUnavailableError('Не заданы YANDEX_FOLDER_ID или ключ/токен YandexGPT.')

        auth_header = f'Api-Key {api_key}' if api_key else f'Bearer {iam_token}'
        payload = {
            'modelUri': f'gpt://{folder_id}/{model_name}',
            'completionOptions': {
                'stream': False,
                'temperature': 0.3,
                'maxTokens': max_tokens,
            },
            'messages': [
                {'role': 'system', 'text': system_prompt},
                {'role': 'user', 'text': user_prompt},
            ],
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={
                'Content-Type': 'application/json',
                'Authorization': auth_header,
            },
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                raw_body = json.loads(resp.read().decode('utf-8'))
            return str(raw_body['result']['alternatives'][0]['message']['text']).strip()
        except (
            urllib.error.URLError,
            urllib.error.HTTPError,
            TimeoutError,
            OSError,
            KeyError,
            IndexError,
            TypeError,
            json.JSONDecodeError,
        ) as exc:
            raise LLMUnavailableError('Ошибка запроса микрошага к YandexGPT.') from exc

    if provider in ('openai', 'openai_compatible'):
        api_key = os.getenv('LLM_API_KEY', '').strip()
        api_url = os.getenv(
            'LLM_API_URL', 'https://api.openai.com/v1/chat/completions'
        ).strip()
        model = os.getenv('LLM_MODEL', 'gpt-4o-mini').strip()

        if not api_key:
            raise LLMUnavailableError('Не задан ключ LLM_API_KEY.')

        body = json.dumps({
            'model': model,
            'messages': [
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': user_prompt},
            ],
            'temperature': 0.3,
            'max_tokens': max_tokens,
        }).encode('utf-8')
        req = urllib.request.Request(
            api_url,
            data=body,
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {api_key}',
            },
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                payload = json.loads(resp.read().decode('utf-8'))
            return str(payload['choices'][0]['message']['content']).strip()
        except (
            urllib.error.URLError,
            urllib.error.HTTPError,
            TimeoutError,
            OSError,
            KeyError,
            IndexError,
            TypeError,
            json.JSONDecodeError,
        ) as exc:
            raise LLMUnavailableError('Ошибка запроса микрошага к LLM.') from exc

    raise LLMUnavailableError(f'Неизвестный провайдер LLM_PROVIDER: {provider}')

def suggest_first_step(task_title: str, reason: str) -> dict:
    clean_title = (task_title or 'задачу').strip()
    clean_reason = (reason or '').strip()

    presets = {
        'too_hard': 'Разбей дело на крошечный кусочек на 2–3 минуты — без спешки и идеала.',
        'too_boring': 'Поставь таймер на 5 минут и сделай только самую простую часть.',
        'dont_know_where_to_start': (
            f'Подготовь всё нужное для «{clean_title}» и сделай самое первое маленькое действие.'
        ),
        'no_energy': 'Сделай микрошаг на 1–2 минуты в комфортном темпе, остальное можно позже.',
        'afraid_not_to_make_it': (
            'Сделай первый маленький заход на 5 минут — не обязательно сразу идеально.'
        ),
    }

    fallback_title = presets.get(
        clean_reason,
        f'Начни «{clean_title}» с самого маленького шага на 2 минуты.',
    )

    step_title = fallback_title
    try:
        reason_label = clean_reason if clean_reason in ALLOWED_REASONS else 'не указана'
        user_prompt = (
            f'Задача: {clean_title}\n'
            f'Почему сложно начать: {reason_label}'
        )
        raw_step = _call_llm_text(SYSTEM_FIRST_STEP_PROMPT, user_prompt, max_tokens=120)
        cleaned_step = _clean_first_step_text(raw_step)
        if cleaned_step:
            step_title = cleaned_step
    except Exception:
        step_title = fallback_title

    return {
        'step': {
            'title': step_title[:255],
            'estimate_min': 2,
        },
        'message': 'Давай начнём с самого маленького.',
        'saved': False,
    }
