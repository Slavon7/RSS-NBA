import json
import os

class NewsHistory:
    def __init__(self, filename='history.json'):
        self.filename = filename
        self.history = self._load_history()

    def _load_history(self):
        """Завантажує історію з файлу"""
        if os.path.exists(self.filename):
            with open(self.filename, 'r', encoding='utf-8') as f:
                try:
                    return json.load(f)
                except json.JSONDecodeError:
                    return {}
        return {}

    def get_translation(self, title):
        """Повертає переклад, якщо він уже є в базі"""
        return self.history.get(title)

    def add_news(self, title, translation):
        """Додає нову новину в історію"""
        self.history[title] = translation
        self._save()

    def _save(self):
        """Зберігає оновлену історію у файл"""
        with open(self.filename, 'w', encoding='utf-8') as f:
            json.dump(self.history, f, ensure_ascii=False, indent=4)