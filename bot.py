"""
Main Bot Module
Telegram bot for mood and productivity tracking
"""

import telebot
from telebot import types
import time as time_module  
import threading
from datetime import datetime, date, time
import config 
from db_handler import DatabaseHandler
from analyzer import DataAnalyzer
import io


bot = telebot.TeleBot(config.BOT_TOKEN)

db = DatabaseHandler(config.DB_PATH)

analyzer = DataAnalyzer(db)

STATE_WAITING_MOOD = 'waiting_mood'
STATE_WAITING_WORK_HOURS = 'waiting_work_hours'
STATE_WAITING_SLEEP_HOURS = 'waiting_sleep_hours'
STATE_WAITING_COMMENT = 'waiting_comment'
STATE_WAITING_CUSTOM_WORK = 'waiting_custom_work'
STATE_WAITING_CUSTOM_SLEEP = 'waiting_custom_sleep'
STATE_CONFIRM_CLEAR = 'confirm_clear'


def create_main_keyboard():
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn_add = types.KeyboardButton('➕ Записать день')
    btn_stats = types.KeyboardButton('📊 Статистика')
    btn_history = types.KeyboardButton('📜 История')
    btn_settings = types.KeyboardButton('⚙️ Настройки')
    keyboard.add(btn_add, btn_stats)
    keyboard.add(btn_history, btn_settings)
    return keyboard


def create_mood_inline_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=5)
    buttons = [
        types.InlineKeyboardButton("1 😞", callback_data="mood_1"),
        types.InlineKeyboardButton("2 😐", callback_data="mood_2"),
        types.InlineKeyboardButton("3 🙂", callback_data="mood_3"),
        types.InlineKeyboardButton("4 😊", callback_data="mood_4"),
        types.InlineKeyboardButton("5 🤩", callback_data="mood_5"),
    ]
    keyboard.add(*buttons)
    return keyboard


def create_work_hours_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=4)
    buttons = [
        types.InlineKeyboardButton("0.5 ч", callback_data="work_0.5"),
        types.InlineKeyboardButton("1 ч", callback_data="work_1"),
        types.InlineKeyboardButton("2 ч", callback_data="work_2"),
        types.InlineKeyboardButton("4 ч", callback_data="work_4"),
        types.InlineKeyboardButton("6 ч", callback_data="work_6"),
        types.InlineKeyboardButton("8 ч", callback_data="work_8"),
        types.InlineKeyboardButton("Другое...", callback_data="work_custom"),
    ]
    keyboard.add(*buttons)
    return keyboard


def create_sleep_hours_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=4)
    buttons = [
        types.InlineKeyboardButton("5 ч", callback_data="sleep_5"),
        types.InlineKeyboardButton("6 ч", callback_data="sleep_6"),
        types.InlineKeyboardButton("7 ч", callback_data="sleep_7"),
        types.InlineKeyboardButton("8 ч", callback_data="sleep_8"),
        types.InlineKeyboardButton("9 ч", callback_data="sleep_9"),
        types.InlineKeyboardButton("10 ч", callback_data="sleep_10"),
        types.InlineKeyboardButton("Другое...", callback_data="sleep_custom"),
    ]
    keyboard.add(*buttons)
    return keyboard


def create_stats_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        types.InlineKeyboardButton("📅 За неделю", callback_data="stats_week"),
        types.InlineKeyboardButton("🗓 За месяц", callback_data="stats_month"),
        types.InlineKeyboardButton("🔍 Мои инсайты", callback_data="stats_insights"),
        types.InlineKeyboardButton("📈 График настроения", callback_data="graph_mood"),
        types.InlineKeyboardButton("📊 График продуктивности", callback_data="graph_productivity"),
        types.InlineKeyboardButton("💤 Сон vs Настроение", callback_data="graph_sleep"),
    ]
    keyboard.add(*buttons[:2])
    keyboard.add(*buttons[2:4])
    keyboard.add(*buttons[4:])
    return keyboard


def create_skip_comment_keyboard():
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(types.InlineKeyboardButton("⏭ Пропустить", callback_data="skip_comment"))
    return keyboard


def create_cancel_keyboard():
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(types.InlineKeyboardButton("❌ Отмена", callback_data="cancel"))
    return keyboard


def create_clear_confirm_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        types.InlineKeyboardButton("✅ Да, очистить", callback_data="clear_confirm_yes"),
        types.InlineKeyboardButton("❌ Нет, отмена", callback_data="clear_confirm_no")
    )
    return keyboard


