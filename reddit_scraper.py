"""
Reddit API Scraper для /r/technology

Функционал:
- Получение постов через JSON API (без авторизации)
- Получение постов через OAuth2 API
- Обработка rate limits
- Экспорт в JSON/CSV
- Логирование

Использование:
    python reddit_scraper.py --method json --limit 100
    python reddit_scraper.py --method oauth --client-id YOUR_ID --client-secret YOUR_SECRET
"""

import argparse
import base64
import csv
import json
import logging
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

import requests

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('reddit_scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class RedditScraper:
    """Скрейпер для Reddit API."""
    
    def __init__(
        self,
        user_agent: str = "python:reddit-tech-scraper:v1.0 (by /u/test_user)",
        rate_limit_delay: float = 2.0
    ):
        """
        Инициализация скрейпера.
        
        Args:
            user_agent: User-Agent для запросов
            rate_limit_delay: Задержка между запросами (секунды)
        """
        self.user_agent = user_agent
        self.rate_limit_delay = rate_limit_delay
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': user_agent
        })
        self.access_token: Optional[str] = None
        
    def get_oauth_token(self, client_id: str, client_secret: str) -> str:
        """
        Получить OAuth2 access token.
        
        Args:
            client_id: Client ID приложения
            client_secret: Client Secret приложения
            
        Returns:
            str: Access token
            
        Raises:
            requests.HTTPError: При ошибке получения токена
        """
        logger.info("Получение OAuth2 токена...")
        
        auth_string = f'{client_id}:{client_secret}'
        auth_bytes = auth_string.encode('utf-8')
        auth_b64 = base64.b64encode(auth_bytes).decode('utf-8')
        
        headers = {
            'Authorization': f'Basic {auth_b64}',
            'User-Agent': self.user_agent,
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        data = {
            'grant_type': 'client_credentials'
        }
        
        try:
            response = requests.post(
                'https://www.reddit.com/api/v1/access_token',
                headers=headers,
                data=data,
                timeout=10
            )
            response.raise_for_status()
            
            token_data = response.json()
            self.access_token = token_data['access_token']
            
            logger.info(f"Токен получен, expires_in: {token_data['expires_in']}s")
            return self.access_token
            
        except requests.HTTPError as e:
            logger.error(f"Ошибка получения токена: {e}")
            logger.error(f"Response: {e.response.text}")
            raise
    
    def fetch_posts_json(
        self,
        subreddit: str = "technology",
        sort: str = "hot",
        limit: int = 25,
        after: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Получить посты через JSON API (без авторизации).
        
        Args:
            subreddit: Название subreddit'а
            sort: Сортировка (hot, new, top, rising)
            limit: Количество постов (max 100)
            after: Курсор для пагинации
            
        Returns:
            Dict: JSON ответ от Reddit
        """
        url = f'https://www.reddit.com/r/{subreddit}/{sort}.json'
        
        params = {
            'limit': min(limit, 100)
        }
        
        if after:
            params['after'] = after
        
        logger.info(f"Запрос: {url} (limit={limit}, after={after})")
        
        try:
            response = self.session.get(url, params=params, timeout=10)
            
            # Проверка rate limit
            self._check_rate_limit(response)
            
            response.raise_for_status()
            
            # Задержка перед следующим запросом
            time.sleep(self.rate_limit_delay)
            
            return response.json()
            
        except requests.HTTPError as e:
            if e.response.status_code == 429:
                logger.warning("Rate limit exceeded, waiting...")
                time.sleep(60)
                return self.fetch_posts_json(subreddit, sort, limit, after)
            raise
    
    def fetch_posts_oauth(
        self,
        subreddit: str = "technology",
        sort: str = "hot",
        limit: int = 25,
        after: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Получить посты через OAuth2 API.
        
        Args:
            subreddit: Название subreddit'а
            sort: Сортировка (hot, new, top, rising)
            limit: Количество постов (max 100)
            after: Курсор для пагинации
            
        Returns:
            Dict: JSON ответ от Reddit
        """
        if not self.access_token:
            raise ValueError("Access token не установлен. Вызовите get_oauth_token() сначала.")
        
        url = f'https://oauth.reddit.com/r/{subreddit}/{sort}'
        
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'User-Agent': self.user_agent
        }
        
        params = {
            'limit': min(limit, 100)
        }
        
        if after:
            params['after'] = after
        
        logger.info(f"Запрос (OAuth): {url} (limit={limit}, after={after})")
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=10)
            
            # Проверка rate limit
            self._check_rate_limit(response)
            
            response.raise_for_status()
            
            # Задержка
            time.sleep(self.rate_limit_delay)
            
            return response.json()
            
        except requests.HTTPError as e:
            if e.response.status_code == 429:
                logger.warning("Rate limit exceeded, waiting...")
                time.sleep(60)
                return self.fetch_posts_oauth(subreddit, sort, limit, after)
            raise
    
    def _check_rate_limit(self, response: requests.Response) -> None:
        """
        Проверить заголовки rate limit.
        
        Args:
            response: HTTP ответ
        """
        used = response.headers.get('X-Ratelimit-Used')
        remaining = response.headers.get('X-Ratelimit-Remaining')
        reset = response.headers.get('X-Ratelimit-Reset')
        
        if used and remaining:
            logger.info(f"Rate limit: used={used}, remaining={remaining}")
            
            if int(remaining) < 5:
                reset_time = int(reset) if reset else 60
                wait_time = max(reset_time - time.time(), 0) + 1
                logger.warning(f"Rate limit близок, ожидание {wait_time}s...")
                time.sleep(wait_time)
    
    def fetch_all_posts(
        self,
        subreddit: str = "technology",
        sort: str = "hot",
        max_posts: int = 100,
        method: str = "json"
    ) -> List[Dict[str, Any]]:
        """
        Получить все посты с пагинацией.
        
        Args:
            subreddit: Название subreddit'а
            sort: Сортировка
            max_posts: Максимальное количество постов
            method: Метод (json или oauth)
            
        Returns:
            List[Dict]: Список постов
        """
        all_posts = []
        after = None
        
        fetch_func = self.fetch_posts_oauth if method == "oauth" else self.fetch_posts_json
        
        while len(all_posts) < max_posts:
            remaining = max_posts - len(all_posts)
            limit = min(remaining, 100)
            
            data = fetch_func(subreddit, sort, limit, after)
            
            children = data['data']['children']
            posts = [child['data'] for child in children]
            
            all_posts.extend(posts)
            
            after = data['data'].get('after')
            
            logger.info(f"Получено {len(all_posts)}/{max_posts} постов")
            
            if not after:
                logger.info("Достигнут конец списка")
                break
        
        return all_posts[:max_posts]
    
    def export_to_json(self, posts: List[Dict[str, Any]], filename: str = "posts.json") -> None:
        """
        Экспорт постов в JSON.
        
        Args:
            posts: Список постов
            filename: Имя файла
        """
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(posts, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Экспортировано {len(posts)} постов в {filename}")
    
    def export_to_csv(self, posts: List[Dict[str, Any]], filename: str = "posts.csv") -> None:
        """
        Экспорт постов в CSV.
        
        Args:
            posts: Список постов
            filename: Имя файла
        """
        if not posts:
            logger.warning("Нет постов для экспорта")
            return
        
        # Выбираем основные поля
        fields = ['id', 'title', 'author', 'score', 'num_comments', 'created_utc', 'url', 'permalink']
        
        with open(filename, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
            writer.writeheader()
            
            for post in posts:
                # Конвертируем timestamp в читаемый формат
                post['created_utc'] = datetime.fromtimestamp(post['created_utc']).isoformat()
                writer.writerow({k: post.get(k, '') for k in fields})
        
        logger.info(f"Экспортировано {len(posts)} постов в {filename}")


def main():
    """Главная функция."""
    parser = argparse.ArgumentParser(description='Reddit API Scraper для /r/technology')
    
    parser.add_argument(
        '--method',
        choices=['json', 'oauth'],
        default='json',
        help='Метод доступа к API (json или oauth)'
    )
    parser.add_argument(
        '--subreddit',
        default='technology',
        help='Название subreddit\'а (по умолчанию: technology)'
    )
    parser.add_argument(
        '--sort',
        choices=['hot', 'new', 'top', 'rising'],
        default='hot',
        help='Сортировка постов (по умолчанию: hot)'
    )
    parser.add_argument(
        '--limit',
        type=int,
        default=100,
        help='Количество постов (по умолчанию: 100)'
    )
    parser.add_argument(
        '--client-id',
        help='Client ID для OAuth2 (обязательно для method=oauth)'
    )
    parser.add_argument(
        '--client-secret',
        help='Client Secret для OAuth2 (обязательно для method=oauth)'
    )
    parser.add_argument(
        '--output',
        choices=['json', 'csv', 'both'],
        default='both',
        help='Формат вывода (по умолчанию: both)'
    )
    parser.add_argument(
        '--delay',
        type=float,
        default=2.0,
        help='Задержка между запросами в секундах (по умолчанию: 2.0)'
    )
    
    args = parser.parse_args()
    
    # Валидация
    if args.method == 'oauth' and (not args.client_id or not args.client_secret):
        parser.error("--client-id и --client-secret обязательны для method=oauth")
    
    # Инициализация скрейпера
    scraper = RedditScraper(rate_limit_delay=args.delay)
    
    # Получение OAuth токена если нужно
    if args.method == 'oauth':
        try:
            scraper.get_oauth_token(args.client_id, args.client_secret)
        except Exception as e:
            logger.error(f"Не удалось получить OAuth токен: {e}")
            return
    
    # Получение постов
    try:
        logger.info(f"Начинаем скрейпинг /r/{args.subreddit} (sort={args.sort}, limit={args.limit})")
        
        posts = scraper.fetch_all_posts(
            subreddit=args.subreddit,
            sort=args.sort,
            max_posts=args.limit,
            method=args.method
        )
        
        logger.info(f"Получено {len(posts)} постов")
        
        # Экспорт
        if args.output in ['json', 'both']:
            scraper.export_to_json(posts, f'{args.subreddit}_posts.json')
        
        if args.output in ['csv', 'both']:
            scraper.export_to_csv(posts, f'{args.subreddit}_posts.csv')
        
        logger.info("Готово!")
        
    except Exception as e:
        logger.error(f"Ошибка при скрейпинге: {e}", exc_info=True)


if __name__ == '__main__':
    main()

