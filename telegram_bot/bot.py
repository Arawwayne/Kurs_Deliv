import telebot
import sys
import os
import time
import threading
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_config import Database
from telegram_bot.conf import BOT_TOKEN

# Токен бота (замените на свой)
token = BOT_TOKEN
BOT_TOKEN = token

bot = telebot.TeleBot(BOT_TOKEN)
bot_running = False

# Используем словарь для хранения chat_id вместо БД
courier_chats = {}

@bot.message_handler(commands=['start'])
def send_welcome(message):
    """Обработка команды /start"""
    chat_id = message.chat.id
    username = message.from_user.username
    first_name = message.from_user.first_name
    
    print(f"\n🔔 Новый пользователь бота:")
    print(f"   Chat ID: {chat_id}")
    print(f"   Username: @{username}")
    print(f"   Имя: {first_name}")
    
    if not username:
        bot.reply_to(message, "❌ У вас нет username в Telegram. Пожалуйста, установите его в настройках.")
        return
    
    # Сохраняем chat_id в словарь (не в БД)
    courier_chats[username] = chat_id
    print(f"✅ Сохранен chat_id {chat_id} для @{username} в кэше")
    
    # Проверяем в БД, есть ли такой курьер
    db = Database()
    if db.connect():
        try:
            # Проверяем, есть ли курьер с таким username
            check = db.execute_query(
                "SELECT id_cour FROM Couriers WHERE tg_login = %s",
                (f"@{username}",)
            )
            
            if check and len(check) > 0:
                response = (f"👋 Привет, {first_name}!\n\n"
                           f"✅ Вы успешно авторизованы как курьер!\n"
                           f"🆔 Ваш Chat ID: {chat_id}\n\n"
                           f"Теперь вы будете получать уведомления о новых заказах.\n\n"
                           f"Команды:\n"
                           f"/status - проверить статус\n"
                           f"/my_orders - мои заказы\n"
                           f"/get_chat_id - показать Chat ID")
            else:
                response = (f"👋 Привет, {first_name}!\n\n"
                           f"❌ Вы не зарегистрированы в системе как курьер.\n"
                           f"Обратитесь к администратору для регистрации.\n\n"
                           f"🆔 Ваш Chat ID: {chat_id}")
            
            bot.reply_to(message, response)
            
        except Exception as e:
            bot.reply_to(message, f"❌ Ошибка: {e}")
            print(f"Ошибка в /start: {e}")
        finally:
            db.disconnect()
    else:
        bot.reply_to(message, "❌ Ошибка подключения к базе данных")

@bot.message_handler(commands=['get_chat_id'])
def get_chat_id(message):
    """Отправляет chat_id пользователю"""
    chat_id = message.chat.id
    username = message.from_user.username
    
    response = (f"📱 Информация о чате:\n"
                f"🆔 Chat ID: {chat_id}\n"
                f"👤 Username: @{username}\n"
                f"📝 Имя: {message.from_user.first_name}")
    
    bot.reply_to(message, response)

@bot.message_handler(commands=['status'])
def check_status(message):
    """Проверка статуса курьера"""
    username = message.from_user.username
    
    if not username:
        bot.reply_to(message, "❌ У вас нет username в Telegram.")
        return
    
    db = Database()
    if not db.connect():
        bot.reply_to(message, "❌ Ошибка подключения к базе данных")
        return
    
    try:
        # Получаем данные курьера
        query = """
            SELECT c.*, 
                   (SELECT COUNT(*) FROM RespCouriers rc 
                    JOIN Orders o ON rc.id_ord = o.id_ord 
                    WHERE rc.id_cour = c.id_cour AND o.status = 'в работе') as active_orders
            FROM Couriers c
            WHERE c.tg_login = %s
        """
        
        courier = db.execute_query(query, (f"@{username}",))
        
        if courier and len(courier) > 0:
            courier = courier[0]
            # Получаем chat_id из словаря
            saved_chat_id = courier_chats.get(username, "не сохранен")
            
            status_text = f"✅ Вы зарегистрированы как курьер!\n\n"
            status_text += f"👤 {courier['lastname']} {courier['firstname']}\n"
            status_text += f"📞 {courier['phone']}\n"
            status_text += f"🚗 Транспорт: {courier['deliv_var']}\n"
            status_text += f"📊 Статус: {courier['work_status']}\n"
            status_text += f"📦 Активных заказов: {courier['active_orders']}\n"
            status_text += f"🆔 Chat ID: {saved_chat_id}"
            bot.reply_to(message, status_text)
        else:
            bot.reply_to(message, "❌ Вы не зарегистрированы в системе как курьер.")
            
    except Exception as e:
        bot.reply_to(message, f"❌ Ошибка: {e}")
    finally:
        db.disconnect()