def get_mood_emoji(mood_score: int) -> str:
    emojis = {
        1: "😞 Ужасно",
        2: "😐 Плохо",
        3: "🙂 Нормально",
        4: "😊 Хорошо",
        5: "🤩 Отлично"
    }
    return emojis.get(mood_score, str(mood_score))


def format_date_str(date_str_raw):
    if isinstance(date_str_raw, str):
        try:
            y, m, d = date_str_raw.split('-')
            return f"{d}.{m}.{y}"
        except Exception:
            return str(date_str_raw)
    else:
        try:
            return date_str_raw.strftime('%d.%m.%Y')
        except Exception:
            return str(date_str_raw)


@bot.message_handler(commands=['start'])
def send_welcome(message):
    user_id = message.from_user.id
    username = message.from_user.username
    first_name = message.from_user.first_name
    last_name = message.from_user.last_name
    
    db.add_user(user_id, username, first_name, last_name)
    
    welcome_text = f"""
👋 Привет, {first_name}!

Я - бот для отслеживания настроения и продуктивности 📊

 Что я умею:
• Ежедневно записывать твое настроение (1-5)
• Отслеживать часы работы/учебы
• Контролировать продолжительность сна
• Анализировать данные и находить закономерности
• Строить графики и показывать статистику

🎯 Начни с команды /add или нажми «➕ Записать день»

💡 Используй /help для подробной инструкции
    """
    
    bot.send_message(
        message.chat.id, 
        welcome_text, 
        reply_markup=create_main_keyboard()
    )


@bot.message_handler(commands=['help'])
def send_help(message):
    """Handle /help command"""
    help_text = """
📖 Инструкция по использованию бота:

📝 ОСНОВНЫЕ КОМАНДЫ:
/start - Запустить бота
/add - Записать данные за сегодня
/stats - Посмотреть статистику
/history - Просмотреть историю записей
/settings - Настроить напоминания
/clear - Очистить все данные
/help - Показать эту справку
/set_timezone <TZ> - Установить часовой пояс (напр. MSK)

➕ КАК ЗАПИСАТЬ ДАННЫЕ:
1. Нажми «➕ Записать день» или введи /add
2. Оцени настроение от 1 до 5
3. Укажи часы работы/учебы
4. Укажи часы сна
5. Добавь комментарий (опционально)

📊 СТАТИСТИКА:
• За неделю - данные за последние 7 дней
• За месяц - данные за текущий месяц
• Инсайты - персональные выводы
• Графики - визуализация данных

⚙️ НАСТРОЙКИ:
• Изменение времени напоминаний (/remind HH:MM)
• Настройка часового пояса (/set_timezone MSK)

💡 СОВЕТЫ:
• Заполняй данные каждый день для точной аналитики
• Честно оценивай свое состояние
• Используй комментарии для заметок
    """
    bot.send_message(message.chat.id, help_text)


@bot.message_handler(commands=['add'])
def start_add_entry(message):
    user_id = message.from_user.id
    
    existing_entry = db.get_entry(user_id, date.today())
    
    if existing_entry:
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("✏️ Обновить", callback_data="update_today"))
        markup.add(types.InlineKeyboardButton("❌ Отмена", callback_data="cancel"))
        bot.send_message(
            message.chat.id,
            "📝 Данные за сегодня уже записаны. Хотите обновить?",
            reply_markup=markup
        )
        return
    
    db.save_user_state(user_id, STATE_WAITING_MOOD, {}) 
    
    bot.send_message(
        message.chat.id,
        "😊 Оцени свое настроение сегодня от 1 до 5,\nгде 1 — ужасно, 5 — отлично:",
        reply_markup=create_mood_inline_keyboard()
    )


@bot.message_handler(commands=['stats'])
def show_stats_menu(message):
    user_id = message.from_user.id
    
    entries = db.get_all_user_entries(user_id)
    if not entries:
        bot.send_message(
            message.chat.id,
            "📊 У вас пока нет данных для анализа.\nНачните заполнять дневник командой /add",
            reply_markup=create_main_keyboard()
        )
        return
    
    bot.send_message(
        message.chat.id,
        "📊 Что хочешь узнать?",
        reply_markup=create_stats_keyboard()
    )


