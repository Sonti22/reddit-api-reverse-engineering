# Реверс-инжиниринг Reddit API для /r/technology

**Тестовое задание**: Анализ API Reddit для извлечения данных о постах из subreddit'а /r/technology

**Дата анализа**: 28 октября 2025  
**Объект анализа**: reddit.com  
**Цель**: Определить эндпоинты, механизмы авторизации, защитные меры и способы их обхода

---

## 📋 Содержание

1. [Определение эндпоинтов](#1-определение-эндпоинтов)
2. [Принцип авторизации](#2-принцип-авторизации)
3. [Генерация токенов](#3-генерация-токенов)
4. [Защитные механики](#4-защитные-механики)
5. [Эмуляция легитимного трафика](#5-эмуляция-легитимного-трафика)
6. [Обход rate limits](#6-обход-rate-limits)
7. [Практическая реализация](#7-практическая-реализация)
8. [Выводы и рекомендации](#8-выводы-и-рекомендации)

---

## 1. Определение эндпоинтов

### 1.1. Официальные API эндпоинты

Reddit предоставляет несколько способов доступа к данным:

#### **A. Старый JSON API (без авторизации)**

```
GET https://www.reddit.com/r/technology.json
GET https://www.reddit.com/r/technology/hot.json
GET https://www.reddit.com/r/technology/new.json
GET https://www.reddit.com/r/technology/top.json?t=day
```

**Параметры:**
- `limit` — количество постов (max 100)
- `after` — курсор для пагинации
- `before` — курсор для пагинации (обратная)
- `t` — временной период для top (hour, day, week, month, year, all)

**Пример запроса:**
```bash
curl "https://www.reddit.com/r/technology/hot.json?limit=25"
```

**Ответ:**
```json
{
  "kind": "Listing",
  "data": {
    "after": "t3_abc123",
    "dist": 25,
    "children": [
      {
        "kind": "t3",
        "data": {
          "id": "abc123",
          "title": "Post title",
          "author": "username",
          "score": 1234,
          "num_comments": 56,
          "created_utc": 1698504000,
          "url": "https://...",
          "selftext": "Post content...",
          "permalink": "/r/technology/comments/abc123/..."
        }
      }
    ]
  }
}
```

#### **B. OAuth2 API (требует авторизацию)**

```
GET https://oauth.reddit.com/r/technology/hot
GET https://oauth.reddit.com/r/technology/new
GET https://oauth.reddit.com/r/technology/top
```

**Заголовки:**
```
Authorization: Bearer <access_token>
User-Agent: <custom_user_agent>
```

#### **C. GraphQL API (новый, используется в веб-интерфейсе)**

```
POST https://gql.reddit.com/
```

**Payload:**
```json
{
  "id": "SubredditPostsQuery",
  "variables": {
    "subredditName": "technology",
    "sort": "HOT",
    "pageSize": 25
  }
}
```

### 1.2. Обнаруженные внутренние эндпоинты

При анализе веб-интерфейса (reddit.com) обнаружены:

```
GET https://www.reddit.com/svc/shreddit/community/technology/posts
GET https://gateway.reddit.com/desktopapi/v1/subreddits/technology
POST https://gql-fed.reddit.com/
```

---

## 2. Принцип авторизации

### 2.1. Типы авторизации

Reddit поддерживает несколько методов авторизации:

#### **A. Без авторизации (публичный JSON)**

- **Преимущества**: простота, не требует регистрации приложения
- **Недостатки**: низкий rate limit (60 запросов/минуту), ограниченный функционал
- **User-Agent**: обязателен, формат `<platform>:<app_id>:<version> (by /u/<username>)`

**Пример:**
```python
headers = {
    'User-Agent': 'python:reddit-scraper:v1.0 (by /u/your_username)'
}
response = requests.get('https://www.reddit.com/r/technology.json', headers=headers)
```

#### **B. OAuth2 (Application-Only)**

**Шаги:**
1. Регистрация приложения на https://www.reddit.com/prefs/apps
2. Получение `client_id` и `client_secret`
3. Запрос access token через Client Credentials Flow

**Endpoint для токена:**
```
POST https://www.reddit.com/api/v1/access_token
```

**Параметры:**
```
grant_type=client_credentials
```

**Авторизация:**
```
Basic Auth: base64(client_id:client_secret)
```

**Пример запроса:**
```python
import requests
import base64

client_id = 'YOUR_CLIENT_ID'
client_secret = 'YOUR_CLIENT_SECRET'

auth = base64.b64encode(f'{client_id}:{client_secret}'.encode()).decode()

headers = {
    'Authorization': f'Basic {auth}',
    'User-Agent': 'python:reddit-scraper:v1.0 (by /u/your_username)'
}

data = {
    'grant_type': 'client_credentials'
}

response = requests.post(
    'https://www.reddit.com/api/v1/access_token',
    headers=headers,
    data=data
)

token = response.json()['access_token']
```

**Rate limit**: 60 запросов/минуту (выше, чем без авторизации)

#### **C. OAuth2 (User Authorization)**

Для действий от имени пользователя (комментирование, голосование):

**Flow:**
1. Authorization Code Grant
2. Redirect на `https://www.reddit.com/api/v1/authorize`
3. Получение code
4. Обмен code на access_token

### 2.2. Заголовки запроса

**Обязательные:**
```
User-Agent: <custom_user_agent>
```

**Для OAuth2:**
```
Authorization: Bearer <access_token>
User-Agent: <custom_user_agent>
```

**Дополнительные (для эмуляции браузера):**
```
Accept: application/json
Accept-Language: en-US,en;q=0.9
Accept-Encoding: gzip, deflate, br
Referer: https://www.reddit.com/r/technology/
Origin: https://www.reddit.com
```

---

## 3. Генерация токенов

### 3.1. Access Token (OAuth2)

**Алгоритм получения:**

```python
import requests
import base64

def get_reddit_token(client_id, client_secret):
    """
    Получить access token через Client Credentials Flow.
    
    Args:
        client_id: ID приложения из https://www.reddit.com/prefs/apps
        client_secret: Secret приложения
    
    Returns:
        str: Access token
    """
    auth_string = f'{client_id}:{client_secret}'
    auth_bytes = auth_string.encode('utf-8')
    auth_b64 = base64.b64encode(auth_bytes).decode('utf-8')
    
    headers = {
        'Authorization': f'Basic {auth_b64}',
        'User-Agent': 'python:reddit-api-client:v1.0 (by /u/your_username)',
        'Content-Type': 'application/x-www-form-urlencoded'
    }
    
    data = {
        'grant_type': 'client_credentials'
    }
    
    response = requests.post(
        'https://www.reddit.com/api/v1/access_token',
        headers=headers,
        data=data,
        timeout=10
    )
    
    response.raise_for_status()
    token_data = response.json()
    
    return token_data['access_token']
```

**Структура ответа:**
```json
{
  "access_token": "eyJhbGciOiJSUzI1NiIsImtpZCI6IlNIQTI1Nj...",
  "token_type": "bearer",
  "expires_in": 3600,
  "scope": "*"
}
```

**Время жизни токена**: 1 час (3600 секунд)

### 3.2. Session Cookies (для веб-скрейпинга)

При использовании браузерного подхода Reddit генерирует:

**Cookies:**
- `reddit_session` — основная сессия
- `token_v2` — JWT токен
- `loid` — logged out ID (для анонимных пользователей)
- `csv` — CSRF token

**Получение через Selenium:**
```python
from selenium import webdriver

driver = webdriver.Chrome()
driver.get('https://www.reddit.com/r/technology')

cookies = driver.get_cookies()
session_cookie = next((c for c in cookies if c['name'] == 'reddit_session'), None)
```

### 3.3. GraphQL Tokens

Для GraphQL API Reddit использует:

**Headers:**
```
apollographql-client-name: web
apollographql-client-version: <version>
x-reddit-loid: <loid>
x-reddit-session: <session_id>
```

**Токены генерируются динамически** при загрузке страницы через JS.

---

## 4. Защитные механики

### 4.1. Rate Limiting

**Лимиты:**

| Тип авторизации | Лимит | Период |
|-----------------|-------|--------|
| Без авторизации | 60 запросов | 1 минута |
| OAuth2 (app-only) | 60 запросов | 1 минута |
| OAuth2 (user) | 60 запросов | 1 минута |

**Заголовки ответа:**
```
X-Ratelimit-Used: 45
X-Ratelimit-Remaining: 15
X-Ratelimit-Reset: 1698504120
```

**Ответ при превышении:**
```json
{
  "message": "Too Many Requests",
  "error": 429
}
```

### 4.2. User-Agent Validation

Reddit **строго проверяет User-Agent**:

❌ **Блокируются:**
- Стандартные User-Agent библиотек (`python-requests/2.28.0`)
- Пустые User-Agent
- User-Agent без идентификации разработчика

✅ **Принимаются:**
```
<platform>:<app_id>:<version> (by /u/<reddit_username>)
```

**Пример:**
```
python:reddit-tech-scraper:v1.0.0 (by /u/your_username)
```

### 4.3. WAF (Web Application Firewall)

Reddit использует **Cloudflare** для защиты:

**Признаки:**
- Заголовки `cf-ray`, `cf-cache-status`
- JavaScript challenge при подозрительном трафике
- Captcha при массовых запросах

**Обход:**
- Использовать легитимные User-Agent
- Соблюдать rate limits
- Добавлять задержки между запросами
- Ротация IP (прокси)

### 4.4. JavaScript Obfuscation

Веб-интерфейс Reddit использует:

**Webpack** — бандлинг и минификация JS  
**Obfuscator** — обфускация критичного кода (токены, anti-bot)

**Пример обфусцированного кода:**
```javascript
var _0x1a2b=['reddit','token','Bearer'];
(function(_0x3c4d,_0x5e6f){...})(_0x1a2b,0x123);
```

**Деобфускация:**
- Инструменты: `de4js`, `js-beautify`
- Ручной анализ через DevTools

### 4.5. CSRF Protection

Для POST-запросов требуется:

**Headers:**
```
X-Csrf-Token: <token_from_cookie>
```

**Cookie:**
```
csv=<csrf_token>
```

### 4.6. IP Reputation

Reddit отслеживает:
- Частоту запросов с одного IP
- Географическое распределение
- Поведенческие паттерны

**Блокировка:**
- Временная (429) — при превышении лимитов
- Постоянная (403) — при злоупотреблении

---

## 5. Эмуляция легитимного трафика

### 5.1. Имитация браузера

**Полный набор заголовков:**
```python
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.5',
    'Accept-Encoding': 'gzip, deflate, br',
    'DNT': '1',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1',
    'Sec-Fetch-Dest': 'document',
    'Sec-Fetch-Mode': 'navigate',
    'Sec-Fetch-Site': 'none',
    'Sec-Fetch-User': '?1',
    'Cache-Control': 'max-age=0'
}
```

### 5.2. Случайные задержки

```python
import time
import random

def random_delay(min_sec=1, max_sec=3):
    """Случайная задержка между запросами."""
    time.sleep(random.uniform(min_sec, max_sec))
```

### 5.3. Сессии (Session Persistence)

```python
import requests

session = requests.Session()
session.headers.update({
    'User-Agent': 'Mozilla/5.0...'
})

# Все запросы через одну сессию (сохраняются cookies)
response1 = session.get('https://www.reddit.com/r/technology')
response2 = session.get('https://www.reddit.com/r/technology/hot.json')
```

### 5.4. Ротация User-Agent

```python
import random

USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/119.0.0.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) Firefox/119.0'
]

headers = {
    'User-Agent': random.choice(USER_AGENTS)
}
```

### 5.5. Использование прокси

```python
proxies = {
    'http': 'http://proxy1.example.com:8080',
    'https': 'http://proxy1.example.com:8080'
}

response = requests.get(url, proxies=proxies)
```

---

## 6. Обход rate limits

### 6.1. Стратегия "Уважительного скрейпинга"

**Принципы:**
1. **Соблюдать robots.txt** — `/robots.txt` Reddit разрешает большинство путей
2. **Использовать официальные API** — вместо парсинга HTML
3. **Кешировать данные** — не запрашивать одно и то же повторно
4. **Добавлять задержки** — минимум 1-2 секунды между запросами

### 6.2. Мониторинг лимитов

```python
def check_rate_limit(response):
    """Проверить оставшиеся запросы."""
    used = int(response.headers.get('X-Ratelimit-Used', 0))
    remaining = int(response.headers.get('X-Ratelimit-Remaining', 60))
    reset_time = int(response.headers.get('X-Ratelimit-Reset', 0))
    
    print(f"Used: {used}, Remaining: {remaining}")
    
    if remaining < 5:
        wait_time = reset_time - time.time()
        print(f"Rate limit close, waiting {wait_time}s")
        time.sleep(wait_time + 1)
```

### 6.3. Exponential Backoff

```python
import time

def fetch_with_retry(url, max_retries=5):
    """Запрос с повторными попытками при 429."""
    for attempt in range(max_retries):
        response = requests.get(url)
        
        if response.status_code == 200:
            return response
        elif response.status_code == 429:
            wait_time = 2 ** attempt  # 1, 2, 4, 8, 16 секунд
            print(f"Rate limited, waiting {wait_time}s...")
            time.sleep(wait_time)
        else:
            response.raise_for_status()
    
    raise Exception("Max retries exceeded")
```

### 6.4. Распределённый скрейпинг

**Архитектура:**
```
[Task Queue] → [Worker 1 (Proxy 1)]
             → [Worker 2 (Proxy 2)]
             → [Worker 3 (Proxy 3)]
```

**Реализация с Celery:**
```python
from celery import Celery

app = Celery('reddit_scraper', broker='redis://localhost:6379')

@app.task
def scrape_subreddit(subreddit_name):
    # Каждый worker использует свой прокси
    proxy = get_proxy_for_worker()
    response = requests.get(
        f'https://www.reddit.com/r/{subreddit_name}.json',
        proxies=proxy
    )
    return response.json()
```

### 6.5. Использование PRAW (официальная библиотека)

**PRAW** (Python Reddit API Wrapper) автоматически управляет rate limits:

```python
import praw

reddit = praw.Reddit(
    client_id='YOUR_CLIENT_ID',
    client_secret='YOUR_SECRET',
    user_agent='python:reddit-scraper:v1.0 (by /u/your_username)'
)

subreddit = reddit.subreddit('technology')

for submission in subreddit.hot(limit=100):
    print(submission.title)
    # PRAW автоматически добавляет задержки
```

---

## 7. Практическая реализация

См. файл `reddit_scraper.py` в этом репозитории.

**Функционал:**
- Получение постов из /r/technology
- OAuth2 авторизация
- Обработка rate limits
- Экспорт в JSON/CSV
- Логирование

---

## 8. Выводы и рекомендации

### 8.1. Выводы

1. **Reddit предоставляет официальные API** — использование их предпочтительнее парсинга HTML
2. **Rate limits строгие** — 60 запросов/минуту для всех типов авторизации
3. **User-Agent критичен** — без правильного UA запросы блокируются
4. **Cloudflare WAF активен** — требует эмуляции легитимного трафика
5. **OAuth2 обязателен** — для большинства операций (кроме чтения публичных данных)

### 8.2. Рекомендации

**Для легального скрейпинга:**
1. ✅ Использовать официальный API (JSON endpoints или OAuth2)
2. ✅ Регистрировать приложение на reddit.com/prefs/apps
3. ✅ Соблюдать rate limits (добавлять задержки)
4. ✅ Указывать корректный User-Agent с контактами
5. ✅ Кешировать данные (не запрашивать повторно)

**Для масштабирования:**
1. Использовать несколько API ключей (разные приложения)
2. Распределённая архитектура (очередь задач + workers)
3. Ротация прокси (если нужно > 60 req/min)
4. Использовать PRAW библиотеку (автоматическое управление лимитами)

**Правовые аспекты:**
- ⚠️ Соблюдать [Reddit API Terms](https://www.redditinc.com/policies/data-api-terms)
- ⚠️ Не использовать данные для коммерческих целей без разрешения
- ⚠️ Уважать privacy пользователей (не собирать PII)

---

## 📚 Ресурсы

- **Официальная документация**: https://www.reddit.com/dev/api
- **PRAW документация**: https://praw.readthedocs.io/
- **OAuth2 Guide**: https://github.com/reddit-archive/reddit/wiki/OAuth2
- **Rate Limits**: https://www.reddit.com/r/redditdev/wiki/api

---

**Автор**: Анализ выполнен в рамках тестового задания  
**Дата**: 28 октября 2025

