from decimal import Decimal
from collections import defaultdict
from .models import Debt


class ExpenseCalculator:
    """
    Сервис для расчёта распределения расходов.
    
    Алгоритм:
    1. Для каждого расхода вычисляем долю каждого участника
    2. Считаем: сколько каждый заплатил - сколько каждый должен
    3. Определяем минимальное количество переводов между участниками
    """

    @staticmethod
    def calculate_balances(trip):
        """
        Рассчитывает баланс каждого участника.
        
        positive balance = участник заплатил больше своей доли (ему должны)
        negative balance = участник заплатил меньше своей доли (он должен)
        
        Returns:
            dict: {participant_id: Decimal balance}
        """
        participants = trip.participants.all()
        balances = {p.id: Decimal('0') for p in participants}
        
        for expense in trip.expenses.all().prefetch_related('expenseparticipant_set'):
            payer_id = expense.paid_by_id
            amount = expense.amount
            
            # Добавляем полную сумму тому, кто заплатил
            balances[payer_id] += amount
            
            # Вычитаем долю каждого участника
            for ep in expense.expenseparticipant_set.all():
                balances[ep.participant_id] -= ep.share
        
        return balances

    @staticmethod
    def calculate_minimal_transactions(trip):
        """
        Рассчитывает минимальное количество транзакций для урегулирования долгов.

        Использует жадный алгоритм:
        - Сортируем участников по балансу
        - Должники (отрицательный баланс) платят кредиторам (положительный баланс)

        Returns:
            list: [{'from': Participant, 'to': Participant, 'amount': Decimal}]
        """
        balances = ExpenseCalculator.calculate_balances(trip)
        participants = {p.id: p for p in trip.participants.all()}

        # Разделяем на должников и кредиторов
        debtors = []   # те, кто должен (баланс < 0)
        creditors = [] # те, кому должны (баланс > 0)

        for p_id, balance in balances.items():
            if balance < 0:
                debtors.append({'id': p_id, 'balance': abs(balance)})
            elif balance > 0:
                creditors.append({'id': p_id, 'balance': balance})

        # Сортируем по убыванию
        debtors.sort(key=lambda x: x['balance'], reverse=True)
        creditors.sort(key=lambda x: x['balance'], reverse=True)

        # Допуск для сравнения Decimal — половина копейки
        EPS = Decimal('0.005')

        transactions = []
        i, j = 0, 0

        while i < len(debtors) and j < len(creditors):
            debtor = debtors[i]
            creditor = creditors[j]

            transfer = min(debtor['balance'], creditor['balance'])

            # Округляем transfer до копеек, чтобы не тянуть бесконечные хвосты
            transfer = transfer.quantize(Decimal('0.01'))

            if transfer > 0:
                transactions.append({
                    'from': participants[debtor['id']],
                    'to': participants[creditor['id']],
                    'amount': transfer,
                })

            debtor['balance'] -= transfer
            creditor['balance'] -= transfer

            # Сравниваем с допуском, а не с нулём
            if abs(debtor['balance']) < EPS:
                i += 1
            if abs(creditor['balance']) < EPS:
                j += 1

        # Страховка: если после цикла остались ненулевые остатки,
        # добиваем их последней транзакцией (обычно это 1 копейка)
        if transactions and (i < len(debtors) or j < len(creditors)):
            leftover = Decimal('0')
            for d in debtors[i:]:
                leftover += d['balance']
            for c in creditors[j:]:
                leftover -= c['balance']

            if leftover != 0:
                # Добавляем остаток к последней транзакции (или создаём новую)
                # Проще всего — скорректировать последнюю транзакцию на разницу
                last = transactions[-1]
                # Найдём, кому и сколько не хватает
                # (в большинстве случаев это ровно 0.01)
                transactions[-1] = {
                    'from': last['from'],
                    'to': last['to'],
                    'amount': last['amount'] + abs(leftover),
                }

        return transactions

    @staticmethod
    def save_settlement(trip):
        """
        Сохраняет результат расчёта долгов в базу данных.
        Удаляет предыдущие расчёты для этой поездки.
        
        Returns:
            list: созданные объекты Debt
        """
        # Удаляем старые расчёты
        trip.debts.all().delete()
        
        transactions = ExpenseCalculator.calculate_minimal_transactions(trip)
        debts = []
        
        for t in transactions:
            debt = Debt.objects.create(
                trip=trip,
                debtor=t['from'],
                creditor=t['to'],
                amount=t['amount']
            )
            debts.append(debt)
        
        return debts

    @staticmethod
    def get_trip_summary(trip):
        """
        Возвращает полную сводку по поездке.
        
        Returns:
            dict: сводка с балансами, транзакциями и общей информацией
        """
        balances = ExpenseCalculator.calculate_balances(trip)
        participants = {p.id: p for p in trip.participants.all()}
        transactions = ExpenseCalculator.calculate_minimal_transactions(trip)
        
        total = trip.total_expenses
        count = trip.participants.count()
        per_person = (total / count).quantize(Decimal('0.01')) if count > 0 else Decimal('0')
        
        balances_formatted = {}
        for p_id, balance in balances.items():
            name = participants[p_id].name
            sign = '+' if balance >= 0 else ''
            balances_formatted[name] = f"{sign}{balance.quantize(Decimal('0.01'))}"
        
        return {
            'trip': trip.name,
            'total_expenses': total.quantize(Decimal('0.01')),
            'per_person': per_person,
            'participants_count': count,
            'balances': balances_formatted,
            'transactions': [
                {
                    'from': t['from'].name,
                    'to': t['to'].name,
                    'amount': str(t['amount'])
                }
                for t in transactions
            ]
        }