@bot.message_handler(commands=['history'])
def show_history(message):
    user_id = message.from_user.id
    entries = db.get_entries_by_period(user_id, 14)
    
    if not entries:
        bot.send_message(
            message.chat.id,
            "📜 История пуста. Начните заполнять дневник!",
            reply_markup=create_main_keyboard()
        )
        return
    
    history_text = "📜 История за последние 14 дней:\n\n"
    
    for entry in entries[:10]:
        date_str = format_date_str(entry['entry_date'])
        mood = get_mood_emoji(entry['mood_score'])
        work = entry['work_hours']
        sleep = entry['sleep_hours']
        comment = f"\n💬 {entry['comment']}" if entry['comment'] else ""
        
        history_text += f"📅 {date_str}\n"
        history_text += f"{mood}\n"
        history_text += f"💼 Работа: {work} ч | 😴 Сон: {sleep} ч{comment}\n\n"
    
    if len(entries) > 10:
        history_text += f"... и еще {len(entries) - 10} записей"
    
    bot.send_message(message.chat.id, history_text, reply_markup=create_main_keyboard())


@bot.message_handler(commands=['settings'])
def show_settings(message):
    user_id = message.from_user.id
    user = db.get_user(user_id)
    
    if not user:
        bot.send_message(message.chat.id, "❌ Пользователь не найден")
        return
    
    reminder_time_str = user.get('reminder_time', '20:00:00')
    timezone = user.get('timezone', 'UTC')
    
    if isinstance(reminder_time_str, str):
        display_time = reminder_time_str[:5] 
    else:
        display_time = str(reminder_time_str)

    settings_text = f"""
⚙️ Настройки:

⏰ Время напоминания: {display_time}
🌍 Часовой пояс: {timezone}

Чтобы изменить время напоминания, введите команду:
/remind HH:MM (например, /remind 21:00)

Чтобы изменить часовой пояс:
/set_timezone MSK
    """
    
    bot.send_message(message.chat.id, settings_text, reply_markup=create_main_keyboard())


@bot.message_handler(commands=['remind'])
def set_reminder(message):
    user_id = message.from_user.id
    
    try:
        time_str = message.text.split()[1]
        hours, minutes = map(int, time_str.split(':'))
        
        reminder_time_obj = time(hours, minutes)
        
        if db.update_reminder_time(user_id, reminder_time_obj):
            bot.send_message(
                message.chat.id,
                f"✅ Время напоминания установлено на {reminder_time_obj.strftime('%H:%M')}",
                reply_markup=create_main_keyboard()
            )
        else:
            bot.send_message(message.chat.id, "❌ Ошибка при сохранении")
    except (IndexError, ValueError):
        bot.send_message(
            message.chat.id,
            "❌ Неверный формат. Используйте: /remind HH:MM\nНапример: /remind 20:00"
        )

@bot.message_handler(commands=['set_timezone'])
def set_timezone(message):
    user_id = message.from_user.id
    
    try:
        parts = message.text.split(maxsplit=1)
        if len(parts) < 2:
            bot.send_message(
                message.chat.id,
                "❌ Использование: /set_timezone <часовой_пояс>\nПримеры:\n/set_timezone MSK\n/set_timezone Europe/Moscow\n/set_timezone UTC+3"
            )
            return
        
        timezone_str = parts[1].strip()
        
        if not timezone_str:
            raise ValueError("Пустой часовой пояс")
        
        query = "UPDATE users SET timezone = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?"
        db.execute_query(query, (timezone_str, user_id))
        
        bot.send_message(
            message.chat.id,
            f"✅ Часовой пояс установлен на: {timezone_str}",
            reply_markup=create_main_keyboard()
        )
        
    except Exception as e:
        bot.send_message(
            message.chat.id,
            f"❌ Ошибка: {str(e)}\nИспользуйте формат: /set_timezone MSK"
        )


@bot.message_handler(commands=['clear'])
def confirm_clear(message):
    user_id = message.from_user.id
    
    db.save_user_state(user_id, STATE_CONFIRM_CLEAR, {})
    
    bot.send_message(
        message.chat.id,
        "⚠️ Вы уверены, что хотите удалить ВСЕ данные?\nЭто действие нельзя отменить!",
        reply_markup=create_clear_confirm_keyboard()
    )


