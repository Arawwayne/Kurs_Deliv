import mysql.connector
from mysql.connector import Error

def create_database():
    try:
        # Подключаемся к MySQL без указания базы данных
        connection = mysql.connector.connect(
            host='localhost',
            user='root',
            password='' 
        )
        
        cursor = connection.cursor()
        
        # Читаем SQL файл
        with open('database/create_db.sql', 'r', encoding='utf-8') as file:
            sql_script = file.read()
        
        # Разделяем скрипт на отдельные команды
        commands = sql_script.split(';')
        
        # Выполняем каждую команду
        for command in commands:
            if command.strip():
                cursor.execute(command)
                print(f"Выполнено: {command[:50]}...")
        
        connection.commit()
        print("База данных успешно создана!")
        
    except Error as e:
        print(f"Ошибка: {e}")
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()

if __name__ == "__main__":
    create_database()