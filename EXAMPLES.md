# Примеры использования Reddit Scraper

## Установка

```bash
pip install -r requirements.txt
```

## Базовое использование

### 1. Получение постов через JSON API (без авторизации)

```bash
python reddit_scraper.py --method json --limit 50
```

**Результат:**
- `technology_posts.json` — JSON файл с постами
- `technology_posts.csv` — CSV файл с основными полями

### 2. Получение постов через OAuth2

**Шаг 1:** Зарегистрировать приложение на https://www.reddit.com/prefs/apps

**Шаг 2:** Получить `client_id` и `client_secret`

**Шаг 3:** Запустить скрипт:

```bash
python reddit_scraper.py \
  --method oauth \
  --client-id YOUR_CLIENT_ID \
  --client-secret YOUR_CLIENT_SECRET \
  --limit 100
```

### 3. Получение постов из другого subreddit'а

```bash
python reddit_scraper.py \
  --subreddit python \
  --sort new \
  --limit 200
```

### 4. Изменение сортировки

```bash
# Hot (популярные сейчас)
python reddit_scraper.py --sort hot

# New (новые)
python reddit_scraper.py --sort new

# Top (лучшие за всё время)
python reddit_scraper.py --sort top

# Rising (набирающие популярность)
python reddit_scraper.py --sort rising
```

### 5. Экспорт только в JSON

```bash
python reddit_scraper.py --output json --limit 50
```

### 6. Экспорт только в CSV

```bash
python reddit_scraper.py --output csv --limit 50
```

### 7. Изменение задержки между запросами

```bash
# Увеличить задержку до 5 секунд (безопаснее)
python reddit_scraper.py --delay 5.0

# Уменьшить до 1 секунды (рискованнее, может привести к 429)
python reddit_scraper.py --delay 1.0
```

## Программное использование

### Пример 1: Базовый скрейпинг

```python
from reddit_scraper import RedditScraper

# Инициализация
scraper = RedditScraper()

# Получение постов через JSON API
posts = scraper.fetch_all_posts(
    subreddit='technology',
    sort='hot',
    max_posts=100,
    method='json'
)

# Экспорт
scraper.export_to_json(posts, 'my_posts.json')
scraper.export_to_csv(posts, 'my_posts.csv')

print(f"Получено {len(posts)} постов")
```

### Пример 2: OAuth2 авторизация

```python
from reddit_scraper import RedditScraper

scraper = RedditScraper()

# Получение токена
scraper.get_oauth_token(
    client_id='YOUR_CLIENT_ID',
    client_secret='YOUR_CLIENT_SECRET'
)

# Получение постов через OAuth API
posts = scraper.fetch_all_posts(
    subreddit='technology',
    sort='new',
    max_posts=200,
    method='oauth'
)

print(f"Получено {len(posts)} постов")
```

### Пример 3: Обработка конкретных полей

```python
from reddit_scraper import RedditScraper

scraper = RedditScraper()
posts = scraper.fetch_all_posts(subreddit='technology', max_posts=50)

# Вывод заголовков и счётчиков
for post in posts:
    print(f"Title: {post['title']}")
    print(f"Score: {post['score']}, Comments: {post['num_comments']}")
    print(f"URL: {post['url']}")
    print(f"Author: {post['author']}")
    print("-" * 80)
```

### Пример 4: Фильтрация постов

```python
from reddit_scraper import RedditScraper

scraper = RedditScraper()
posts = scraper.fetch_all_posts(subreddit='technology', max_posts=100)

# Фильтр: только посты с score > 1000
popular_posts = [p for p in posts if p['score'] > 1000]

print(f"Популярных постов: {len(popular_posts)}")

# Фильтр: только посты с определённым flair
ai_posts = [p for p in posts if 'AI' in p.get('link_flair_text', '')]

print(f"Постов про AI: {len(ai_posts)}")
```

### Пример 5: Мониторинг rate limits