# Функция для отправки уведомлений (использует словарь вместо БД)
def send_order_notification(order_id, order_data):
    """Отправка уведомления о новом заказе всем курьерам"""
    if not courier_chats:
        print("Нет сохраненных chat_id курьеров")
        return []
    
    message = f"🔔 НОВЫЙ ЗАКАЗ #{order_id}\n\n"
    message += f"📦 Откуда: {order_data['adress_from']}\n"
    message += f"📍 Куда: {order_data['address_to']}\n"
    message += f"📞 Клиент: {order_data['phone']}\n\n"
    message += f"💰 Сумма: {order_data['price']:.2f} ₽\n\n"
    message += f"Для принятия заказа нажмите /accept_{order_id}"
    
    results = []
    for username, chat_id in courier_chats.items():
        try:
            bot.send_message(chat_id, message)
            results.append((username, chat_id, True, "OK"))
            print(f"✅ Отправлено @{username} (chat_id: {chat_id})")
        except Exception as e:
            results.append((username, chat_id, False, str(e)))
            print(f"❌ Ошибка отправки @{username}: {e}")
    
    return results

# Остальные хендлеры без изменений...
@bot.message_handler(commands=['my_orders'])
def my_orders(message):
    """Просмотр заказов курьера"""
    username = message.from_user.username
    
    if not username:
        bot.reply_to(message, "❌ У вас нет username в Telegram.")
        return
    
    db = Database()
    if not db.connect():
        bot.reply_to(message, "❌ Ошибка подключения к базе данных")
        return
    
    try:
        # Получаем курьера
        query = "SELECT id_cour FROM Couriers WHERE tg_login = %s"
        courier = db.execute_query(query, (f"@{username}",))
        
        if not courier or len(courier) == 0:
            bot.reply_to(message, "❌ Вы не зарегистрированы как курьер")
            return
        
        courier_id = courier[0]['id_cour']
        
        # Получаем заказы курьера
        query = """
            SELECT o.*, rc.id_cour
            FROM Orders o
            JOIN RespCouriers rc ON o.id_ord = rc.id_ord
            WHERE rc.id_cour = %s AND o.status IN ('в работе', 'выполнен')
            ORDER BY o.creation_date DESC
        """
        
        orders = db.execute_query(query, (courier_id,))
        
        if not orders or len(orders) == 0:
            bot.reply_to(message, "📭 У вас нет активных заказов")
            return
        
        response = "📦 Ваши заказы:\n\n"
        for order in orders:
            response += f"🔹 Заказ #{order['id_ord']}\n"
            response += f"   📍 {order['adress_from']} → {order['address_to']}\n"
            response += f"   📞 {order['phone']}\n"
            response += f"   💰 {order['price']:.2f} ₽\n"
            response += f"   📊 Статус: {order['status']}\n\n"
        
        bot.reply_to(message, response)
        
    except Exception as e:
        bot.reply_to(message, f"❌ Ошибка: {e}")
    finally:
        db.disconnect()

@bot.message_handler(func=lambda message: message.text and message.text.startswith('/accept_'))
def accept_order(message):
    """Принятие заказа курьером"""
    try:
        order_id = int(message.text.replace('/accept_', ''))
    except:
        bot.reply_to(message, "❌ Неверный формат команды. Используйте /accept_123")
        return
    
    username = message.from_user.username
    if not username:
        bot.reply_to(message, "❌ У вас нет username в Telegram.")
        return
    
    db = Database()
    if not db.connect():
        bot.reply_to(message, "❌ Ошибка подключения к базе данных")
        return
    
    try:
        # Получаем курьера
        query = "SELECT id_cour, work_status FROM Couriers WHERE tg_login = %s"
        courier = db.execute_query(query, (f"@{username}",))
        
        if not courier or len(courier) == 0:
            bot.reply_to(message, "❌ Вы не зарегистрированы как курьер")
            return
        
        courier_id = courier[0]['id_cour']
        courier_status = courier[0]['work_status']
        
        # Проверяем статус курьера
        if courier_status == 'занят':
            bot.reply_to(message, "❌ Вы уже заняты другим заказом. Сначала завершите текущий.")
            return
        
        # Проверяем существование заказа
        query = "SELECT * FROM Orders WHERE id_ord = %s AND status = 'создан'"
        order = db.execute_query(query, (order_id,))
        
        if not order or len(order) == 0:
            bot.reply_to(message, f"❌ Заказ #{order_id} не найден или уже принят другим курьером")
            return
        
        # Отключаем авто-коммит и начинаем транзакцию вручную
        db.connection.autocommit = False
        
        try:
            # Добавляем запись в RespCouriers
            query = "INSERT INTO RespCouriers (id_cour, id_ord) VALUES (%s, %s)"
            db.execute_insert(query, (courier_id, order_id))
            
            # Обновляем статус заказа
            query = "UPDATE Orders SET status = 'в работе' WHERE id_ord = %s"
            db.execute_update(query, (order_id,))
            
            # Обновляем статус курьера
            query = "UPDATE Couriers SET work_status = 'занят' WHERE id_cour = %s"
            db.execute_update(query, (courier_id,))
            
            # Подтверждаем транзакцию
            db.connection.commit()
            
            order_data = order[0]
            response = f"✅ Вы приняли заказ #{order_id}!\n\n"
            response += f"📦 {order_data['adress_from']} → {order_data['address_to']}\n"
            response += f"📞 Клиент: {order_data['phone']}\n"
            response += f"💰 Сумма: {order_data['price']:.2f} ₽\n\n"
            response += "Для завершения заказа используйте:\n"
            response += f"/complete_{order_id}"
            
            bot.reply_to(message, response)
            
        except Exception as e:
            # Откатываем транзакцию в случае ошибки
            db.connection.rollback()
            raise e
        finally:
            # Включаем авто-коммит обратно
            db.connection.autocommit = True
        
    except Exception as e:
        bot.reply_to(message, f"❌ Ошибка при принятии заказа: {e}")
        print(f"Ошибка в accept_order: {e}")
    finally:
        db.disconnect()


