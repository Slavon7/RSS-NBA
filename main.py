import time
from scrapers.bleacher_report import BleacherReportScraper
from storage import NewsStorage

def main():
    scraper = BleacherReportScraper()
    storage = NewsStorage()
    
    print("=" * 80)
    print("🏀 NBA NEWS SCRAPER (TOP 10 MODE)")
    print("=" * 80)
    
    # 1. Очищення бази (залишаємо для порядку)
    storage.cleanup_old_data(days=30)

    # 2. Отримуємо останні 10 посилань без перевірки часу
    print(f"\n🚀 Отримую 10 останніх новин НБА...")
    fresh_links = scraper.get_latest_nba_links(limit=100)
    
    if not fresh_links:
        print("\n❌ Не вдалося отримати новини!")
        return
    
    print(f"✅ Знайдено {len(fresh_links)} посилань")
    print("━" * 80)
    
    new_articles_count = 0
    skipped_count = 0

    # 3. Проходимо по кожному посиланню
    for i, link in enumerate(fresh_links, 1):
        print(f"\n[{i}/{len(fresh_links)}] Обробка: {link}")
        
        if storage.is_new(link):
            print(f"   🆕 Нова стаття! Починаю глибокий парсинг...")
            data = scraper.scrape_single_article(link)
            
            if data:
                storage.save_article(data)
                new_articles_count += 1
                print(f"   ✅ Успішно збережено!")
                time.sleep(2) # Пауза для захисту від бану
            else:
                print(f"   ⚠️ Не вдалося отримати дані")
        else:
            skipped_count += 1
            print(f"   ⏭️ Вже є в базі, пропускаю...")

    print("\n" + "=" * 80)
    print(f"📊 Статистика: Нових: {new_articles_count}, Пропущено: {skipped_count}")
    print("=" * 80)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ Помилка: {e}")