```python
from reddit_scraper import RedditScraper
import logging

# Включить подробное логирование
logging.basicConfig(level=logging.INFO)

scraper = RedditScraper(rate_limit_delay=3.0)

# Скрейпер автоматически отслеживает rate limits
# и добавляет задержки при необходимости
posts = scraper.fetch_all_posts(
    subreddit='technology',
    max_posts=500  # Много постов
)

# Логи покажут:
# - Rate limit: used=45, remaining=15
# - Rate limit близок, ожидание 60s...
```

## Структура данных

### Поля поста (основные)

```json
{
  "id": "abc123",
  "title": "Заголовок поста",
  "author": "username",
  "score": 1234,
  "num_comments": 56,
  "created_utc": 1731326400,
  "url": "https://example.com/article",
  "permalink": "/r/technology/comments/abc123/...",
  "selftext": "Текст поста (если self-post)",
  "link_flair_text": "Discussion",
  "is_video": false,
  "thumbnail": "https://...",
  "domain": "example.com"
}
```

### CSV формат

```csv
id,title,author,score,num_comments,created_utc,url,permalink
abc123,"Post title",username,1234,56,2025-11-11T12:00:00,https://...,/r/technology/...
```

## Troubleshooting

### Ошибка: 429 Too Many Requests

**Причина:** Превышен rate limit (60 запросов/минуту)

**Решение:**
```bash
# Увеличить задержку
python reddit_scraper.py --delay 5.0

# Или использовать OAuth2 (те же лимиты, но более стабильно)
python reddit_scraper.py --method oauth --client-id ... --client-secret ...
```

### Ошибка: User-Agent blocked

**Причина:** Неправильный или отсутствующий User-Agent

**Решение:** Убедитесь, что User-Agent содержит контактную информацию:
```python
scraper = RedditScraper(
    user_agent="python:my-app:v1.0 (by /u/your_reddit_username)"
)
```

### Ошибка: Invalid OAuth token

**Причина:** Неверный client_id или client_secret

**Решение:**
1. Проверьте credentials на https://www.reddit.com/prefs/apps
2. Убедитесь, что приложение типа "script"
3. Используйте правильные ID и Secret

### Пустой результат

**Причина:** Subreddit не существует или приватный

**Решение:**
```bash
# Проверьте название subreddit'а
python reddit_scraper.py --subreddit python  # правильно
python reddit_scraper.py --subreddit r/python  # неправильно (без r/)
```

## Лучшие практики

### 1. Уважайте rate limits

```python
# Хорошо: задержка 2-5 секунд
scraper = RedditScraper(rate_limit_delay=3.0)

# Плохо: слишком быстро
scraper = RedditScraper(rate_limit_delay=0.1)  # Приведёт к 429
```

### 2. Кешируйте данные

```python
import os
import json

CACHE_FILE = 'posts_cache.json'

if os.path.exists(CACHE_FILE):
    # Загрузить из кеша
    with open(CACHE_FILE) as f:
        posts = json.load(f)
else:
    # Получить с Reddit
    scraper = RedditScraper()
    posts = scraper.fetch_all_posts(max_posts=100)
    
    # Сохранить в кеш
    with open(CACHE_FILE, 'w') as f:
        json.dump(posts, f)
```

### 3. Обрабатывайте ошибки

```python
from reddit_scraper import RedditScraper
import logging

logger = logging.getLogger(__name__)

try:
    scraper = RedditScraper()
    posts = scraper.fetch_all_posts(max_posts=100)
except requests.HTTPError as e:
    if e.response.status_code == 429:
        logger.error("Rate limit exceeded, try again later")
    elif e.response.status_code == 403:
        logger.error("Access forbidden, check User-Agent")
    else:
        logger.error(f"HTTP error: {e}")
except Exception as e:
    logger.error(f"Unexpected error: {e}")
```

### 4. Используйте логирование

```python
import logging

# Настроить подробное логирование
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraper_debug.log'),
        logging.StreamHandler()
    ]
)

scraper = RedditScraper()
posts = scraper.fetch_all_posts(max_posts=100)
```

## Дополнительные ресурсы

- **Reddit API Docs**: https://www.reddit.com/dev/api
- **Rate Limits**: https://www.reddit.com/r/redditdev/wiki/api
- **OAuth2 Guide**: https://github.com/reddit-archive/reddit/wiki/OAuth2

