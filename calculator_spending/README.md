# 🧮 Calculator Spending — Калькулятор расходов

Веб-приложение для распределения общих расходов между участниками поездки/мероприятия.

> Представьте, что после поездки один человек оплатил отель, другой — такси, а третий — ужин. Кто кому сколько должен?

## 🚀 Возможности

- ✅ Создание поездок/мероприятий
- ✅ Добавление участников
- ✅ Учёт расходов с категориями (отель, транспорт, еда, развлечения)
- ✅ Автоматический расчёт долгов (кто кому сколько должен)
- ✅ Минимизация количества переводов
- ✅ REST API (Django REST Framework)
- ✅ Админ-панель Django

## 🛠 Стек технологий

| Компонент | Технология |
|-----------|-----------|
| Backend | Python 3.10+, Django 4.2+ |
| API | Django REST Framework |
| База данных | PostgreSQL 14+ |
| WSGI | Gunicorn |
| Reverse Proxy | Nginx |
| ОС | Ubuntu 22.04 |

## 📁 Структура проекта

```
calculator_spending/
├── venv/                          # Виртуальное окружение
├── .env                           # Переменные окружения
├── .gitignore
├── requirements.txt               # Python зависимости
├── manage.py                      # Точка входа Django
├
├── config/                        # Настройки проекта
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── apps/
│   ├── core/                      # Основное приложение
│   │   ├── models.py              # Trip, Participant, Expense, Debt
│   │   ├── views.py               # ViewSets (CRUD + расчёт)
│   │   ├── serializers.py         # DRF сериализаторы
│   │   ├── services.py            # ExpenseCalculator
│   │   ├── urls.py
│   │   ├── admin.py
│   │   └── tests.py
│   └── users/                     # Аутентификация
│       ├── views.py               # register, login, logout
│       ├── serializers.py
│       └── urls.py
├── deploy/                        # Конфигурация сервера
│   ├── calculator_spending.service  # Systemd unit
│   └── nginx.conf                   # Nginx config
└── logs/                          # Логи приложения
```

## 📦 Установка и запуск

### Быстрый старт (разработка)

```bash
# 1. Клонировать проект
cd /home/cubinez85
git clone <repo-url> calculator_spending
cd calculator_spending

# 2. Создать виртуальное окружение
python3 -m venv venv
source venv/bin/activate

# 3. Установить зависимости
pip install -r requirements.txt

# 4. Настроить .env
cp .env.example .env
nano .env  # Указать параметры БД

# 5. Миграции
python manage.py makemigrations --noinput
python manage.py migrate --noinput
python manage.py collectstatic --noinput

# 6. Создать суперпользователя
python manage.py createsuperuser

# 7. Запустить сервер разработки
python manage.py runserver 8000
```

### Развёртывание на сервере (Ubuntu 22.04)

```bash
# Автоматическое развёртывание
sudo chmod +x deploy.sh
sudo ./deploy.sh
```

Скрипт выполнит:
1. Установку системных зависимостей (Python, PostgreSQL, Nginx)
2. Создание базы данных
3. Настройку виртуального окружения
4. Установку Python-пакетов
5. Миграции Django
6. Настройку systemd (Gunicorn на порту 8093)
7. Настройку Nginx (порт 80 → прокси на 8093)
8. Настройку firewall (UFW)

## 🔌 API Endpoints

### Аутентификация
| Метод | URL | Описание |
|-------|-----|----------|
| POST | `/api/auth/register/` | Регистрация |
| POST | `/api/auth/login/` | Вход (получить токен) |
| POST | `/api/auth/logout/` | Выход |
| GET | `/api/auth/profile/` | Текущий профиль |

### Поездки
| Метод | URL | Описание |
|-------|-----|----------|
| GET | `/api/trips/` | Список поездок |
| POST | `/api/trips/` | Создать поездку |
| GET | `/api/trips/{id}/` | Детали поездки |
| PUT | `/api/trips/{id}/` | Обновить |
| DELETE | `/api/trips/{id}/` | Удалить |
| GET | `/api/trips/{id}/settlement/` | **Расчёт долгов** |
| GET | `/api/trips/{id}/summary/` | Сводка |

### Участники
| Метод | URL | Описание |
|-------|-----|----------|
| GET | `/api/trips/{id}/participants/` | Список участников |
| POST | `/api/trips/{id}/participants/` | Добавить участника |

### Расходы
| Метод | URL | Описание |
|-------|-----|----------|
| GET | `/api/trips/{id}/expenses/` | Список расходов |
| POST | `/api/trips/{id}/expenses/` | Добавить расход |
| GET | `/api/expenses/{id}/` | Детали расхода |

