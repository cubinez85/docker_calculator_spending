from django.contrib import admin, messages
from .models import Trip, Participant, Expense, ExpenseParticipant, Debt
from decimal import Decimal, ROUND_DOWN
from .services import ExpenseCalculator


class ParticipantInline(admin.TabularInline):
    model = Participant
    extra = 0


class ExpenseParticipantInline(admin.TabularInline):
    model = ExpenseParticipant
    extra = 1
    fields = ['participant', 'share']
    readonly_fields = ['share']   # share нельзя редактировать вручную


@admin.register(Trip)
class TripAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_by', 'participants_count', 'total_expenses', 'created_at']
    list_filter = ['created_at']
    search_fields = ['name', 'description']
    inlines = [ParticipantInline]
    actions = ['calculate_debts']

    @admin.action(description='Рассчитать долги для выбранных поездок')
    def calculate_debts(self, request, queryset):
        total_created = 0
        for trip in queryset:
            debts = ExpenseCalculator.save_settlement(trip)
            total_created += len(debts)
            self.message_user(
                request,
                f'«{trip.name}»: создано долгов {len(debts)}',
                messages.SUCCESS,
            )
        if total_created == 0:
            self.message_user(
                request,
                'Долги не созданы — проверьте, что у поездок есть расходы и участники.',
                messages.WARNING,
            )

@admin.register(Participant)
class ParticipantAdmin(admin.ModelAdmin):
    list_display = ['name', 'trip', 'email', 'total_paid', 'balance']
    list_filter = ['trip']
    search_fields = ['name', 'email']



@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ['description', 'amount', 'paid_by', 'category', 'trip', 'date']
    list_filter = ['category', 'trip', 'date']
    search_fields = ['description']
    inlines = [ExpenseParticipantInline]

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        expense = form.instance
        participants = list(expense.expenseparticipant_set.all())
        if not participants:
            return

        count = len(participants)
        total = expense.amount
        # Базовая доля — округляем вниз до копеек
        base = (total / count).quantize(Decimal('0.01'), rounding=ROUND_DOWN)
        # Остаток от деления (в копейках) распределяем на первых участников
        remainder = total - base * count
        remainder_cents = int((remainder * 100).to_integral_value())

        for i, ep in enumerate(participants):
            share = base
            if i < remainder_cents:
                share += Decimal('0.01')
            ep.share = share
            ep.save(update_fields=['share'])

@admin.register(ExpenseParticipant)
class ExpenseParticipantAdmin(admin.ModelAdmin):
    list_display = ['participant', 'expense', 'share']
    list_filter = ['expense__trip']


@admin.register(Debt)
class DebtAdmin(admin.ModelAdmin):
    list_display = ['id', 'debtor', 'creditor', 'amount', 'trip', 'is_settled', 'calculated_at']
    list_filter = ['trip', 'is_settled']
    list_editable = ['is_settled']
    search_fields = ['debtor__name', 'creditor__name']
    ordering = ['-calculated_at']
    readonly_fields = ['calculated_at']
    date_hierarchy = 'calculated_at'
