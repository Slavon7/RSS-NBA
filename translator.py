import ollama
import json
import os
import re

class NBATranslator:
    def __init__(self):
        # Використовуємо твій новий вибір — Gemma 3 12b
        self.model_name = "gemma3:12b"

    def generate_tg_post(self, title, content):
        """Генерує пост у твоєму улюбленому стилі"""
        full_text = f"Title: {title}\nContent: {content}"
        
        # Твій ідеальний промпт
        prompt = (
            f"Ти — топовий український спортивний журналіст та адмін ТГ-каналу про НБА. "
            f"Твій стиль: зухвалий, експертний, з купою сленгу. \n\n"
            f"ПРОЧИТАЙ ЦЮ НОВИНУ І ЗРОБИ ПОСТ:\n{full_text}\n\n"
            f"СУВОРІ ПРАВИЛА:\n"
            f"1. Назви команд (наприклад: Lakers, Celtics, Warriors) НЕ ПЕРЕКЛАДАЙ.\n"
            f"2. Заголовок БЕЗ КАПСУ (звичайний регістр), з емодзі.\n"
            f"3. Опис розбий на 2 блоки з відступом. СУМАРНА ДОВЖИНА опису — максимум 600 символів.\n"
            f"4. Пиши стисло, тільки найгарячіші факти.\n\n"
            f"ФОРМАТ ВІДПОВІДІ:\nЗАГОЛОВОК\n===\nОПИС"
        )
        
        try:
            # Запит до Ollama
            response = ollama.generate(model=self.model_name, prompt=prompt)
            raw_text = response['response'].strip()
            
            # На всяк випадок чистимо від можливих думок ШІ (якщо захочеш deepseek)
            clean_text = re.sub(r'<think>.*?</think>', '', raw_text, flags=re.DOTALL).strip()
            
            if "===" in clean_text:
                parts = clean_text.split("===", 1)
                return {
                    "title": parts[0].strip().replace('*', ''), 
                    "description": parts[1].strip().replace('*', '')
                }
            
            # Якщо ШІ забув про розділювач
            return {"title": "🏀 Гарячий інсайд", "description": clean_text}
            
        except Exception as e:
            print(f"❌ Помилка моделі {self.model_name}: {e}")
            return {"title": "❌ Помилка", "description": "ШІ тимчасово поза грою."}