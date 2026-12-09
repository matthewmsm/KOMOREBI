from django.urls import path
from . import views

urlpatterns = [
    path('auth/register/', views.register),
    path('auth/login/', views.login),
    path('me/', views.me),
    path('tasks/', views.tasks),
    path('tasks/bulk/', views.tasks_bulk),
    path('tasks/<int:task_id>/', views.task_detail),
    path('tasks/<int:task_id>/start/', views.task_start),
    path('tasks/<int:task_id>/complete/', views.task_complete),
    path('ai/parse/', views.ai_parse),
    path('ai/first-step/', views.ai_first_step),
    path('sessions/', views.sessions_create),
    path('sessions/<int:session_id>/finish/', views.session_finish),
    path('wallet/', views.wallet),
    path('wallet/transactions/', views.wallet_transactions),
    path('items/', views.items),
    path('garden/', views.garden),
    path('garden/items/', views.garden_items_create),
    path('preferences/', views.preferences),
    path('visit/', views.visit),
    path('garden/items/<int:garden_item_id>/move/', views.garden_item_move),
]