## 📋 Пример использования

### 1. Регистрация и вход
```bash
# Регистрация
curl -k -X POST https://calculator-spending.cubinez.ru/api/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{"username":"user1","password":"pass1234","password_confirm":"pass1234","email":"user@example.com"}'

# Вход
curl -k -X POST https://calculator-spending.cubinez.ru/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username":"user1","password":"pass1234"}'
# Ответ: {"token": "abc123..."}
```

### 2. Создать поездку
```bash
curl -k -X POST https://calculator-spending.cubinez.ru/api/trips/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Token 422cca860e999c482784c4659a13f8cdaf8c1c50" \
  -d '{"name":"Поездка в Сочи 2024","description":"Отпуск на море"}'
```

🔍 Проверьте актуальный список поездок
Чтобы не гадать, какой id сейчас у поездки:

curl -k https://calculator-spending.cubinez.ru/api/trips/ \
  -H "Authorization: Token 422cca860e999c482784c4659a13f8cdaf8c1c50"

### 3. Добавить участников
```bash
curl -k -X POST https://calculator-spending.cubinez.ru/api/trips/1/participants/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Token 422cca860e999c482784c4659a13f8cdaf8c1c50" \
  -d '{"name":"Алексей"}'

curl -k -X POST https://calculator-spending.cubinez.ru/api/trips/1/participants/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Token 422cca860e999c482784c4659a13f8cdaf8c1c50" \
  -d '{"name":"Мария"}'

curl -k -X POST https://calculator-spending.cubinez.ru/api/trips/1/participants/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Token 422cca860e999c482784c4659a13f8cdaf8c1c50" \
  -d '{"name":"Дмитрий"}'
```

### 4. Добавить расходы
```bash
# Алексей оплатил отель — 15 000 ₽
curl -k -X POST https://calculator-spending.cubinez.ru/api/trips/1/expenses/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Token 422cca860e999c482784c4659a13f8cdaf8c1c50" \
  -d '{"description":"Отель 3 ночи","amount":"15000.00","paid_by":1,"category":"hotel","participants":[1,2,3],"date":"2024-07-01"}'

# Мария оплатила такси — 3 500 ₽
curl -k -X POST https://calculator-spending.cubinez.ru/api/trips/1/expenses/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Token 422cca860e999c482784c4659a13f8cdaf8c1c50" \
  -d '{"description":"Такси аэропорт-отель","amount":"3500.00","paid_by":2,"category":"transport","participants":[1,2,3],"date":"2024-07-01"}'

# Дмитрий оплатил ужин — 7 200 ₽
curl -k -X POST https://calculator-spending.cubinez.ru/api/trips/1/expenses/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Token 422cca860e999c482784c4659a13f8cdaf8c1c50" \
  -d '{"description":"Ужин в ресторане","amount":"7200.00","paid_by":3,"category":"food","participants":[1,2,3],"date":"2024-07-02"}'
```

### 5. Рассчитать долги

curl -k -X POST https://calculator-spending.cubinez.ru/api/trips/1/calculate_and_save/ 
  -H "Authorization: Token 422cca860e999c482784c4659a13f8cdaf8c1c50"

## ⚙️ Конфигурация сервера

### Архитектура
```
Internet → Nginx (:80) → Gunicorn (:8093) → Django
```

### Порты
| Сервис | Порт |
|--------|------|
| Nginx | 80 (вход) |
| Gunicorn | 8093 (внутренний) |
| PostgreSQL | 5432 |

### Systemd
```bash
# Статус
sudo systemctl status calculator_spending

# Перезапуск
sudo systemctl restart calculator_spending

# Логи
sudo journalctl -u calculator_spending -f
```

## 🧪 Тесты

```bash
# Запустить все тесты
python manage.py test

# Тесты с подробным выводом
python manage.py test apps.core --verbosity=2
```

## 🔒 Безопасность (Production)

- [ ] Установить `DEBUG=False` в `.env`
- [ ] Сгенерировать новый `SECRET_KEY`
- [ ] Настроить SSL/HTTPS (certbot)
- [ ] Ограничить `ALLOWED_HOSTS`
- [ ] Настроить CORS для конкретного домена
- [ ] Firewall: открыть только 80, 443, 22

# после упаковки в docker:
Примените миграции внутри контейнера web:
docker compose exec web python manage.py migrate

Создайте суперпользователя :
docker compose exec web python manage.py createsuperuser

Соберите статику
docker compose exec web python manage.py collectstatic --noinput