@bot.message_handler(func=lambda message: message.text and message.text.startswith('/complete_'))
def complete_order(message):
    """Завершение заказа"""
    try:
        order_id = int(message.text.replace('/complete_', ''))
    except:
        bot.reply_to(message, "❌ Неверный формат команды. Используйте /complete_123")
        return
    
    username = message.from_user.username
    if not username:
        bot.reply_to(message, "❌ У вас нет username в Telegram.")
        return
    
    db = Database()
    if not db.connect():
        bot.reply_to(message, "❌ Ошибка подключения к базе данных")
        return
    
    try:
        # Получаем курьера
        query = "SELECT id_cour FROM Couriers WHERE tg_login = %s"
        courier = db.execute_query(query, (f"@{username}",))
        
        if not courier or len(courier) == 0:
            bot.reply_to(message, "❌ Вы не зарегистрированы как курьер")
            return
        
        courier_id = courier[0]['id_cour']
        
        # Проверяем, что курьер назначен на этот заказ
        query = "SELECT * FROM RespCouriers WHERE id_cour = %s AND id_ord = %s"
        assignment = db.execute_query(query, (courier_id, order_id))
        
        if not assignment or len(assignment) == 0:
            bot.reply_to(message, f"❌ Вы не назначены на заказ #{order_id}")
            return
        
        # Отключаем авто-коммит
        db.connection.autocommit = False
        
        try:
            # Обновляем статус заказа
            query = "UPDATE Orders SET status = 'выполнен' WHERE id_ord = %s"
            db.execute_update(query, (order_id,))
            
            # Освобождаем курьера
            query = "UPDATE Couriers SET work_status = 'свободен' WHERE id_cour = %s"
            db.execute_update(query, (courier_id,))
            
            # Подтверждаем транзакцию
            db.connection.commit()
            
            bot.reply_to(message, f"✅ Заказ #{order_id} успешно завершен! Спасибо за работу!")
            
        except Exception as e:
            db.connection.rollback()
            raise e
        finally:
            db.connection.autocommit = True
        
    except Exception as e:
        bot.reply_to(message, f"❌ Ошибка при завершении заказа: {e}")
        print(f"Ошибка в complete_order: {e}")
    finally:
        db.disconnect()


@bot.message_handler(func=lambda message: True)
def echo_all(message):
    """Обработка всех остальных сообщений"""
    bot.reply_to(message, "❓ Неизвестная команда. Напишите /help для списка команд.")

def start_bot():
    """Запуск бота"""
    global bot_running
    bot_running = True
    
    print("\n" + "=" * 50)
    print("🤖 TELEGRAM БОТ ЗАПУЩЕН")
    print("=" * 50)
    print(f"Токен: {BOT_TOKEN[:10]}...{BOT_TOKEN[-5:]}")
    print("Ожидание сообщений...")
    print("=" * 50 + "\n")
    
    try:
        # Удаляем вебхук (на всякий случай)
        bot.remove_webhook()
        
        # Запускаем бота
        bot.infinity_polling(timeout=60, long_polling_timeout=60)
    except Exception as e:
        print(f"❌ Ошибка при запуске бота: {e}")
        bot_running = False
        raise e

def stop_bot():
    """Остановка бота"""
    global bot_running
    bot_running = False
    try:
        bot.stop_polling()
        print("🛑 Telegram бот остановлен")
    except:
        pass

# Для тестирования бота отдельно
if __name__ == "__main__":
    start_bot()