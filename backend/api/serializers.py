from rest_framework import serializers
from core.models import FocusSession, Item, Preferences, Task, Transaction

class StepSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = [
            'id',
            'parent',
            'title',
            'status',
            'difficulty',
            'estimate_min',
            'due_date',
            'started_at',
            'completed_at',
        ]
        read_only_fields = ['id', 'started_at', 'completed_at']

class TaskSerializer(serializers.ModelSerializer):
    steps = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = [
            'id',
            'parent',
            'title',
            'status',
            'difficulty_ai',
            'difficulty',
            'estimate_min',
            'due_date',
            'created_at',
            'started_at',
            'completed_at',
            'steps',
        ]
        read_only_fields = ['id', 'created_at', 'started_at', 'completed_at', 'steps']

    def get_steps(self, obj: Task):
        children = Task.objects.filter(parent=obj).order_by('id')
        return StepSerializer(children, many=True).data

class FocusSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = FocusSession
        fields = [
            'id',
            'task',
            'duration_min',
            'energy',
            'started_at',
            'finished_at',
            'helped',
        ]
        read_only_fields = ['id', 'started_at', 'finished_at']

class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = [
            'id',
            'amount',
            'reason',
            'task',
            'created_at',
        ]

class ItemSerializer(serializers.ModelSerializer):
    owned_count = serializers.SerializerMethodField()

    class Meta:
        model = Item
        fields = [
            'id',
            'key',
            'name',
            'price',
            'growth_days',
            'min_garden_level',
            'owned_count',
        ]

    def get_owned_count(self, obj: Item) -> int:
        owned_map = self.context.get('owned_count_map') or {}
        return int(owned_map.get(obj.id, 0))

class PreferencesSerializer(serializers.ModelSerializer):
    class Meta:
        model = Preferences
        fields = [
            'reminders_enabled',
            'adaptation_enabled',
            'preferred_session_min',
        ]
