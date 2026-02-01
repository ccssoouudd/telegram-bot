import logging
import random
import string
import os
from aiogram import Bot, Dispatcher, types
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils import executor

# Рекомендуется использовать переменные окружения для токена
API_TOKEN = os.getenv('BOT_TOKEN', '8416065847:AAHGUkYMudYwi03BXelQJNehzgfFqhmUkl8')

# Список админов (Telegram ID)
ADMINS = [6058712939, 987654321]  # <-- замените на ID ваших админов

logging.basicConfig(level=logging.INFO)

bot = Bot(token=API_TOKEN)
dp = Dispatcher(bot)

# Хранение уже сгенерированных кодов
generated_codes = set()

# Данные о категориях и товарах с URL картинок
categories = {
    "Категория 1": [
        {"name": "Товар 1.1", "desc": "Описание товара 1.1", "image": "https://example.com/item11.jpg", "link": "https://example.com/1.1"},
        {"name": "Товар 1.2", "desc": "Описание товара 1.2", "image": "https://example.com/item12.jpg", "link": "https://example.com/1.2"}
    ],
    "Категория 2": [
        {"name": "Товар 2.1", "desc": "Описание товара 2.1", "image": "https://example.com/item21.jpg", "link": "https://example.com/2.1"},
        {"name": "Товар 2.2", "desc": "Описание товара 2.2", "image": "https://example.com/item22.jpg", "link": "https://example.com/2.2"}
    ],
    "Категория 3": [
        {"name": "Товар 3.1", "desc": "Описание товара 3.1", "image": "https://example.com/item31.jpg", "link": "https://example.com/3.1"},
        {"name": "Товар 3.2", "desc": "Описание товара 3.2", "image": "https://example.com/item32.jpg", "link": "https://example.com/2.2"}
    ]
}

WELCOME_IMAGE = "https://example.com/welcome.jpg"      # Картинка приветствия
UNKNOWN_IMAGE = "https://example.com/unknown.jpg"      # Картинка для неизвестных сообщений

# Функция генерации уникального кода
def generate_unique_code(length=8):
    while True:
        code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))
        if code not in generated_codes:
            generated_codes.add(code)
            return code

# Клавиатура категорий
def get_categories_keyboard():
    kb = InlineKeyboardMarkup(row_width=1)
    for cat in categories.keys():
        kb.add(InlineKeyboardButton(cat, callback_data=f"category_{cat}"))
    return kb

# Клавиатура товаров
def get_items_keyboard(category_name):
    kb = InlineKeyboardMarkup(row_width=1)
    for item in categories[category_name]:
        kb.add(InlineKeyboardButton(item['name'], callback_data=f"item_{category_name}_{item['name']}"))
    return kb

# Клавиатура возврата к приветствию
def get_back_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("Вернуться в начало", callback_data="back_to_start"))
    return kb

# /start
@dp.message_handler(commands=['start'])
async def send_welcome(message: types.Message):
    try:
        await message.answer_photo(WELCOME_IMAGE, caption="Привет! Выберите категорию:", reply_markup=get_categories_keyboard())
    except Exception as e:
        logging.error(f"Error sending welcome photo: {e}")
        await message.answer("Привет! Выберите категорию:", reply_markup=get_categories_keyboard())

# Обработка кнопок категорий и товаров
@dp.callback_query_handler(lambda c: True)
async def process_callback(callback_query: types.CallbackQuery):
    data = callback_query.data

    if data.startswith("category_"):
        category_name = data.split("category_")[1]
        await bot.send_message(callback_query.from_user.id, f"Вы выбрали {category_name}. Выберите товар:", 
                               reply_markup=get_items_keyboard(category_name))

    elif data.startswith("item_"):
        _, category_name, item_name = data.split("_", 2)
        item = next(x for x in categories[category_name] if x['name'] == item_name)
        code = generate_unique_code()

        # Отправка пользователю
        try:
            await bot.send_photo(callback_query.from_user.id, item['image'], 
                                 caption=f"{item['desc']}\nСсылка: {item['link']}\nВаш код: {code}",
                                 reply_markup=get_back_keyboard())
        except Exception as e:
            logging.error(f"Error sending item photo: {e}")
            await bot.send_message(callback_query.from_user.id, 
                                 f"{item['name']}\n{item['desc']}\nСсылка: {item['link']}\nВаш код: {code}",
                                 reply_markup=get_back_keyboard())

        # Отправка администраторам
        username = callback_query.from_user.username or callback_query.from_user.full_name
        admin_message = f"Новый заказ!\nПользователь: @{username}\nТовар: {item['name']}\nКод: {code}"
        for admin_id in ADMINS:
            try:
                await bot.send_message(admin_id, admin_message)
            except Exception as e:
                logging.error(f"Could not notify admin {admin_id}: {e}")

    elif data == "back_to_start":
        try:
            await bot.send_photo(callback_query.from_user.id, WELCOME_IMAGE, caption="Привет! Выберите категорию:", 
                                 reply_markup=get_categories_keyboard())
        except Exception as e:
            logging.error(f"Error sending welcome photo back: {e}")
            await bot.send_message(callback_query.from_user.id, "Привет! Выберите категорию:", 
                                 reply_markup=get_categories_keyboard())

# Ответ на любое неизвестное сообщение
@dp.message_handler()
async def unknown_message(message: types.Message):
    try:
        await message.answer_photo(UNKNOWN_IMAGE, caption="Я вас не понял. Используйте кнопки.")
    except Exception as e:
        logging.error(f"Error sending unknown photo: {e}")
        await message.answer("Я вас не понял. Используйте кнопки.")

if __name__ == '__main__':
    executor.start_polling(dp, skip_updates=True)
