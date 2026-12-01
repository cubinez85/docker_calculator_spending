from django.db import models
from django.conf import settings


class Trip(models.Model):
    """Поездка/мероприятие — группирует расходы и участников."""
    name = models.CharField(max_length=200, verbose_name="Название поездки")
    description = models.TextField(blank=True, verbose_name="Описание")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='trips',
        verbose_name="Создатель"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Поездка"
        verbose_name_plural = "Поездки"
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    @property
    def total_expenses(self):
        """Общая сумма всех расходов по поездке."""
        result = self.expenses.aggregate(total=models.Sum('amount'))
        return result['total'] or 0

    @property
    def participants_count(self):
        return self.participants.count()


class Participant(models.Model):
    """Участник поездки."""
    name = models.CharField(max_length=100, verbose_name="Имя участника")
    email = models.EmailField(blank=True, verbose_name="Email")
    trip = models.ForeignKey(
        Trip,
        on_delete=models.CASCADE,
        related_name='participants',
        verbose_name="Поездка"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Участник"
        verbose_name_plural = "Участники"
        unique_together = ['name', 'trip']
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.trip.name})"

    @property
    def total_paid(self):
        """Общая сумма, которую участник заплатил."""
        result = self.expenses.aggregate(total=models.Sum('amount'))
        return result['total'] or 0

    @property
    def total_share(self):
        """Общая доля участника (сколько он должен по всем расходам)."""
        result = self.expense_shares.aggregate(total=models.Sum('share'))
        return result['total'] or 0

    @property
    def balance(self):
        """Баланс: положительный = ему должны, отрицательный = он должен."""
        return self.total_paid - self.total_share


class Expense(models.Model):
    """Расход — кто заплатил, сколько, за что."""
    CATEGORY_CHOICES = [
        ('hotel', 'Отель'),
        ('transport', 'Транспорт'),
        ('food', 'Еда'),
        ('entertainment', 'Развлечения'),
        ('shopping', 'Покупки'),
        ('other', 'Другое'),
    ]

    trip = models.ForeignKey(
        Trip,
        on_delete=models.CASCADE,
        related_name='expenses',
        verbose_name="Поездка"
    )
    description = models.CharField(max_length=300, verbose_name="Описание")
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Сумма"
    )
    paid_by = models.ForeignKey(
        Participant,
        on_delete=models.CASCADE,
        related_name='expenses',
        verbose_name="Кто оплатил"
    )
    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default='other',
        verbose_name="Категория"
    )
    participants = models.ManyToManyField(
        Participant,
        through='ExpenseParticipant',
        related_name='shared_expenses',
        verbose_name="Участники расхода"
    )
    date = models.DateField(verbose_name="Дата расхода")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Расход"
        verbose_name_plural = "Расходы"
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.description} — {self.amount}₽ ({self.paid_by.name})"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Автоматически пересчитываем доли участников (равные)
        self._recalculate_shares()

    def _recalculate_shares(self):
        """Пересчитывает равные доли для всех участников расхода."""
        participants = self.expenseparticipant_set.all()
        count = participants.count()
        if count > 0:
            share = (self.amount / count).quantize(
                __import__('decimal').Decimal('0.01')
            )
            for ep in participants:
                ep.share = share
                ep.save(update_fields=['share'])


class ExpenseParticipant(models.Model):
    """Связь расхода с участниками (кто участвовал в данном расходе)."""
    expense = models.ForeignKey(
        Expense,
        on_delete=models.CASCADE,
        related_name='expenseparticipant_set'
    )
    participant = models.ForeignKey(
        Participant,
        on_delete=models.CASCADE,
        related_name='expense_shares'
    )
    share = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name="Доля участника"
    )

    class Meta:
        verbose_name = "Участник расхода"
        verbose_name_plural = "Участники расхода"
        unique_together = ['expense', 'participant']

    def __str__(self):
        return f"{self.participant.name} — {self.share}₽ ({self.expense.description})"


class Debt(models.Model):
    """Результат расчёта долгов (кто кому сколько должен)."""
    trip = models.ForeignKey(
        Trip,
        on_delete=models.CASCADE,
        related_name='debts',
        verbose_name="Поездка"
    )
    debtor = models.ForeignKey(
        Participant,
        on_delete=models.CASCADE,
        related_name='debts_as_debtor',
        verbose_name="Должник"
    )
    creditor = models.ForeignKey(
        Participant,
        on_delete=models.CASCADE,
        related_name='debts_as_creditor',
        verbose_name="Кредитор"
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Сумма долга"
    )
    is_settled = models.BooleanField(default=False, verbose_name="Погашен")
    calculated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Долг"
        verbose_name_plural = "Долги"

    def __str__(self):
        return f"{self.debtor.name} → {self.creditor.name}: {self.amount}₽"