@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    """Handle all callback queries"""
    user_id = call.from_user.id
    data = call.data
    
    if data == "cancel":
        db.clear_user_state(user_id)
        bot.answer_callback_query(call.id, "Отменено")
        bot.send_message(
            call.message.chat.id,
            "❌ Отменено",
            reply_markup=create_main_keyboard()
        )
        return
    
    user_state = db.get_user_state(user_id)
    
    if user_state and user_state.get('temp_data'):
        temp_data = user_state['temp_data']
    else:
        temp_data = {}
        
    current_state = user_state['current_state'] if user_state else None
    
    if data.startswith("mood_"):
        mood_score = int(data.split("_")[1])
        temp_data['mood'] = mood_score
        
        db.save_user_state(user_id, STATE_WAITING_WORK_HOURS, temp_data)
        
        bot.answer_callback_query(call.id)
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=f"✅ Настроение: {get_mood_emoji(mood_score)}\n\n💼 Сколько часов ты потратил на полезную работу/учебу?"
        )
        bot.send_message(
            call.message.chat.id,
            "Выберите или введите число:",
            reply_markup=create_work_hours_keyboard()
        )
    
    elif data.startswith("work_"):
        if data == "work_custom":
            db.save_user_state(user_id, STATE_WAITING_CUSTOM_WORK, temp_data)
            bot.answer_callback_query(call.id, "Введите количество часов (например: 3.5)")
            bot.send_message(call.message.chat.id, "✍️ Введите количество часов:")
            return
        
        work_hours = float(data.split("_")[1])
        temp_data['work_hours'] = work_hours
        
        db.save_user_state(user_id, STATE_WAITING_SLEEP_HOURS, temp_data)
        
        bot.answer_callback_query(call.id)
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=f"✅ Работа/учеба: {work_hours} ч\n\n😴 Сколько часов ты спал?"
        )
        bot.send_message(
            call.message.chat.id,
            "Выберите или введите число:",
            reply_markup=create_sleep_hours_keyboard()
        )
    
    elif data.startswith("sleep_"):
        if data == "sleep_custom":
            db.save_user_state(user_id, STATE_WAITING_CUSTOM_SLEEP, temp_data)
            bot.answer_callback_query(call.id, "Введите количество часов (например: 7.5)")
            bot.send_message(call.message.chat.id, "✍️ Введите количество часов сна:")
            return
        
        sleep_hours = float(data.split("_")[1])
        temp_data['sleep_hours'] = sleep_hours
        
        db.save_user_state(user_id, STATE_WAITING_COMMENT, temp_data)
        
        bot.answer_callback_query(call.id)
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=f"✅ Сон: {sleep_hours} ч\n\n💬 Хочешь добавить комментарий?"
        )
        bot.send_message(
            call.message.chat.id,
            "Напишите текст или нажмите «Пропустить»:",
            reply_markup=create_skip_comment_keyboard()
        )
    
    elif data == "skip_comment":
        save_entry(user_id, temp_data, None)
        db.clear_user_state(user_id)
        bot.answer_callback_query(call.id, "Записано!")
    
    elif data == "stats_week":
        show_weekly_stats(call.message.chat.id, user_id)
        bot.answer_callback_query(call.id)
    
    elif data == "stats_month":
        show_monthly_stats(call.message.chat.id, user_id)
        bot.answer_callback_query(call.id)
    
    elif data == "stats_insights":
        show_insights(call.message.chat.id, user_id)
        bot.answer_callback_query(call.id)
    
    elif data == "graph_mood":
        send_mood_graph(call.message.chat.id, user_id, 7)
        bot.answer_callback_query(call.id)
    
    elif data == "graph_productivity":
        send_productivity_graph(call.message.chat.id, user_id, 7)
        bot.answer_callback_query(call.id)
    
    elif data == "graph_sleep":
        send_sleep_correlation_graph(call.message.chat.id, user_id)
        bot.answer_callback_query(call.id)
    
    elif data == "clear_confirm_yes":
        if db.delete_user_entries(user_id):
            bot.answer_callback_query(call.id, "Данные удалены")
            bot.send_message(
                call.message.chat.id,
                "✅ Все данные успешно удалены",
                reply_markup=create_main_keyboard()
            )
        else:
            bot.answer_callback_query(call.id, "Ошибка")
        db.clear_user_state(user_id)
    
    elif data == "clear_confirm_no":
        bot.answer_callback_query(call.id, "Отменено")
        bot.send_message(
            call.message.chat.id,
            "❌ Очистка отменена",
            reply_markup=create_main_keyboard()
        )
        db.clear_user_state(user_id)
    
    elif data == "update_today":
        # Start fresh for update
        db.save_user_state(user_id, STATE_WAITING_MOOD, {}) 
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            "😊 Оцени свое настроение сегодня:",
            reply_markup=create_mood_inline_keyboard()
        )


