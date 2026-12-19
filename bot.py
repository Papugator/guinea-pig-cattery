import telebot
from telebot import types
import os
import sqlite3
from database import DB_PATH, get_db_connection

# ==============================================================================
# НАСТРОЙКИ (Вставь свои данные)
# ==============================================================================
BOT_TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])

bot = telebot.TeleBot(BOT_TOKEN)

# Хранилище временных данных при создании свинки
user_states = {}

def is_admin(message):
    return message.from_user.id == ADMIN_ID

# Главная клавиатура
def main_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add("📋 Список свинок", "➕ Добавить свинку")
    markup.add("🔄 Сменить статус", "❌ Удалить свинку")
    return markup

@bot.message_handler(commands=['start'])
def start_cmd(message):
    if not is_admin(message):
        bot.reply_to(message, "⛔ Доступ запрещен. Вы не являетесь администратором питомника.")
        return
    bot.send_message(message.chat.id, "👋 Привет, хозяин питомника! Чем займемся?", reply_markup=main_keyboard())

# ==============================================================================
# 1. СПИСОК СВИНОК
# ==============================================================================
@bot.message_handler(func=lambda msg: msg.text == "📋 Список свинок")
def list_pigs(message):
    if not is_admin(message): return
    conn = get_db_connection()
    pigs = conn.execute("SELECT id, name, breed, price, status FROM pigs ORDER BY id DESC").fetchall()
    conn.close()

    if not pigs:
        bot.send_message(message.chat.id, "В базе пока нет ни одной свинки.")
        return

    text = "🐹 **Актуальный список на сайте:**\n\n"
    for p in pigs:
        icon = "🟢" if p["status"] == "В наличии" else "🟡"
        text += f"{icon} **#{p['id']} {p['name']}** ({p['breed']})\n💰 {p['price']} ₽ — *{p['status']}*\n\n"
    
    bot.send_message(message.chat.id, text, parse_mode="Markdown")

# ==============================================================================
# 2. СМЕНА СТАТУСА (В наличии / Забронирован)
# ==============================================================================
@bot.message_handler(func=lambda msg: msg.text == "🔄 Сменить статус")
def change_status_start(message):
    if not is_admin(message): return
    msg = bot.send_message(message.chat.id, "Введите номер (ID) свинки, которой хотите изменить статус:")
    bot.register_next_step_handler(msg, process_status_pig_id)

def process_status_pig_id(message):
    if not message.text.isdigit():
        bot.send_message(message.chat.id, "❌ Ошибка: нужно ввести только число (номер). Попробуйте снова.")
        return
    pig_id = int(message.text)
    
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("🟢 В наличии", callback_data=f"status_{pig_id}_В наличии"),
        types.InlineKeyboardButton("🟡 Забронирован", callback_data=f"status_{pig_id}_Забронирован")
    )
    bot.send_message(message.chat.id, f"Выберите новый статус для свинки #{pig_id}:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("status_"))
def callback_status(call):
    _, pig_id, new_status = call.data.split("_")
    conn = get_db_connection()
    conn.execute("UPDATE pigs SET status = ? WHERE id = ?", (new_status, pig_id))
    conn.commit()
    conn.close()
    bot.edit_message_text(f"✅ Статус свинки #{pig_id} успешно изменен на: *{new_status}*", call.message.chat.id, call.message.message_id, parse_mode="Markdown")

# ==============================================================================
# 3. УДАЛЕНИЕ СВИНКИ
# ==============================================================================
@bot.message_handler(func=lambda msg: msg.text == "❌ Удалить свинку")
def delete_pig_start(message):
    if not is_admin(message): return
    msg = bot.send_message(message.chat.id, "Введите номер (ID) свинки, которую нужно удалить с сайта:")
    bot.register_next_step_handler(msg, process_delete_pig)

def process_delete_pig(message):
    if not message.text.isdigit():
        bot.send_message(message.chat.id, "❌ Нужно ввести число. Отмена.")
        return
    pig_id = int(message.text)
    conn = get_db_connection()
    conn.execute("DELETE FROM pigs WHERE id = ?", (pig_id,))
    conn.commit()
    conn.close()
    bot.send_message(message.chat.id, f"🗑️ Свинка #{pig_id} навсегда удалена с сайта!")

# ==============================================================================
# 4. ДОБАВЛЕНИЕ СВИНКИ (ПОШАГОВЫЙ МАСТЕР)
# ==============================================================================
@bot.message_handler(func=lambda msg: msg.text == "➕ Добавить свинку")
def add_pig_start(message):
    if not is_admin(message): return
    user_states[message.chat.id] = {}
    msg = bot.send_message(message.chat.id, "Шаг 1 из 5: Напишите кличку свинки (например, *Кекс*):", parse_mode="Markdown")
    bot.register_next_step_handler(msg, step_name)

def step_name(message):
    user_states[message.chat.id]["name"] = message.text
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    markup.add("Гладкошерстная", "Розеточная")
    msg = bot.send_message(message.chat.id, "Шаг 2 из 5: Выберите или напишите породу:", reply_markup=markup)
    bot.register_next_step_handler(msg, step_breed)

def step_breed(message):
    user_states[message.chat.id]["breed"] = message.text
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    markup.add("Самец", "Самка")
    msg = bot.send_message(message.chat.id, "Шаг 3 из 5: Выберите пол:", reply_markup=markup)
    bot.register_next_step_handler(msg, step_gender)

def step_gender(message):
    user_states[message.chat.id]["gender"] = message.text
    msg = bot.send_message(message.chat.id, "Шаг 4 из 5: Напишите цену числом (например, 4500):", reply_markup=types.ReplyKeyboardRemove())
    bot.register_next_step_handler(msg, step_price)

def step_price(message):
    if not message.text.isdigit():
        bot.send_message(message.chat.id, "❌ Цена должна быть числом. Начните добавление заново.")
        return
    user_states[message.chat.id]["price"] = int(message.text)
    user_states[message.chat.id]["age"] = "2 мес." # Базовый возраст
    msg = bot.send_message(message.chat.id, "Шаг 5 из 5: Отправьте ФОТОГРАФИЮ свинки прямо сюда в чат:")
    bot.register_next_step_handler(msg, step_photo)

def step_photo(message):
    if not message.photo:
        bot.send_message(message.chat.id, "❌ Это не фотография! Добавление отменено.", reply_markup=main_keyboard())
        return
    
    # Скачиваем фото лучшего качества
    photo_file = bot.get_file(message.photo[-1].file_id)
    downloaded_file = bot.download_file(photo_file.file_path)
    
    filename = f"pig_tg_{message.photo[-1].file_id[:10]}.jpg"
    filepath = os.path.join("uploads", filename)
    os.makedirs("uploads", exist_ok=True)
    
    with open(filepath, 'wb') as new_file:
        new_file.write(downloaded_file)
        
    data = user_states[message.chat.id]
    image_url = f"/uploads/{filename}"

    # Сохраняем в базу SQLite
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO pigs (name, breed, gender, age, price, status, image_url, description)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (data["name"], data["breed"], data["gender"], data["age"], data["price"], "В наличии", image_url, "Ручной малыш из питомника."))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()

    bot.send_message(
        message.chat.id, 
        f"🎉 **Свинка #{new_id} ({data['name']}) успешно опубликована на сайте!**\nПроверьте сайт — она уже там.",
        reply_markup=main_keyboard(),
        parse_mode="Markdown"
    )

if __name__ == "__main__":
    print("🤖 Telegram-бот админки успешно запущен и слушает команды...")
    bot.infinity_polling()