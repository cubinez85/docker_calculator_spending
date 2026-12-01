from rest_framework import serializers
from .models import Trip, Participant, Expense, ExpenseParticipant, Debt


class ParticipantSerializer(serializers.ModelSerializer):
    total_paid = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True
    )
    balance = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True
    )

    class Meta:
        model = Participant
        fields = ['id', 'name', 'email', 'trip', 'total_paid', 'balance', 'created_at']
        read_only_fields = ['created_at']


class ParticipantCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания участника (trip передаётся через URL)."""

    class Meta:
        model = Participant
        fields = ['id', 'name', 'email']


class ExpenseParticipantSerializer(serializers.ModelSerializer):
    participant_name = serializers.CharField(
        source='participant.name', read_only=True
    )

    class Meta:
        model = ExpenseParticipant
        fields = ['id', 'participant', 'participant_name', 'share']
        read_only_fields = ['share']


class ExpenseSerializer(serializers.ModelSerializer):
    paid_by_name = serializers.CharField(
        source='paid_by.name', read_only=True
    )
    participants_detail = ExpenseParticipantSerializer(
        source='expenseparticipant_set', many=True, read_only=True
    )

    class Meta:
        model = Expense
        fields = [
            'id', 'trip', 'description', 'amount', 'paid_by', 'paid_by_name',
            'category', 'participants', 'participants_detail', 'date',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class ExpenseCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания расхода."""
    participants = serializers.PrimaryKeyRelatedField(
        queryset=Participant.objects.all(),
        many=True
    )

    class Meta:
        model = Expense
        fields = [
            'id', 'description', 'amount', 'paid_by',
            'category', 'participants', 'date'
        ]

    def create(self, validated_data):
        participants = validated_data.pop('participants')
        trip = self.context.get('trip')
        expense = Expense.objects.create(trip=trip, **validated_data)
        
        for participant in participants:
            ExpenseParticipant.objects.create(
                expense=expense,
                participant=participant,
                share=0  # будет пересчитано в save() модели
            )
        
        # Пересчитываем доли
        expense._recalculate_shares()
        return expense


class TripSerializer(serializers.ModelSerializer):
    participants = ParticipantSerializer(many=True, read_only=True)
    total_amount = serializers.SerializerMethodField()
    participants_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Trip
        fields = [
            'id', 'name', 'description', 'participants',
            'total_amount', 'participants_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']

    def get_total_amount(self, obj):
        return str(obj.total_expenses)


class TripCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания поездки."""

    class Meta:
        model = Trip
        fields = ['id', 'name', 'description']

    def create(self, validated_data):
        user = self.context['request'].user
        validated_data['created_by'] = user
        return super().create(validated_data)


class SettlementTransactionSerializer(serializers.Serializer):
    """Сериализатор одной транзакции в расчёте долгов."""
    from_participant = serializers.CharField(source='from')
    to_participant = serializers.CharField(source='to')
    amount = serializers.DecimalField(max_digits=10, decimal_places=2)


class SettlementSerializer(serializers.Serializer):
    """Сериализатор для результата расчёта долгов."""
    trip = serializers.CharField()
    total_expenses = serializers.DecimalField(max_digits=10, decimal_places=2)
    per_person = serializers.DecimalField(max_digits=10, decimal_places=2)
    participants_count = serializers.IntegerField()
    balances = serializers.DictField()
    transactions = SettlementTransactionSerializer(many=True)


class DebtSerializer(serializers.ModelSerializer):
    debtor_name = serializers.CharField(source='debtor.name', read_only=True)
    creditor_name = serializers.CharField(source='creditor.name', read_only=True)

    class Meta:
        model = Debt
        fields = [
            'id', 'debtor', 'debtor_name', 'creditor', 'creditor_name',
            'amount', 'is_settled', 'calculated_at'
        ]