def save_entry(user_id: int, temp_data: dict, comment: str):
    mood = temp_data.get('mood')
    work_hours = temp_data.get('work_hours')
    sleep_hours = temp_data.get('sleep_hours')
    
    if all([mood, work_hours is not None, sleep_hours is not None]):
        today = date.today()
        if db.add_daily_entry(user_id, today, mood, work_hours, sleep_hours, comment):
            summary = f"""
✅ Данные записаны!

📅 Дата: {today.strftime('%d.%m.%Y')}
😊 Настроение: {get_mood_emoji(mood)}
💼 Работа/учеба: {work_hours} ч
😴 Сон: {sleep_hours} ч
            """
            if comment:
                summary += f"💬 Комментарий: {comment}"
            
            bot.send_message(
                user_id,
                summary,
                reply_markup=create_main_keyboard()
            )
        else:
            bot.send_message(user_id, "❌ Ошибка при сохранении данных")
    else:
        bot.send_message(user_id, "❌ Ошибка: неполные данные")


@bot.message_handler(content_types=['text'])
def handle_text(message):
    user_id = message.from_user.id
    text = message.text.strip()
    
    user_state = db.get_user_state(user_id)
    current_state = user_state['current_state'] if user_state else None
    
    if current_state == STATE_WAITING_CUSTOM_WORK:
        try:
            work_hours = float(text.replace(',', '.'))
            if work_hours < 0:
                raise ValueError("Negative value")
            
            temp_data = user_state.get('temp_data', {}) or {}
            temp_data['work_hours'] = work_hours
            
            db.save_user_state(user_id, STATE_WAITING_SLEEP_HOURS, temp_data)
            
            bot.send_message(
                message.chat.id,
                f"✅ Работа/учеба: {work_hours} ч\n\n😴 Сколько часов ты спал?",
                reply_markup=create_sleep_hours_keyboard()
            )
        except ValueError:
            bot.send_message(
                message.chat.id,
                "❌ Неверный формат. Введите число (например: 3.5 или 4)",
                reply_markup=create_cancel_keyboard()
            )
        return
    
    if current_state == STATE_WAITING_CUSTOM_SLEEP:
        try:
            sleep_hours = float(text.replace(',', '.'))
            if sleep_hours < 0 or sleep_hours > 24:
                raise ValueError("Invalid value")
            
            temp_data = user_state.get('temp_data', {}) or {}
            temp_data['sleep_hours'] = sleep_hours
            
            db.save_user_state(user_id, STATE_WAITING_COMMENT, temp_data)
            
            bot.send_message(
                message.chat.id,
                f"✅ Сон: {sleep_hours} ч\n\n💬 Хочешь добавить комментарий?",
                reply_markup=create_skip_comment_keyboard()
            )
        except ValueError:
            bot.send_message(
                message.chat.id,
                "❌ Неверный формат. Введите число от 0 до 24",
                reply_markup=create_cancel_keyboard()
            )
        return
    
    if current_state == STATE_WAITING_COMMENT:
        temp_data = user_state.get('temp_data', {}) or {}
        save_entry(user_id, temp_data, text)
        db.clear_user_state(user_id)
        return
    
    if text == "➕ Записать день":
        start_add_entry(message)
    elif text == "📊 Статистика":
        show_stats_menu(message)
    elif text == "📜 История":
        show_history(message)
    elif text == "⚙️ Настройки":
        show_settings(message)
    else:
        bot.send_message(
            message.chat.id,
            "❓ Неизвестная команда. Используйте /help для справки",
            reply_markup=create_main_keyboard()
        )


def show_weekly_stats(chat_id: int, user_id: int):
    summary = analyzer.get_weekly_summary(user_id)
    
    if "error" in summary:
        bot.send_message(chat_id, summary["error"])
        return
    
    best_date = format_date_str(summary['best_day']['entry_date'])
    worst_date = format_date_str(summary['worst_day']['entry_date'])
    
    stats_text = f"""
📊 Статистика за {summary['period']}:

📅 Дней записано: {summary['total_days']}

😊 Среднее настроение: {summary['avg_mood']}/5
😴 Средний сон: {summary['avg_sleep']} ч
💼 Средняя работа: {summary['avg_work']} ч

🏆 Лучший день: {best_date} ({get_mood_emoji(summary['best_day']['mood_score'])})
📉 Худший день: {worst_date} ({get_mood_emoji(summary['worst_day']['mood_score'])})
    """
    
    bot.send_message(chat_id, stats_text, reply_markup=create_main_keyboard())


