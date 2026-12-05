from django.urls import path

from . import views

urlpatterns = [
    # пользователь
    path('auth/register/', views.register),
    path('auth/login/', views.login),
    path('me/', views.me),
    # задачи
    path('tasks/', views.tasks),
    path('tasks/bulk/', views.tasks_bulk),
    path('tasks/<int:task_id>/', views.task_detail),
    path('tasks/<int:task_id>/start/', views.task_start),
    path('tasks/<int:task_id>/complete/', views.task_complete),
    # ИИ
    path('ai/parse/', views.ai_parse),
    path('ai/first-step/', views.ai_first_step),
    # сессии таймера
    path('sessions/', views.sessions_create),
    path('sessions/<int:session_id>/finish/', views.session_finish),
    # кошелёк
    path('wallet/', views.wallet),
    path('wallet/transactions/', views.wallet_transactions),
    # сад
    path('items/', views.items),
    path('garden/', views.garden),
    path('garden/items/', views.garden_items_create),
    # настройки и возвращение
    path('preferences/', views.preferences),
    path('visit/', views.visit),
]
