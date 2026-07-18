import sys
import asyncio

if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

import database as db

# ------------------- НАСТРОЙКИ -------------------
TOKEN = "8822028175:AAEixgs-WPEWQk62bDPM7VhYckjUMlBgXT8"
SERVER_IP = "94.26.248.5:32401"
CHANNEL_LINK = "https://t.me/kvantvanila"
CHANNEL_ID = "@kvantvanila"

# ------------------- ИНИЦИАЛИЗАЦИЯ -------------------
logging.basicConfig(level=logging.INFO)
storage = MemoryStorage()
bot = Bot(token=TOKEN)
dp = Dispatcher(storage=storage)

# ------------------- СОСТОЯНИЯ ДЛЯ РЕГИСТРАЦИИ -------------------
class RegisterForm(StatesGroup):
    nick = State()
    age = State()
    description = State()

# ------------------- КЛАВИАТУРЫ -------------------
def main_keyboard():
    kb = [
        [types.KeyboardButton(text="🔍 Смотреть анкеты")],
        [types.KeyboardButton(text="📝 Моя анкета")],
        [types.KeyboardButton(text="⭐ Топ игроков")],
        [types.KeyboardButton(text="📊 Статистика")]
    ]
    return types.ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

def like_keyboard(user_id):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❤️ Лайк", callback_data=f"like_{user_id}"),
         InlineKeyboardButton(text="⏭️ Пропустить", callback_data="skip")],
        [InlineKeyboardButton(text="⭐ +1 в рейтинг", callback_data=f"rate_{user_id}")],
        [InlineKeyboardButton(text="🚫 Пожаловаться", callback_data=f"complaint_{user_id}")]
    ])
    return kb

def check_subscription_keyboard():
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Подписаться на канал", url=CHANNEL_LINK)],
        [InlineKeyboardButton(text="✅ Проверить подписку", callback_data="check_sub")]
    ])
    return kb

# ------------------- ПРОВЕРКА ПОДПИСКИ -------------------
async def is_subscribed(user_id):
    try:
        member = await bot.get_chat_member(CHANNEL_ID, user_id)
        return member.status in ["member", "administrator", "creator"]
    except:
        return False

# ------------------- КОМАНДА /START -------------------
@dp.message(Command("start"))
async def start(message: types.Message, state: FSMContext):
    await state.clear()
    
    # Проверяем подписку
    if not await is_subscribed(message.from_user.id):
        await message.answer(
            f"🎮 Привет! Для использования бота нужно подписаться на наш канал:\n\n"
            f"📢 {CHANNEL_LINK}\n\n"
            "После подписки нажми кнопку 'Проверить подписку' 👇",
            reply_markup=check_subscription_keyboard()
        )
        return
    
    user = db.get_user(message.from_user.id)
    if user:
        if user[8] == 1:  # is_banned
            await message.answer("🚫 Вы забанены за нарушение правил.")
            return
            
        await message.answer(
            f"👋 С возвращением, {message.from_user.first_name}!\n"
            f"🎮 Ник: {user[2]}\n"
            f"📅 Возраст: {user[3]}\n"
            f"⭐ Рейтинг: {user[5]}\n"  # ИСПРАВЛЕНО: rating на индексе 5
            f"📂 Режим: ⛏️ Выживание (всегда)\n\n"
            "Используй кнопки ниже!",
            reply_markup=main_keyboard()
        )
    else:
        welcome_text = (
            "🎮 **Добро пожаловать в KvantMate!**\n\n"
            "🤝 **Что это за бот?**\n"
            "Это бот для поиска тимейтов в Minecraft. Находи друзей, с которыми будет интересно играть вместе!\n\n"
            "⚡ **Как это работает?**\n"
            "1️⃣ Создай анкету с ником, возрастом и описанием\n"
            "2️⃣ Смотри анкеты других игроков\n"
            "3️⃣ Ставь ❤️, если игрок тебе интересен\n"
            "4️⃣ Если лайк взаимный — вы находите друг друга!\n\n"
            "🔥 **После взаимного лайка:**\n"
            "Вы получите сообщение с IP нашего сервера, где сможете играть вместе!\n\n"
            "📢 **Обязательное условие:**\n"
            "Чтобы пользоваться ботом, нужно быть подписанным на канал @kvantvanila\n\n"
            "👇 **Давай создадим твою анкету!**\n"
            "Напиши свой **игровой ник** (например: _Steve_):\n\n"
            "❌ Для отмены напиши /cancel"
        )
        await message.answer(welcome_text, parse_mode="Markdown")
        await state.set_state(RegisterForm.nick)

