from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, 
                             QLabel, QLineEdit, QPushButton, QMessageBox)
from PyQt6.QtCore import Qt
from database.db_config import Database

class AuthWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle("Вход в систему - Служба доставки")
        self.setMinimumSize(400, 300)
        
        # Главный контейнер
        main_layout = QVBoxLayout()
        main_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # Заголовок
        title = QLabel("Служба доставки")
        title.setStyleSheet("font-size: 24px; font-weight: bold; margin-bottom: 20px;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(title)
        
        # Форма входа
        form_layout = QVBoxLayout()
        form_layout.setSpacing(10)
        
        # Поле логина
        login_label = QLabel("Логин:")
        self.login_input = QLineEdit()
        self.login_input.setPlaceholderText("Введите логин")
        self.login_input.setFixedHeight(30)
        
        # Поле пароля
        password_label = QLabel("Пароль:")
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Введите пароль")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setFixedHeight(30)
        
        # Кнопка входа
        self.login_btn = QPushButton("Вход")
        self.login_btn.setFixedHeight(35)
        self.login_btn.clicked.connect(self.login)
        
        # Добавляем возможность входа по Enter
        self.password_input.returnPressed.connect(self.login)
        self.login_input.returnPressed.connect(lambda: self.password_input.setFocus())
        
        # Добавление элементов в форму
        form_layout.addWidget(login_label)
        form_layout.addWidget(self.login_input)
        form_layout.addWidget(password_label)
        form_layout.addWidget(self.password_input)
        form_layout.addSpacing(20)
        form_layout.addWidget(self.login_btn)
        
        main_layout.addLayout(form_layout)
        self.setLayout(main_layout)
    
    def login(self):
        login = self.login_input.text().strip()
        password = self.password_input.text().strip()
        
        if not login or not password:
            QMessageBox.warning(self, "Ошибка", "Заполните все поля")
            return
        
        # Подключаемся к БД
        if not self.db.connect():
            QMessageBox.critical(self, "Ошибка", "Не удалось подключиться к БД.\n"
                                                "Проверьте настройки подключения в database/db_config.py")
            return
        
        try:
            # ПРОСТАЯ ПРОВЕРКА: ищем пользователя с таким логином И паролем
            query = """
                SELECT e.*, 
                       CASE 
                           WHEN a.id_emp IS NOT NULL THEN 'Администратор'
                           WHEN m.id_emp IS NOT NULL THEN 'Менеджер'
                           ELSE e.position
                       END as role
                FROM Employees e
                LEFT JOIN Admins a ON e.id_emp = a.id_emp
                LEFT JOIN Managers m ON e.id_emp = m.id_emp
                WHERE e.login = %s AND e.password = %s
            """
            
            result = self.db.execute_query(query, (login, password))
            
            if result and len(result) > 0:
                user = result[0]
                QMessageBox.information(self, "Успех", f"Добро пожаловать, {user['firstname']}!")
                self.open_main_window(user)
            else:
                # Если не нашли, попробуем найти только по логину для диагностики
                check_query = "SELECT * FROM Employees WHERE login = %s"
                check_result = self.db.execute_query(check_query, (login,))
                
                if check_result and len(check_result) > 0:
                    # Пользователь есть, но пароль не совпадает
                    QMessageBox.warning(self, "Ошибка", "Неверный пароль")
                else:
                    # Пользователя нет
                    QMessageBox.warning(self, "Ошибка", f"Пользователь с логином '{login}' не найден")
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при входе: {str(e)}")
        finally:
            self.db.disconnect()
    
    def open_main_window(self, user):
        from desktop_app.main_window import MainWindow
        self.main_window = MainWindow(user, self.db)
        self.main_window.show()
        self.close()