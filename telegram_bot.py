import html  # Додаємо для безпечного екранування символів
import warnings
warnings.filterwarnings("ignore", category=UserWarning, module="pydantic")

import json
import os
import asyncio
from aiogram import Bot, Dispatcher, types, F, BaseMiddleware
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.types import FSInputFile, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery

import config
from scrapers.bleacher_report import BleacherReportScraper
from storage import NewsStorage
from translator import NBATranslator

# --- ЗАХИСТ ---
class AccessMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        if event.from_user.id not in config.ADMIN_IDS:
            if isinstance(event, types.Message):
                await event.answer(f"⛔️ Доступ заборонено. Твій ID: {event.from_user.id}")
            return
        return await handler(event, data)

bot = Bot(token=config.TELEGRAM_BOT_TOKEN)
dp = Dispatcher()
dp.message.outer_middleware(AccessMiddleware())
dp.callback_query.outer_middleware(AccessMiddleware())

class EditPost(StatesGroup):
    waiting_for_text = State()

# --- КЛАВІАТУРИ ---
def get_main_kb():
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="⚙️ Пошук та переклад новин")],
        [KeyboardButton(text="🏀 Останні новини")]
    ], resize_keyboard=True)

def get_sub_kb():
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="🔍 Пошук"), KeyboardButton(text="✍️ Переклад")],
        [KeyboardButton(text="⬅️ Назад")]
    ], resize_keyboard=True)

def load_json(path):
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            try: return json.load(f)
            except: return []
    return []

# --- ОБРОБНИКИ ---

@dp.message(Command("start"))
@dp.message(F.text == "⬅️ Назад")
async def cmd_start(message: types.Message):
    await message.answer("🏀 Адмін-панель BasketHub активована.", reply_markup=get_main_kb())

@dp.message(F.text == "⚙️ Пошук та переклад новин")
async def search_menu(message: types.Message):
    await message.answer("Оберіть дію:", reply_markup=get_sub_kb())

@dp.message(F.text == "🔍 Пошук")
async def run_search(message: types.Message):
    status = await message.answer("🔄 Збираю новини...")
    try:
        scraper = BleacherReportScraper()
        storage = NewsStorage()
        links = await asyncio.to_thread(scraper.get_latest_nba_links, 10)
        new_count = 0
        for link in links:
            if storage.is_new(link):
                data = await asyncio.to_thread(scraper.scrape_single_article, link)
                if data:
                    storage.save_article(data)
                    new_count += 1
        await status.edit_text(f"✅ Готово! Знайдено нових: {new_count}")
    except Exception as e:
        await status.edit_text(f"❌ Помилка: {e}")

@dp.message(F.text == "✍️ Переклад")
async def show_raw(message: types.Message):
    raw_data = load_json('./data/news_db.json')
    if not raw_data:
        await message.answer("База порожня!")
        return
    for item in raw_data[-10:][::-1]:
        # Екрануємо заголовок на випадок спецсимволів
        safe_title = html.escape(item['title'])
        cap = f"📌 <b>{safe_title}</b>\n📅 {item.get('published_at', 'Невідомо')}\n🔗 <a href='{item['link']}'>Link</a>\n\n#raw_news"
        await message.answer(cap, parse_mode="HTML", disable_web_page_preview=True)
        await asyncio.sleep(0.3)

@dp.message(F.reply_to_message)
async def translate_reply(message: types.Message):
    if "#raw_news" not in (message.reply_to_message.text or ""): return
    status = await message.answer("🤖 Ollama (Llama 3.1) генерує пост...")
    try:
        title_in_msg = (message.reply_to_message.text or "").split('\n')[0].replace('📌 ', '').strip()
        raw_data = load_json('./data/news_db.json')
        target = next((i for i in raw_data if i['title'] == title_in_msg), None)
        
        if target:
            translator = NBATranslator()
            res = await asyncio.to_thread(translator.generate_tg_post, target['title'], target['content'])
            
            translated_item = target.copy()
            translated_item.update({"tg_title": res['title'], "tg_description": res['description']})
            
            all_trans = load_json('translated_news.json')
            all_trans.append(translated_item)
            with open('translated_news.json', 'w', encoding='utf-8') as f:
                json.dump(all_trans, f, ensure_ascii=False, indent=4)
                
            await status.edit_text(f"✅ Перекладено:\n<b>{html.escape(res['title'])}</b>", parse_mode="HTML")
    except Exception as e:
        await status.edit_text(f"❌ Помилка: {e}")

