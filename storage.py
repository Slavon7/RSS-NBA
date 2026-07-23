import json
import os
import requests
import hashlib
from datetime import datetime, timedelta

class NewsStorage:
    def __init__(self, db_path='data/news_db.json', media_dir='data/media'):
        self.db_path = db_path
        self.media_dir = media_dir
        self._prepare_folders()
        self.db = self._load_db()

    def _prepare_folders(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        os.makedirs(self.media_dir, exist_ok=True)

    def _load_db(self):
            if os.path.exists(self.db_path):
                with open(self.db_path, 'r', encoding='utf-8') as f:
                    try:
                        return json.load(f)
                    except json.JSONDecodeError:
                        return []
            return []

    def is_new(self, url):
        """Перевіряє, чи є посилання в базі"""
        return not any(item['link'] == url for item in self.db)

    def save_article(self, article_data):
        """Зберігає статтю з датою додавання"""
        url = article_data['link']
        
        # Додаємо мітку часу
        article_data['saved_at'] = datetime.now().isoformat()
        
        # Завантажуємо картинку якщо є
        if article_data.get('image_url'):
            file_ext = article_data['image_url'].split('.')[-1].split('?')[0]
            filename = f"{hashlib.md5(url.encode()).hexdigest()}.{file_ext}"
            filepath = os.path.join(self.media_dir, filename)
            
            if self._download_file(article_data['image_url'], filepath):
                article_data['local_image'] = filepath
                print(f"   🖼️  Картинку завантажено: {filename}")
            else:
                print(f"   ⚠️  Не вдалося завантажити картинку")

        # ✅ ВАЖЛИВО: додаємо в базу
        self.db.append(article_data)
        self._save_db()
        print(f"   💾 Збережено в базу: {article_data['title'][:40]}...")

    def cleanup_old_data(self, days=30):
        """Видаляє записи та картинки, старіші за вказану кількість днів"""
        cutoff_date = datetime.now() - timedelta(days=days)
        initial_count = len(self.db)
        
        new_db = []
        deleted_images = 0

        for item in self.db:
            # Парсимо дату збереження
            saved_at = datetime.fromisoformat(item.get('saved_at', datetime.now().isoformat()))
            
            if saved_at > cutoff_date:
                new_db.append(item)
            else:
                # Видаляємо фізичний файл картинки
                if item.get('local_image') and os.path.exists(item['local_image']):
                    try:
                        os.remove(item['local_image'])
                        deleted_images += 1
                    except Exception as e:
                        print(f"⚠️ Не вдалося видалити файл {item['local_image']}: {e}")
        
        self.db = new_db
        self._save_db()
        
        removed_count = initial_count - len(self.db)
        if removed_count > 0:
            print(f"🧹 Очищення: видалено {removed_count} старих записів та {deleted_images} зображень.")

    def _download_file(self, url, path):
            try:
                r = requests.get(url, stream=True, timeout=10)
                if r.status_code == 200:
                    with open(path, 'wb') as f:
                        for chunk in r.iter_content(1024):
                            f.write(chunk)
                    return True
            except Exception: return False

    def _save_db(self):
        with open(self.db_path, 'w', encoding='utf-8') as f:
            json.dump(self.db, f, ensure_ascii=False, indent=4)