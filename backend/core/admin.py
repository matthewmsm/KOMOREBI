from django.contrib import admin

from .models import (
    FocusSession, GardenLevel, Item, Preferences, Profile,
    RewardRule, Task, Transaction, UserItem, Wallet,
)

@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'user', 'parent', 'status', 'difficulty')
    list_filter = ('status', 'difficulty')

@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ('key', 'name', 'price', 'growth_days', 'min_garden_level')

@admin.register(RewardRule)
class RewardRuleAdmin(admin.ModelAdmin):
    list_display = ('action', 'difficulty', 'amount', 'daily_limit')

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'amount', 'reason', 'created_at')

admin.site.register([GardenLevel, Profile, FocusSession, Wallet, UserItem, Preferences])