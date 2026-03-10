import sys
import os
import threading
import time
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer
from desktop_app.auth_window import AuthWindow

# Импортируем бота
from telegram_bot.bot import bot, start_bot

class BotThread(threading.Thread):
    """Поток для запуска Telegram бота"""
    def __init__(self):
        super().__init__()
        self.daemon = True  # Поток завершится при закрытии главного приложения
        self.running = True
        
    def run(self):
        """Запуск бота в потоке"""
        try:
            print("🚀 Запуск Telegram бота в отдельном потоке...")
            start_bot()  # Запускаем бота (infinity_polling)
        except Exception as e:
            print(f"❌ Ошибка в потоке бота: {e}")
    
    def stop(self):
        """Остановка потока"""
        self.running = False
        try:
            bot.stop_polling()
        except:
            pass

def main():
    """Главная функция"""
    print("=" * 50)
    print("🚀 ЗАПУСК СЛУЖБЫ ДОСТАВКИ")
    print("=" * 50)
    
    # Создаем и запускаем поток для Telegram бота
    bot_thread = BotThread()
    bot_thread.start()
    
    # Запускаем PyQt приложение
    app = QApplication(sys.argv)
    
    # Создаем и показываем окно авторизации
    window = AuthWindow()
    window.show()
    
    # Таймер для проверки состояния потока бота (опционально)
    def check_bot_thread():
        if not bot_thread.is_alive():
            print("⚠️ Поток бота неактивен, перезапускаем...")
            new_thread = BotThread()
            new_thread.start()
            # Обновляем ссылку (но это уже новый поток)
            # В реальном проекте нужно лучше управлять потоками
    
    # Проверяем состояние потока каждые 5 секунд
    timer = QTimer()
    timer.timeout.connect(check_bot_thread)
    timer.start(5000)  # 5000 мс = 5 секунд
    
    # Запускаем главный цикл приложения
    exit_code = app.exec()
    
    # При выходе останавливаем бота
    print("🛑 Завершение работы...")
    try:
        bot_thread.stop()
    except:
        pass
    
    sys.exit(exit_code)

if __name__ == "__main__":
    main()