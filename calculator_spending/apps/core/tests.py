from decimal import Decimal
from django.test import TestCase
from django.contrib.auth.models import User
from .models import Trip, Participant, Expense, ExpenseParticipant
from .services import ExpenseCalculator


class ExpenseCalculatorTestCase(TestCase):
    """
    Тесты для сервиса расчёта расходов.
    
    Сценарий:
    - Алексей оплатил отель — 15 000 ₽
    - Мария оплатила такси — 3 500 ₽
    - Дмитрий оплатил ужин — 7 200 ₽
    - Все трое участвовали во всех расходах
    """

    def setUp(self):
        """Создаём тестовые данные."""
        self.user = User.objects.create_user(
            username='testuser', password='testpass123'
        )
        self.trip = Trip.objects.create(
            name='Поездка в Сочи 2024',
            description='Отпуск на море',
            created_by=self.user
        )
        self.alexey = Participant.objects.create(
            name='Алексей', trip=self.trip
        )
        self.maria = Participant.objects.create(
            name='Мария', trip=self.trip
        )
        self.dmitry = Participant.objects.create(
            name='Дмитрий', trip=self.trip
        )

    def _create_expense(self, description, amount, paid_by, participants):
        """Хелпер для создания расхода."""
        expense = Expense.objects.create(
            trip=self.trip,
            description=description,
            amount=Decimal(str(amount)),
            paid_by=paid_by,
            category='other',
            date='2024-07-01'
        )
        for p in participants:
            ExpenseParticipant.objects.create(
                expense=expense,
                participant=p,
                share=Decimal('0')
            )
        # Пересчитываем доли
        expense._recalculate_shares()
        return expense

    def test_trip_creation(self):
        """Тест создания поездки."""
        self.assertEqual(self.trip.name, 'Поездка в Сочи 2024')
        self.assertEqual(self.trip.participants.count(), 3)

    def test_expense_creation(self):
        """Тест создания расхода."""
        expense = self._create_expense(
            'Отель 3 ночи', 15000, self.alexey,
            [self.alexey, self.maria, self.dmitry]
        )
        self.assertEqual(expense.amount, Decimal('15000'))
        self.assertEqual(expense.paid_by, self.alexey)
        # Доля каждого = 15000 / 3 = 5000
        for ep in expense.expenseparticipant_set.all():
            self.assertEqual(ep.share, Decimal('5000.00'))

    def test_balances_calculation(self):
        """
        Тест расчёта балансов.
        
        Алексей: заплатил 15000, должен 5000+1166.67+2400 = 8566.67
                 баланс = 15000 - 8566.67 = +6433.33
        Мария:   заплатила 3500, должна 8566.67
                 баланс = 3500 - 8566.67 = -5066.67
        Дмитрий: заплатил 7200, должен 8566.67
                 баланс = 7200 - 8566.67 = -1366.67
        """
        # Алексей — отель 15000
        self._create_expense(
            'Отель', 15000, self.alexey,
            [self.alexey, self.maria, self.dmitry]
        )
        # Мария — такси 3500
        self._create_expense(
            'Такси', 3500, self.maria,
            [self.alexey, self.maria, self.dmitry]
        )
        # Дмитрий — ужин 7200
        self._create_expense(
            'Ужин', 7200, self.dmitry,
            [self.alexey, self.maria, self.dmitry]
        )

        balances = ExpenseCalculator.calculate_balances(self.trip)
        
        # Алексей должен получить обратно
        self.assertEqual(balances[self.alexey.id], Decimal('6433.33'))
        # Мария должна
        self.assertEqual(balances[self.maria.id], Decimal('-5066.67'))
        # Дмитрий должен
        self.assertEqual(balances[self.dmitry.id], Decimal('-1366.67'))

    def test_minimal_transactions(self):
        """
        Тест минимальных транзакций.
        
        Ожидаем:
        - Мария → Алексей: 5066.67
        - Дмитрий → Алексей: 1366.67
        """
        self._create_expense('Отель', 15000, self.alexey,
                             [self.alexey, self.maria, self.dmitry])
        self._create_expense('Такси', 3500, self.maria,
                             [self.alexey, self.maria, self.dmitry])
        self._create_expense('Ужин', 7200, self.dmitry,
                             [self.alexey, self.maria, self.dmitry])

        transactions = ExpenseCalculator.calculate_minimal_transactions(self.trip)
        
        # Должно быть ровно 2 транзакции
        self.assertEqual(len(transactions), 2)
        
        # Обе транзакции идут Алексею (он кредитор)
        for t in transactions:
            self.assertEqual(t['to'], self.alexey)

    def test_trip_summary(self):
        """Тест полной сводки по поездке."""
        self._create_expense('Отель', 15000, self.alexey,
                             [self.alexey, self.maria, self.dmitry])
        self._create_expense('Такси', 3500, self.maria,
                             [self.alexey, self.maria, self.dmitry])
        self._create_expense('Ужин', 7200, self.dmitry,
                             [self.alexey, self.maria, self.dmitry])

        summary = ExpenseCalculator.get_trip_summary(self.trip)
        
        self.assertEqual(summary['trip'], 'Поездка в Сочи 2024')
        self.assertEqual(summary['total_expenses'], Decimal('25700.00'))
        self.assertEqual(summary['per_person'], Decimal('8566.67'))
        self.assertEqual(summary['participants_count'], 3)
        self.assertEqual(len(summary['transactions']), 2)

    def test_equal_split(self):
        """Тест равного распределения — все должны 0."""
        # Все заплатили поровну
        self._create_expense('Расход 1', 3000, self.alexey,
                             [self.alexey, self.maria, self.dmitry])
        self._create_expense('Расход 2', 3000, self.maria,
                             [self.alexey, self.maria, self.dmitry])
        self._create_expense('Расход 3', 3000, self.dmitry,
                             [self.alexey, self.maria, self.dmitry])

        transactions = ExpenseCalculator.calculate_minimal_transactions(self.trip)
        
        # Никто никому не должен
        self.assertEqual(len(transactions), 0)

    def test_partial_participants(self):
        """Тест расхода не на всех участников."""
        # Алексей и Мария пошли в кафе, Дмитрий остался
        self._create_expense('Кафе', 2000, self.alexey,
                             [self.alexey, self.maria])

        balances = ExpenseCalculator.calculate_balances(self.trip)
        
        # Алексей: заплатил 2000, доля 1000 → баланс +1000
        self.assertEqual(balances[self.alexey.id], Decimal('1000.00'))
        # Мария: заплатила 0, доля 1000 → баланс -1000
        self.assertEqual(balances[self.maria.id], Decimal('-1000.00'))
        # Дмитрий: не участвовал → баланс 0
        self.assertEqual(balances[self.dmitry.id], Decimal('0.00'))

    def test_save_settlement(self):
        """Тест сохранения расчёта в БД."""
        self._create_expense('Отель', 15000, self.alexey,
                             [self.alexey, self.maria, self.dmitry])
        self._create_expense('Такси', 3500, self.maria,
                             [self.alexey, self.maria, self.dmitry])
        self._create_expense('Ужин', 7200, self.dmitry,
                             [self.alexey, self.maria, self.dmitry])

        debts = ExpenseCalculator.save_settlement(self.trip)
        
        self.assertEqual(len(debts), 2)
        self.assertEqual(self.trip.debts.count(), 2)
