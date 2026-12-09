# KOMOREBI
Наш проект – геймифицированный ИИ-планировщик, в котором пользователь выращивает собственный уютный сад. Название отсылает к японскому слову про солнечный свет, пробивающийся сквозь листву.
Работает это так: студент пишет или наговаривает все дела одним сообщением (например, "ой, завтра контрольная по непре, ещё надо бы приготовить покушать что-нибудь, ааа мы и с подругой в 18:30 подговаривались встретиться. образ бы собрать, не знаю"), а LLM выделяет из него задачи, сроки и примерную длительность, предлагая маленькие первые шаги. Сервер проверяет ответ модели в строгой JSON-схеме, а обычный код сверяет, помещается ли план в день. Задачи становятся квестами в журнале, а выполненные действия открывают новые элементы сада. Все данные хранятся в базе, чтобы подстраивать рекомендации под конкретного человека.

## Стек
Django + Django REST Framework, PostgreSQL, React, Phaser (в разработке).

## Структура
- `backend/` — сервер на Django
- `frontend/` — интерфейс и игра
- `docs/` — документация
- `assets/` — графика

## Запуск бэкенда
Нужны: Git, Python 3.10+, Docker Desktop.

1. `git clone <ссылка на репозиторий>`, `cd KOMOREBI`, `git checkout dev`
2. `docker compose up -d` (запускает PostgreSQL)
♥ Переход в PyCharm ♥ 
3. `cd backend` (или прописываем полный путь)
4. `python -m venv .venv` (или `py -m venv .venv`, если не работает прошлая команда)
5. Активировать: `.venv\Scripts\activate` (Windows) или `source .venv/bin/activate` (Mac/Linux)
6. `pip install -r requirements.txt`
7. Скопировать `.env.example` в `.env` (`copy .env.example .env` на Windows)
8. `python manage.py migrate`
9. `python manage.py createsuperuser`
10. `python manage.py runserver`

Админка: http://127.0.0.1:8000/admin
На сервере присутствуют адреса-заглушки по docs/api.md.

## Ссылка на игровую экономику
https://docs.google.com/spreadsheets/d/18T-RJDCUBD4Z74yI-TQTuYIo08vd5vMq8_bGDaDzq24/edit?gid=0#gid=0

## Ссылка на стайл-гайды и макеты
https://www.figma.com/design/HBft3Oz7XIOTBn1PTfrNTU/Komorebi?node-id=0-1&p=f&t=W2XfccrMdWMqpfyp-0

## Ветки
`main` — стабильная версия, `dev` — общая разработка, остальные ветки личные.
