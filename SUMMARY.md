# Краткое резюме: Реверс-инжиниринг Reddit API

## 🎯 Цель задания
Анализ API Reddit для извлечения данных о постах из /r/technology

## ✅ Выполненные задачи

### 1. Определение эндпоинтов ✅

**Найдены 3 способа доступа:**

| Метод | Endpoint | Авторизация | Rate Limit |
|-------|----------|-------------|------------|
| JSON API | `https://www.reddit.com/r/technology.json` | ❌ Не требуется | 60 req/min |
| OAuth2 API | `https://oauth.reddit.com/r/technology/hot` | ✅ Bearer token | 60 req/min |
| GraphQL | `https://gql.reddit.com/` | ✅ Session | Неизвестно |

**Рекомендация:** Использовать JSON API для простых задач, OAuth2 для стабильности.

---

### 2. Принцип авторизации ✅

**Без авторизации (JSON API):**
```bash
curl -H "User-Agent: python:app:v1.0 (by /u/username)" \
  https://www.reddit.com/r/technology.json
```

**С OAuth2:**
```bash
# 1. Получить токен
curl -X POST https://www.reddit.com/api/v1/access_token \
  -H "Authorization: Basic <base64(client_id:client_secret)>" \
  -d "grant_type=client_credentials"

# 2. Использовать токен
curl -H "Authorization: Bearer <token>" \
  https://oauth.reddit.com/r/technology/hot
```

**Критично:** User-Agent обязателен! Формат: `<platform>:<app>:<version> (by /u/<username>)`

---

### 3. Генерация токенов ✅

**OAuth2 Access Token:**
- **Метод:** Client Credentials Flow
- **Lifetime:** 3600 секунд (1 час)
- **Формат:** JWT (eyJhbGciOiJSUzI1NiIs...)
- **Получение:** POST `/api/v1/access_token` с Basic Auth

**Код получения:**
```python
import base64
import requests

def get_token(client_id, client_secret):
    auth = base64.b64encode(f'{client_id}:{client_secret}'.encode()).decode()
    
    response = requests.post(
        'https://www.reddit.com/api/v1/access_token',
        headers={'Authorization': f'Basic {auth}'},
        data={'grant_type': 'client_credentials'}
    )
    
    return response.json()['access_token']
```

---

### 4. Защитные механики ✅

#### A. Rate Limiting
- **Лимит:** 60 запросов/минуту (все типы авторизации)
- **Заголовки:**
  - `X-Ratelimit-Used: 45`
  - `X-Ratelimit-Remaining: 15`
  - `X-Ratelimit-Reset: 1698504120`
- **Ответ при превышении:** HTTP 429 + `{"error": "Too Many Requests"}`

#### B. User-Agent Validation
- ❌ **Блокируются:** `python-requests/2.28.0`, пустые UA
- ✅ **Принимаются:** `python:app:v1.0 (by /u/username)`

#### C. WAF (Cloudflare)
- **Признаки:** заголовки `cf-ray`, `cf-cache-status`
- **Защита:** JavaScript challenge, Captcha при подозрительном трафике

#### D. JavaScript Obfuscation
- **Webpack** + **Obfuscator** для критичного кода
- **Пример:** `var _0x1a2b=['reddit','token'];`

#### E. CSRF Protection
- **Для POST:** требуется `X-Csrf-Token` из cookie `csv`

---

### 5. Эмуляция легитимного трафика ✅

**Полный набор заголовков:**
```python
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/119.0.0.0',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9',
    'Accept-Language': 'en-US,en;q=0.5',
    'Accept-Encoding': 'gzip, deflate, br',
    'DNT': '1',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1'
}
```

**Ключевые техники:**
1. ✅ Случайные задержки (1-3 сек)
2. ✅ Сессии (сохранение cookies)
3. ✅ Ротация User-Agent
4. ✅ Использование прокси

---

### 6. Обход rate limits ✅

**Стратегии:**

