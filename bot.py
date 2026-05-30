import os
import telebot
import requests
from dotenv import load_dotenv
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

# Load environment variables from the .env file
load_dotenv()
telegram_bot = telebot.TeleBot(os.getenv('bot_token'))

# ==========================================
# HELPER FUNCTIONS (Steam API)
# ==========================================

# Search for games via Steam API and return top 5 results
def game_details(game_name):
    server_url = f"https://store.steampowered.com/api/storesearch/?term={game_name}&l=russian&cc=kz"
    data = requests.get(server_url).json()
    results = []

    if data.get('total', 0) > 0 and data.get('items'):
        for item in data['items'][:5]:
            results.append({
                'name': item.get('name', 'Без названия'),
                'id': item.get('id', 'нет id')
            })
    return results

# Fetch detailed game information from the Steam API
def get_game_info(app_id): 
    url = f"https://store.steampowered.com/api/appdetails?appids={app_id}&l=russian&cc=kz"
    data = requests.get(url).json()
    app_data = data.get(str(app_id), {})
    if not app_data.get("success"):
        return None
    return app_data.get("data")

# ==========================================
# BOT HANDLERS (Telegram Logic)
# ==========================================

# Handle the /start command
@telegram_bot.message_handler(commands=['start'])
def start(message):
    telegram_bot.reply_to(message, "Привет! Я Steam Bot. Я могу помочь тебе найти информацию о играх!")

# Handle incoming text messages (game search queries)
@telegram_bot.message_handler(func=lambda message: True)
def handle_message(message):
    games = game_details(message.text)
    if not games:
        telegram_bot.reply_to(message, "Игра не найдена. Попробуй другое название.")
        return
    keyboard = InlineKeyboardMarkup()
    for game in games:
        keyboard.add(InlineKeyboardButton(game['name'], callback_data=f"game:{game['id']}"))
    telegram_bot.reply_to(message, "Выберите игру:", reply_markup=keyboard)

# Handle game selection from the inline keyboard
@telegram_bot.callback_query_handler(func=lambda call: call.data.startswith("game:"))
def handle_game_selection(call):
    app_id = call.data.split(":")[1]
    telegram_bot.answer_callback_query(call.id)
    info = get_game_info(app_id)
    
    price = info.get("price_overview", {})
    final = price.get("final_formatted")
    initial = price.get("initial_formatted")
    discount = price.get("discount_percent", 0)
    
    if info.get("is_free"):
        price_text = "Цена: <b>Бесплатно!</b>"
    elif discount > 0:
        price_text = (
        f"Цена cейчас: <b>{final}</b> | "  
        f"Цена раньше: <s>{initial}</s> | " 
        f"Скидка: {discount}%"
    )
    else: 
        price_text = f"Цена: <b>{final}</b>"
        
    if not info:
        telegram_bot.send_message(call.message.chat.id, "Не удалось получить информацию об игре.")
        return
        
    header_image = info.get("header_image")
    description = info.get('short_description', 'Нет описания')
    name = info.get('name', 'Без названия')
    text = f"<b>{name}</b>\n\n{description}\n\n{price_text}"
    
    if header_image:
        telegram_bot.send_photo(call.message.chat.id, photo=header_image, caption=text, parse_mode='HTML')
    else:
        telegram_bot.send_message(call.message.chat.id, text, parse_mode='HTML')

# ==========================================
# MAIN EXECUTION
# ==========================================

if __name__ == "__main__":
    print("🤖 Бот запущен...")
    try:
        telegram_bot.polling()
    except KeyboardInterrupt:
        print("Бот отключен (остановлен вручную).")
    except Exception as e:
        print(f"Бот отключен из-за ошибки: {e}")
    finally:
        print("⛔️ Бот отключен.")