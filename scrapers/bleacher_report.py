import feedparser
import time
from datetime import datetime
from bs4 import BeautifulSoup
import re
from .base_scraper import BaseScraper

class BleacherReportScraper(BaseScraper):
    def __init__(self):
        super().__init__()
        self.rss_url = "https://feeds.bleacherreport.com/articles"
        self.nba_page_url = "https://bleacherreport.com/nba"

    def scrape(self):
        print(f"[{self.__class__.__name__}] Починаю глибокий збір даних...")
        
        articles = self._get_nba_articles_from_rss(limit=5)
        videos = self._get_video_highlights(limit=5)
        
        return articles + videos

    def _get_full_article_text(self, url):
        """Більш надійний метод витягування тексту статті"""
        html = self.get_html(url)
        if not html:
            return "Не вдалося отримати зміст."

        soup = BeautifulSoup(html, 'html.parser')
        
        article_tag = soup.find('article')
        target = article_tag if article_tag else soup.find('body')
        
        if target:
            paragraphs = target.find_all('p')
            text_parts = []
            
            for p in paragraphs:
                txt = p.get_text(strip=True)
                if len(txt) > 60: 
                    text_parts.append(txt)
            
            if text_parts:
                full_text = "\n\n".join(text_parts[:10])
                return full_text
                
        return "Текст статті не знайдено."

    def get_latest_nba_links(self, limit=10):
        """Збирає посилання прямо з головної сторінки NBA (без затримок RSS)"""
        print(f"[{self.__class__.__name__}] Парсинг головної сторінки /nba для отримання LIVE новин...")
        html = self.get_html(self.nba_page_url)
        if not html:
            return []

        soup = BeautifulSoup(html, 'html.parser')
        links = []

        # На Bleacher Report посилання на статті знаходяться в тегах <a> 
        # всередині карток новин. Ми шукаємо посилання, що містять '/articles/'
        # Використовуємо набір (set), щоб не дублювати одне й те саме посилання
        seen = set()
        
        # Шукаємо всі посилання, які ведуть на статті
        for a in soup.find_all('a', href=re.compile(r'/articles/\d+')):
            href = a['href']
            
            # Перетворюємо відносні посилання у повні
            full_url = f"https://bleacherreport.com{href}" if href.startswith('/') else href
            
            # Очищуємо від параметрів (все, що після символу '?')
            clean_url = full_url.split('?')[0]

            if clean_url not in seen:
                links.append(clean_url)
                seen.add(clean_url)
            
            if len(links) >= limit:
                break
                
        return links

    def _get_fresh_rss_links(self, threshold_date):
        """Шукає в RSS тільки NBA пости, що з'явилися після threshold_date"""
        print(f"[{self.__class__.__name__}] Перевірка RSS стрічки...")
        print(f"   🕐 Поточний час: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"   📅 Шукаю новини після: {threshold_date.strftime('%Y-%m-%d %H:%M:%S')}")
        
        feed = feedparser.parse(self.rss_url)
        print(f"   📊 Всього записів у фіді: {len(feed.entries)}")
        
        fresh_links = []
        nba_total = 0
        fresh_nba = 0
        old_nba = 0
        
        for entry in feed.entries:
            categories = [tag.term for tag in entry.get('tags', [])]
            
            if 'NBA' not in categories:
                continue
            
            nba_total += 1

            if hasattr(entry, 'published_parsed'):
                post_date = datetime.fromtimestamp(time.mktime(entry.published_parsed))
                
                if post_date > threshold_date:
                    hours_ago = (datetime.now() - post_date).total_seconds() / 3600
                    fresh_links.append(entry.link)
                    fresh_nba += 1
                    
                    if fresh_nba <= 3:
                        print(f"   ✅ Свіжа #{fresh_nba}: {entry.title[:50]}... ({hours_ago:.1f}h тому)")
                else:
                    old_nba += 1
        
        print(f"\n   📊 Статистика:")
        print(f"      🏀 Всього NBA записів: {nba_total}")
        print(f"      🆕 Свіжих (< порогу): {fresh_nba}")
        print(f"      📅 Старих: {old_nba}")
        
        if fresh_nba == 0 and nba_total > 0:
            print(f"\n   ⚠️  УВАГА: Знайдено {nba_total} NBA статей, але всі старіші за поріг!")
            newest_date = None
            newest_title = None
            for entry in feed.entries:
                categories = [tag.term for tag in entry.get('tags', [])]
                if 'NBA' in categories and hasattr(entry, 'published_parsed'):
                    post_date = datetime.fromtimestamp(time.mktime(entry.published_parsed))
                    if newest_date is None or post_date > newest_date:
                        newest_date = post_date
                        newest_title = entry.title
            
            if newest_date:
                hours_ago = (datetime.now() - newest_date).total_seconds() / 3600
                print(f"      📰 Найсвіжіша NBA стаття: {newest_title[:50]}...")
                print(f"      ⏰ Опублікована: {hours_ago:.1f} годин тому")
        
        return fresh_links

    def scrape_single_article(self, url):
        """Глибокий парсинг конкретної статті: заголовок, текст, фото, дата"""
        html = self.get_html(url)
        if not html:
            return None

        soup = BeautifulSoup(html, 'html.parser')
        
        # 1. Заголовок
        title_tag = soup.find('h1')
        title = title_tag.get_text(strip=True) if title_tag else "No Title"

        # 2. Головна картинка
        image_url = self._extract_main_image(soup)
        
        # 3. Повний текст
        full_text = self._extract_all_paragraphs(soup)

        # 4. ДАТА ПУБЛІКАЦІЇ (Нове!)
        published_at = "Невідомо"
        date_meta = soup.find('meta', property='article:published_time')
        if date_meta and date_meta.get('content'):
            # Перетворюємо формат 2026-01-28T15:30:00Z на 2026-01-28 15:30
            raw_date = date_meta['content']
            published_at = raw_date.replace('T', ' ').split('.')[0].replace('Z', '')[:16]

        return {
            'title': title,
            'image_url': image_url,
            'content': full_text,
            'link': url,
            'published_at': published_at  # Зберігаємо в базу
        }

    def _extract_main_image(self, soup):
        """Витягує посилання на головне фото"""
        img_tag = soup.find('img', id="id/article/header/media/image_media/img")
        if img_tag and img_tag.get('src'):
            return img_tag['src']
        
        picture = soup.find('picture')
        if picture:
            img = picture.find('img')
            if img: return img.get('src')
        return None

    def _extract_all_paragraphs(self, soup):
        """Збирає всі смислові абзаци статті"""
        article_elements = soup.find_all('div', id=re.compile(r'id/article/slide/\d+/element/\d+'))
        
        text_parts = []
        for element in article_elements:
            p = element.find('p')
            if p:
                txt = p.get_text(separator=' ', strip=True)
                txt = re.sub(r'\s+', ' ', txt)
                if len(txt) > 40:
                    text_parts.append(txt)
        
        if not text_parts:
            paragraphs = soup.find_all('p', class_=re.compile(r'css-1vqr2el|article__medium', re.I))
            for p in paragraphs:
                txt = p.get_text(strip=True)
                if len(txt) > 40 and txt not in text_parts:
                    text_parts.append(txt)
        
        return "\n\n".join(text_parts)

    def _get_nba_articles_from_rss(self, limit=5):
        feed = feedparser.parse(self.rss_url)
        nba_posts = []
        
        for entry in feed.entries:
            categories = [tag.term for tag in entry.get('tags', [])]
            if 'NBA' in categories:
                print(f"   📖 Читаю статтю: {entry.title[:40]}...")
                
                full_content = self._get_full_article_text(entry.link)
                
                nba_posts.append({
                    'type': 'article',
                    'source': 'Bleacher Report',
                    'title': entry.title,
                    'link': entry.link,
                    'content': full_content
                })
                
                if len(nba_posts) >= limit:
                    break
        return nba_posts

    def _get_video_highlights(self, limit=5):
        """Пошук відео на сторінці"""
        html = self.get_html(self.nba_page_url)
        if not html: return []
        
        soup = BeautifulSoup(html, 'html.parser')
        videos = []
        
        video_elements = soup.find_all('div', {'data-analytics-content-type': 'VIDEO'})

        for element in video_elements:
            title = element.get('data-analytics-target-text')
            if not title:
                title_elem = element.find(['h2', 'h3', 'p'], class_=re.compile(r'.*title.*', re.I))
                title = title_elem.get_text(strip=True) if title_elem else None

            if title:
                videos.append({
                    'type': 'video',
                    'source': 'Bleacher Report',
                    'title': title.strip(),
                    'link': self.nba_page_url,
                    'duration': self._extract_duration(element)
                })

            if len(videos) >= limit:
                break
        return videos

    def _extract_duration(self, element):
        """Допоміжний метод для пошуку тривалості відео"""
        duration_elem = element.find(string=re.compile(r'\d{1,2}:\d{2}'))
        return duration_elem.strip() if duration_elem else None