#### A. Уважительный скрейпинг
```python
import time

def fetch_with_delay(url):
    response = requests.get(url)
    time.sleep(2)  # 2 секунды между запросами
    return response
```

#### B. Exponential Backoff
```python
def fetch_with_retry(url, max_retries=5):
    for attempt in range(max_retries):
        response = requests.get(url)
        
        if response.status_code == 200:
            return response
        elif response.status_code == 429:
            wait = 2 ** attempt  # 1, 2, 4, 8, 16 сек
            time.sleep(wait)
    
    raise Exception("Max retries exceeded")
```

#### C. Мониторинг лимитов
```python
def check_rate_limit(response):
    remaining = int(response.headers.get('X-Ratelimit-Remaining', 60))
    
    if remaining < 5:
        reset_time = int(response.headers.get('X-Ratelimit-Reset'))
        wait = reset_time - time.time() + 1
        time.sleep(wait)
```

#### D. Распределённый скрейпинг
```
[Task Queue] → [Worker 1 (Proxy 1)]
             → [Worker 2 (Proxy 2)]
             → [Worker 3 (Proxy 3)]
```

#### E. Использование PRAW
```python
import praw

reddit = praw.Reddit(
    client_id='...',
    client_secret='...',
    user_agent='...'
)

# PRAW автоматически управляет rate limits
for post in reddit.subreddit('technology').hot(limit=100):
    print(post.title)
```

---

## 📊 Результаты

### Созданные файлы:

1. **README.md** — полный анализ (8 разделов, ~500 строк)
2. **reddit_scraper.py** — рабочий скрипт (400+ строк)
3. **EXAMPLES.md** — примеры использования
4. **requirements.txt** — зависимости
5. **.gitignore** — игнорируемые файлы

### Функционал скрипта:

- ✅ Получение постов через JSON API
- ✅ Получение постов через OAuth2 API
- ✅ Автоматическая обработка rate limits
- ✅ Пагинация (до 1000+ постов)
- ✅ Экспорт в JSON/CSV
- ✅ Логирование
- ✅ CLI интерфейс

---

## 🚀 Быстрый старт

### Установка:
```bash
cd reddit-api-reverse-engineering
pip install -r requirements.txt
```

### Запуск (без авторизации):
```bash
python reddit_scraper.py --limit 100
```

### Запуск (с OAuth2):
```bash
python reddit_scraper.py \
  --method oauth \
  --client-id YOUR_ID \
  --client-secret YOUR_SECRET \
  --limit 200
```

### Результат:
- `technology_posts.json` — JSON с постами
- `technology_posts.csv` — CSV с основными полями
- `reddit_scraper.log` — лог выполнения

---

## 💡 Ключевые выводы

### Что работает:
1. ✅ **JSON API** — простой, без регистрации, достаточно для чтения
2. ✅ **OAuth2** — стабильнее, требует регистрацию приложения
3. ✅ **PRAW** — официальная библиотека, автоматическое управление лимитами

### Что блокируется:
1. ❌ Запросы без User-Agent
2. ❌ Превышение 60 req/min
3. ❌ Подозрительные паттерны (массовые запросы с одного IP)

### Рекомендации:
1. **Для легального скрейпинга:** использовать официальный API
2. **Для масштабирования:** распределённая архитектура + прокси
3. **Для стабильности:** соблюдать rate limits, добавлять задержки
4. **Для безопасности:** не нарушать Terms of Service Reddit

---

## 📚 Дополнительные ресурсы

- **Полный анализ:** [README.md](README.md)
- **Примеры кода:** [EXAMPLES.md](EXAMPLES.md)
- **Скрипт:** [reddit_scraper.py](reddit_scraper.py)
- **Reddit API Docs:** https://www.reddit.com/dev/api
- **PRAW Docs:** https://praw.readthedocs.io/

---

**Статус:** ✅ Все задачи выполнены  
**Дата:** 28 октября 2025  
**Автор:** Тестовое задание по реверс-инжинирингу API

