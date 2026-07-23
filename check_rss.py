import feedparser
import time
from datetime import datetime, timedelta

# URL RSS стрічки Bleacher Report
rss_url = "https://feeds.bleacherreport.com/articles"

print("🔍 Перевірка RSS стрічки Bleacher Report...\n")

# Парсимо фід
feed = feedparser.parse(rss_url)

print(f"Всього записів у фіді: {len(feed.entries)}\n")
print("=" * 80)

# Показуємо перші 10 записів з датами
for i, entry in enumerate(feed.entries[:10], 1):
    print(f"\n📰 Запис #{i}")
    print(f"Заголовок: {entry.title}")
    
    # Категорії
    categories = [tag.term for tag in entry.get('tags', [])]
    print(f"Категорії: {', '.join(categories)}")
    
    # Дата публікації
    if hasattr(entry, 'published_parsed'):
        post_date = datetime.fromtimestamp(time.mktime(entry.published_parsed))
        print(f"Дата публікації: {post_date}")
        
        # Скільки часу пройшло
        time_diff = datetime.now() - post_date
        hours_ago = time_diff.total_seconds() / 3600
        print(f"Опубліковано {hours_ago:.1f} годин тому")
    else:
        print("Дата публікації: НЕ ЗНАЙДЕНО")
    
    print(f"Посилання: {entry.link}")
    print("-" * 80)

# Перевірка для 24-годинного порогу
print("\n" + "=" * 80)
threshold_date = datetime.now() - timedelta(days=7)  # Збільшили до 7 днів для тестування
print(f"\n⏰ Поточний час: {datetime.now()}")
print(f"📅 Поріг (24 години тому): {threshold_date}\n")

nba_count = 0
fresh_count = 0

for entry in feed.entries:
    categories = [tag.term for tag in entry.get('tags', [])]
    
    if 'NBA' in categories:
        nba_count += 1
        
        if hasattr(entry, 'published_parsed'):
            post_date = datetime.fromtimestamp(time.mktime(entry.published_parsed))
            
            if post_date > threshold_date:
                fresh_count += 1

print(f"🏀 Всього NBA записів: {nba_count}")
print(f"🆕 Свіжих NBA записів (< 24 год): {fresh_count}")