def show_monthly_stats(chat_id: int, user_id: int):
    summary = analyzer.get_monthly_summary(user_id)
    
    if "error" in summary:
        bot.send_message(chat_id, summary["error"])
        return
    
    best_date = format_date_str(summary['best_day']['entry_date'])
    worst_date = format_date_str(summary['worst_day']['entry_date'])
    
    stats_text = f"""
📊 Статистика за {summary['period']}:

📅 Дней записано: {summary['total_days']}

😊 Среднее настроение: {summary['avg_mood']}/5
😴 Средний сон: {summary['avg_sleep']} ч
💼 Средняя работа: {summary['avg_work']} ч

🏆 Лучший день: {best_date} ({get_mood_emoji(summary['best_day']['mood_score'])})
📉 Худший день: {worst_date} ({get_mood_emoji(summary['worst_day']['mood_score'])})
    """
    
    bot.send_message(chat_id, stats_text, reply_markup=create_main_keyboard())


def show_insights(chat_id: int, user_id: int):
    insights = analyzer.generate_insights(user_id)
    bot.send_message(chat_id, f"🔍 Ваши инсайты:\n\n{insights}", reply_markup=create_main_keyboard())


def send_mood_graph(chat_id: int, user_id: int, days: int = 7):
    graph_buf = analyzer.create_mood_graph(user_id, days)
    
    if graph_buf:
        bot.send_photo(
            chat_id,
            graph_buf,
            caption=f"📈 График настроения за последние {days} дней",
            reply_markup=create_main_keyboard()
        )
    else:
        bot.send_message(chat_id, "❌ Недостаточно данных для построения графика")


def send_productivity_graph(chat_id: int, user_id: int, days: int = 7):
    graph_buf = analyzer.create_productivity_graph(user_id, days)
    
    if graph_buf:
        bot.send_photo(
            chat_id,
            graph_buf,
            caption=f"📊 График продуктивности за последние {days} дней",
            reply_markup=create_main_keyboard()
        )
    else:
        bot.send_message(chat_id, "❌ Недостаточно данных для построения графика")


def send_sleep_correlation_graph(chat_id: int, user_id: int):
    graph_buf = analyzer.create_correlation_graph(user_id)
    
    if graph_buf:
        bot.send_photo(
            chat_id,
            graph_buf,
            caption="💤 Влияние сна на настроение (корреляция)",
            reply_markup=create_main_keyboard()
        )
    else:
        bot.send_message(chat_id, "❌ Недостаточно данных для построения графика")


def reminder_scheduler():
    print("⏰ Reminder scheduler started...")
    last_sent_minutes = {} 

    while True:
        try:
            now = datetime.now()
            current_time_str = now.strftime("%H:%M") 
            
            users = db.get_all_users()
            
            for user in users:
                user_id = user['id']
                reminder_time_str = user.get('reminder_time')
                
                if reminder_time_str:
                    db_hh_mm = reminder_time_str[:5]
                    
                    if db_hh_mm == current_time_str:
                        if last_sent_minutes.get(user_id) != current_time_str:
                            
                            bot.send_message(
                                user_id,
                                f"🔔 Напоминание! Пора записать данные за сегодня ({now.strftime('%d.%m')}).\n\nКак прошло твое настроение?",
                                reply_markup=create_main_keyboard()
                            )
                            
                            last_sent_minutes[user_id] = current_time_str
                            print(f"✅ Reminder sent to user {user_id} at {current_time_str}")
            
            time_module.sleep(30) 
            
        except Exception as e:
            print(f"❌ Error in reminder scheduler: {e}")
            time_module.sleep(60)


def main():
    print("Bot is starting...")
    
    scheduler_thread = threading.Thread(target=reminder_scheduler, daemon=True)
    scheduler_thread.start()
    
    try:
        bot.infinity_polling()
    except Exception as e:
        print(f"Error: {e}")
    finally:
        db.close()


if __name__ == '__main__':
    main()