@dp.message(F.text == "🏀 Останні новини")
async def send_translated(message: types.Message):
    news = load_json('translated_news.json')
    if not news:
        await message.answer("Немає перекладених новин!")
        return

    for item in news[-5:]:
        # 1. Екрануємо динамічні дані, щоб уникнути помилок парсингу HTML
        title = html.escape(item.get('tg_title', ''))
        desc = html.escape(item.get('tg_description', ''))
        date = item.get('published_at', 'Невідомо')
        link = item.get('link', '')
        
        # 2. Формуємо шаблон підпису
        caption_template = "<b>{}</b>\n\n{}\n\n━━━━━━━━━━━━━━\n📅 {}\n🔗 <a href='{}'>Оригінал</a>"
        
        # Перевірка довжини: фото дозволяє лише 1024 символи в caption
        # Якщо задовго — ріжемо description до безпечного ліміту
        total_len = len(caption_template.format(title, desc, date, link))
        if total_len > 1024:
            # Лишаємо запас 100 символів на теги та посилання
            available_space = 1024 - len(caption_template.format(title, "", date, link)) - 10
            desc = desc[:available_space] + "..."
            
        caption = caption_template.format(title, desc, date, link)
            
        kb = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="🚀 Публікувати", callback_data="publish_clean"),
            InlineKeyboardButton(text="✏️ Редагувати", callback_data="edit_post")
        ]])
        
        img = item.get('local_image')
        try:
            if img and os.path.exists(img):
                await message.answer_photo(photo=FSInputFile(img), caption=caption, parse_mode="HTML", reply_markup=kb)
            else:
                await message.answer(caption, parse_mode="HTML", reply_markup=kb)
        except Exception as e:
            await message.answer(f"❌ Помилка виводу посту: {e}")
        await asyncio.sleep(0.5)

@dp.callback_query(F.data == "publish_clean")
async def publish(callback: CallbackQuery):
    try:
        # Витягуємо чистий текст без розділової лінії та дати для каналу
        text = callback.message.html_text.split("━━━━━━━━━━━━━━")[0].strip()
        final = f"{text}\n\n🔥 <a href='https://t.me/Basket_Hub'>BasketHub</a> 🔥"
        
        if callback.message.photo:
            await bot.send_photo(config.CHANNEL_ID, callback.message.photo[-1].file_id, caption=final, parse_mode="HTML")
        else:
            await bot.send_message(config.CHANNEL_ID, final, parse_mode="HTML")
        await callback.answer("✅ Опубліковано!")
    except Exception as e:
        await callback.answer(f"❌ Помилка публікації: {e}", show_alert=True)

@dp.callback_query(F.data == "edit_post")
async def start_editing(callback: CallbackQuery, state: FSMContext):
    await state.update_data(msg_id=callback.message.message_id)
    await state.set_state(EditPost.waiting_for_text)
    cancel_kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="❌ Скасувати", callback_data="cancel_edit")]])
    await callback.message.answer("📝 Надішли новий текст:", parse_mode="HTML", reply_markup=cancel_kb)
    await callback.answer()

@dp.callback_query(F.data == "cancel_edit")
async def cancel_edit(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    try: await callback.message.delete()
    except: pass
    await callback.answer("Скасовано.")

@dp.message(EditPost.waiting_for_text)
async def process_new_text(message: types.Message, state: FSMContext):
    data = await state.get_data()
    msg_id = data.get('msg_id')
    # Тут використовуємо .html_text, щоб зберегти форматування, яке ввів юзер
    new_text = message.html_text
    updated_caption = f"{new_text}\n\n━━━━━━━━━━━━━━\n⚠️ <i>Відредаговано вручну</i>"

    publish_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚀 Опублікувати", callback_data="publish_clean"),
         InlineKeyboardButton(text="✏️ Ще раз", callback_data="edit_post")]
    ])

    try:
        await bot.edit_message_caption(chat_id=message.chat.id, message_id=msg_id, caption=updated_caption, reply_markup=publish_kb, parse_mode="HTML")
    except:
        await bot.edit_message_text(chat_id=message.chat.id, message_id=msg_id, text=updated_caption, reply_markup=publish_kb, parse_mode="HTML")

    await message.answer("✅ Оновлено!")
    await state.clear()

async def main():
    print("🚀 БОТ ГОТОВИЙ (Ollama + Safe HTML)")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())