# ------------------- ПРОВЕРКА ПОДПИСКИ (callback) -------------------
@dp.callback_query(F.data == "check_sub")
async def check_subscription(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    
    if await is_subscribed(callback.from_user.id):
        await callback.message.edit_text(
            "✅ Подписка подтверждена!\n"
            "Теперь напиши /start для регистрации."
        )
    else:
        await callback.answer("❌ Вы ещё не подписаны! Подпишитесь и нажмите снова.", show_alert=True)

# ------------------- ОТМЕНА -------------------
@dp.message(Command("cancel"))
async def cancel_registration(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("✅ Отменено.", reply_markup=main_keyboard())

# ------------------- РЕГИСТРАЦИЯ: НИК -------------------
@dp.message(RegisterForm.nick)
async def process_nick(message: types.Message, state: FSMContext):
    if len(message.text.strip()) > 30:
        await message.answer("⚠️ Ник слишком длинный! Максимум 30 символов.")
        return
    await state.update_data(nick=message.text.strip())
    await message.answer("📅 Теперь укажи свой **возраст** (только число):")
    await state.set_state(RegisterForm.age)

# ------------------- РЕГИСТРАЦИЯ: ВОЗРАСТ -------------------
@dp.message(RegisterForm.age)
async def process_age(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("⚠️ Введи число! Например: 16")
        return
    
    age = int(message.text)
    if age < 6 or age > 99:
        await message.answer("⚠️ Введи реальный возраст (6-99 лет)")
        return
    
    await state.update_data(age=age)
    await message.answer(
        "✅ Возраст сохранён!\n"
        "📝 Теперь напиши о себе:\n"
        "(Что ищешь, опыт, время игры)",
        reply_markup=types.ReplyKeyboardRemove()
    )
    await state.set_state(RegisterForm.description)

# ------------------- РЕГИСТРАЦИЯ: ОПИСАНИЕ -------------------
@dp.message(RegisterForm.description)
async def process_description(message: types.Message, state: FSMContext):
    data = await state.get_data()
    db.add_user(
        message.from_user.id,
        message.from_user.username,
        data['nick'],
        data['age'],
        message.text.strip()
    )
    
    await state.clear()
    await message.answer(
        f"🎉 Регистрация завершена!\n\n"
        f"👤 Профиль:\n"
        f"Ник: {data['nick']}\n"
        f"Возраст: {data['age']}\n"
        f"Режим: ⛏️ Выживание\n"
        f"О себе: {message.text.strip()}\n\n"
        "Теперь ищи тимейтов!",
        reply_markup=main_keyboard()
    )

# ------------------- МОЯ АНКЕТА -------------------
@dp.message(F.text == "📝 Моя анкета")
async def my_profile(message: types.Message):
    user = db.get_user(message.from_user.id)
    if not user:
        await message.answer("❌ Ты не зарегистрирован! Напиши /start")
        return
    
    await message.answer(
        f"👤 Твоя анкета:\n\n"
        f"🎮 Ник: {user[2]}\n"
        f"📅 Возраст: {user[3]}\n"
        f"⭐ Рейтинг: {user[5]}\n"  # ИСПРАВЛЕНО: rating на индексе 5
        f"⚠️ Жалоб: {user[6]}\n"  # ИСПРАВЛЕНО: complaints на индексе 6
        f"📂 Режим: ⛏️ Выживание\n"
        f"📝 Описание: {user[4]}"  # ИСПРАВЛЕНО: description на индексе 4
    )

# ------------------- СТАТИСТИКА -------------------
@dp.message(F.text == "📊 Статистика")
async def stats(message: types.Message):
    total = db.count_users()
    await message.answer(f"📊 Всего активных игроков: {total}")

# ------------------- ТОП ИГРОКОВ -------------------
@dp.message(F.text == "⭐ Топ игроков")
async def top_players(message: types.Message):
    top = db.get_top_players(10)
    if not top:
        await message.answer("😔 Пока нет рейтинга.")
        return
    
    text = "🏆 **Топ игроков по рейтингу:**\n\n"
    for i, (nick, rating) in enumerate(top, 1):
        text += f"{i}. {nick} — ⭐ {rating}\n"
    
    await message.answer(text, parse_mode="Markdown")

# ------------------- СМОТРЕТЬ АНКЕТЫ -------------------
@dp.message(F.text == "🔍 Смотреть анкеты")
async def view_profiles(message: types.Message):
    user = db.get_user(message.from_user.id)
    if not user:
        await message.answer("❌ Сначала зарегистрируйся! /start")
        return
    
    if user[8] == 1:  # is_banned
        await message.answer("🚫 Ты забанен!")
        return
    
    target = db.get_random_user(message.from_user.id)
    if not target:
        await message.answer("😔 Пока нет других игроков. Загляни позже!")
        return
    
    likes = db.get_user_likes(message.from_user.id)
    if target[0] in likes:
        await message.answer("⏳ Анкеты закончились. Попробуй позже!")
        return
    
    await message.answer(
        f"🎮 **Игрок:** {target[2]}\n"
        f"📅 **Возраст:** {target[3]}\n"
        f"⭐ **Рейтинг:** {target[5]}\n"  # ИСПРАВЛЕНО: rating на индексе 5
        f"📂 **Режим:** ⛏️ Выживание\n"
        f"📝 **О себе:** {target[4]}\n"  # ИСПРАВЛЕНО: description на индексе 4
        f"👤 **TG:** @{target[1] if target[1] else 'нет юзернейма'}",
        parse_mode="Markdown",
        reply_markup=like_keyboard(target[0])
    )

# ------------------- ОБРАБОТЧИК ЛАЙКОВ -------------------
@dp.callback_query(F.data.startswith("like_"))
async def handle_like(callback: types.CallbackQuery):
    await callback.answer()
    target_id = int(callback.data.split("_")[1])
    from_id = callback.from_user.id
    
    # Проверяем, не лайкал ли уже
    if target_id in db.get_user_likes(from_id):
        await callback.message.edit_text("⚠️ Ты уже лайкнул этого игрока.")
        return
    
    # Получаем данные пользователей
    from_user = db.get_user(from_id)
    target_user = db.get_user(target_id)
    
    if not from_user or not target_user:
        await callback.message.edit_text("❌ Ошибка! Пользователь не найден.")
        return
    
    # Добавляем лайк и проверяем на мэтч
    is_match = db.add_like(from_id, target_id)
    
    if is_match:
        # 🔥 ВЗАИМНЫЙ ЛАЙК (МЭТЧ) - отправляем обоим
        match_text = (
            f"🎉 **ВЫ НАШЛИ ТИМЕЙТА!** 🎉\n\n"
            f"👤 {from_user[2]} ({from_user[3]} лет) ❤️ {target_user[2]} ({target_user[3]} лет)\n"
            f"🔥 Взаимная симпатия!\n\n"
            f"⚡ **Теперь вы можете играть вместе!**\n"
            f"📍 **Лучший сервер для игры:** `{SERVER_IP}`\n\n"
            f"🏆 Заходите вдвоём, стройте, выживайте и побеждайте!\n"
            f"💬 Скажите администратору, что вы пришли из бота KvantMate!"
        )
        
        await bot.send_message(from_id, match_text, parse_mode="Markdown")
        await bot.send_message(target_id, match_text, parse_mode="Markdown")
        
        await callback.message.edit_text(
            f"💞 Взаимный лайк! Вы и {target_user[2]} понравились друг другу!\n"
            f"Я отправил вам обоим сообщение с сервером!"
        )
    else:
        # ❤️ ОБЫЧНЫЙ ЛАЙК - уведомляем второго игрока
        await bot.send_message(
            target_id,
            f"❤️ **Вы кому-то понравились!**\n\n"
            f"Игрок **{from_user[2]}** ({from_user[3]} лет) поставил вам лайк ❤️\n\n"
            f"📂 Режим: ⛏️ Выживание\n"
            f"📝 О себе: {from_user[4] if from_user[4] else 'не указано'}\n\n"  # ИСПРАВЛЕНО: description на индексе 4
            f"👉 Зайдите в бот и поставьте ответный лайк, если он вам тоже интересен!\n"
            f"🔍 Нажмите «Смотреть анкеты», чтобы найти его."
        )
        
        await callback.message.edit_text(
            f"❤️ Лайк поставлен!\n"
            f"Я отправил уведомление игроку {target_user[2]}."
        )

# ------------------- ОБРАБОТЧИК РЕЙТИНГА -------------------
@dp.callback_query(F.data.startswith("rate_"))
async def handle_rating(callback: types.CallbackQuery):
    await callback.answer()
    target_id = int(callback.data.split("_")[1])
    from_id = callback.from_user.id
    
    if from_id == target_id:
        await callback.answer("❌ Нельзя ставить рейтинг себе!", show_alert=True)
        return
    
    success = db.add_rating(from_id, target_id)
    if success:
        await callback.answer("⭐ +1 к рейтингу!", show_alert=True)
        await callback.message.edit_text("⭐ Рейтинг обновлён!")
    else:
        await callback.answer("⚠️ Ты уже ставил рейтинг этому игроку!", show_alert=True)

# ------------------- ОБРАБОТЧИК ЖАЛОБ -------------------
@dp.callback_query(F.data.startswith("complaint_"))
async def handle_complaint(callback: types.CallbackQuery):
    await callback.answer()
    target_id = int(callback.data.split("_")[1])
    from_id = callback.from_user.id
    
    if from_id == target_id:
        await callback.answer("❌ Нельзя жаловаться на себя!", show_alert=True)
        return
    
    is_banned = db.add_complaint(from_id, target_id, "Жалоба от пользователя")
    
    if is_banned:
        await bot.send_message(
            target_id,
            "🚫 Вы получили 3 жалобы и были автоматически забанены.\n"
            "Для разблокировки обратитесь к администратору."
        )
        await callback.answer("⚠️ Пользователь забанен за 3 жалобы!", show_alert=True)
    else:
        await callback.answer("🚫 Жалоба отправлена!", show_alert=True)
    
    await callback.message.edit_text("🚫 Жалоба отправлена модерации.")

# ------------------- ПРОПУСК -------------------
@dp.callback_query(F.data == "skip")
async def handle_skip(callback: types.CallbackQuery):
    await callback.answer()
    await callback.message.edit_text("⏭️ Пропущено. Нажми 'Смотреть анкеты' снова.")

# ------------------- ЗАПУСК -------------------
async def main():
    print("✅ Бот KvantMate запущен!")
    print(f"📢 Канал: {CHANNEL_ID}")
    print(f"🎮 Сервер: {SERVER_IP}")
    print("📂 Режим: ⛏️ Выживание (только)")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())