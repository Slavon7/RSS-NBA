import requests

class BaseScraper:
    def __init__(self):
        # Спільні заголовки для всіх сайтів
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)

    def get_html(self, url):
        """Метод для безпечного отримання HTML-коду"""
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            return response.content
        except Exception as e:
            print(f"❌ Помилка доступу до {url}: {e}")
            return None