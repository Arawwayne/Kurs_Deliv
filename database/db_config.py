import mysql.connector
from mysql.connector import Error

class Database:
    def __init__(self):
        self.connection = None
        self.cursor = None

    def init_database(self):
        """Создание базы данных и таблиц при первом запуске"""
        try:
            # Подключаемся без указания БД
            connection = mysql.connector.connect(
                host='localhost',
                user='root',
                password=''
            )
            cursor = connection.cursor()
            
            # Проверяем, существует ли БД
            cursor.execute("SHOW DATABASES LIKE 'delivery_service'")
            result = cursor.fetchone()
            
            if not result:
                print("База данных не найдена. Создаем...")
                
                # Читаем SQL файл
                import os
                sql_path = os.path.join(os.path.dirname(__file__), 'create_db.sql')
                
                with open(sql_path, 'r', encoding='utf-8') as file:
                    sql_script = file.read()
                
                # Выполняем скрипт
                commands = sql_script.split(';')
                for command in commands:
                    if command.strip():
                        cursor.execute(command)
                
                connection.commit()
                print("База данных успешно создана!")
            
            cursor.close()
            connection.close()
            return True
            
        except Error as e:
            print(f"Ошибка инициализации БД: {e}")
            return False
    
    def connect(self):
        """Подключение к базе данных"""
        try:
            self.connection = mysql.connector.connect(
                host='localhost',
                database='delivery_service',
                user='root',
                password=''
            )
            self.cursor = self.connection.cursor(dictionary=True)
            return True
        except Error as e:
            print(f"Ошибка подключения к БД: {e}")
            return False
    
    def disconnect(self):
        """Отключение от базы данных"""
        if self.connection and self.connection.is_connected():
            self.cursor.close()
            self.connection.close()
    
    def execute_query(self, query, params=None):
        """Выполнение запроса с возвратом результатов"""
        try:
            self.cursor.execute(query, params or ())
            result = self.cursor.fetchall()
            return result
        except Error as e:
            print(f"Ошибка выполнения запроса: {e}")
            return None
    
    def execute_insert(self, query, params=None):
        """Выполнение вставки с возвратом ID"""
        try:
            self.cursor.execute(query, params or ())
            self.connection.commit()
            return self.cursor.lastrowid
        except Error as e:
            print(f"Ошибка вставки: {e}")
            self.connection.rollback()
            return None
    
    def execute_update(self, query, params=None):
        """Выполнение обновления"""
        try:
            self.cursor.execute(query, params or ())
            self.connection.commit()
            return True
        except Error as e:
            print(f"Ошибка обновления: {e}")
            self.connection.rollback()
            return None
    
    def execute_delete(self, query, params=None):
        """Выполнение удаления"""
        try:
            self.cursor.execute(query, params or ())
            self.connection.commit()
            return True
        except Error as e:
            print(f"Ошибка удаления: {e}")
            self.connection.rollback()
            return None