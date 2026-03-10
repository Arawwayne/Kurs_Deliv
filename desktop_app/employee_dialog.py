from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QFormLayout, QLineEdit,
                             QComboBox, QDateEdit, QDialogButtonBox, QMessageBox)
from PyQt6.QtCore import QDate

class EmployeeDialog(QDialog):
    def __init__(self, db, parent=None, employee=None):
        super().__init__(parent)
        self.db = db
        self.employee = employee
        self.init_ui()
        
        if employee:
            self.load_employee_data()
    
    def init_ui(self):
        self.setWindowTitle("Регистрация сотрудника" if not self.employee else "Редактирование сотрудника")
        self.setMinimumSize(400, 450)
        
        layout = QVBoxLayout(self)
        
        # Форма
        form_layout = QFormLayout()
        
        # ФИО
        self.lastname = QLineEdit()
        self.firstname = QLineEdit()
        self.fathersname = QLineEdit()
        
        form_layout.addRow("Фамилия:", self.lastname)
        form_layout.addRow("Имя:", self.firstname)
        form_layout.addRow("Отчество:", self.fathersname)
        
        # Контактные данные
        self.login = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        
        self.phone = QLineEdit()
        self.phone.setPlaceholderText("89001234567")
        
        form_layout.addRow("Логин:", self.login)
        form_layout.addRow("Пароль:", self.password)
        form_layout.addRow("Телефон:", self.phone)
        
        # Дата рождения
        self.dateofbirth = QDateEdit()
        self.dateofbirth.setDate(QDate.currentDate().addYears(-30))
        self.dateofbirth.setCalendarPopup(True)
        form_layout.addRow("Дата рождения:", self.dateofbirth)
        
        # Должность
        self.position = QComboBox()
        self.position.addItems(["Администратор", "Менеджер"])
        form_layout.addRow("Должность:", self.position)
        
        # Email для администратора
        self.email = QLineEdit()
        self.email.setPlaceholderText("admin@delivery.ru")
        form_layout.addRow("Email:", self.email)
        
        layout.addLayout(form_layout)
        
        # Кнопки
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | 
            QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self.save_employee)
        button_box.rejected.connect(self.reject)
        
        layout.addWidget(button_box)
        
        # Связываем выбор должности с полем email
        self.position.currentTextChanged.connect(self.toggle_email_field)
        self.toggle_email_field(self.position.currentText())
    
    def toggle_email_field(self, position):
        """Показываем/скрываем поле email в зависимости от должности"""
        if position == "Администратор":
            self.email.setEnabled(True)
        else:
            self.email.setEnabled(False)
            self.email.clear()
    
    def load_employee_data(self):
        """Загрузка данных сотрудника"""
        self.lastname.setText(self.employee['lastname'])
        self.firstname.setText(self.employee['firstname'])
        self.fathersname.setText(self.employee['fathersname'] or '')
        self.login.setText(self.employee['login'])
        self.password.setText(self.employee['password'])
        self.phone.setText(self.employee['phone'])
        
        # Конвертируем дату
        if isinstance(self.employee['dateofbirth'], str):
            date_parts = self.employee['dateofbirth'].split('-')
            if len(date_parts) == 3:
                self.dateofbirth.setDate(QDate(int(date_parts[0]), int(date_parts[1]), int(date_parts[2])))
        else:
            self.dateofbirth.setDate(QDate.fromString(
                self.employee['dateofbirth'].strftime("%Y-%m-%d"),
                "yyyy-MM-dd"
            ))
        
        # Определяем роль для отображения
        # Проверяем, есть ли сотрудник в таблицах ролей
        if not self.db.connect():
            QMessageBox.critical(self, "Ошибка", "Не удалось подключиться к БД")
            return
        
        # Проверяем, является ли администратором
        check_admin = self.db.execute_query(
            "SELECT * FROM Admins WHERE id_emp = %s", 
            (self.employee['id_emp'],)
        )
        
        if check_admin and len(check_admin) > 0:
            self.position.setCurrentText("Администратор")
            self.email.setText(check_admin[0]['email'])
        else:
            # Проверяем, является ли менеджером
            check_manager = self.db.execute_query(
                "SELECT * FROM Managers WHERE id_emp = %s", 
                (self.employee['id_emp'],)
            )
            if check_manager and len(check_manager) > 0:
                self.position.setCurrentText("Менеджер")
        
        self.db.disconnect()
    
    def save_employee(self):
        """Сохранение сотрудника"""
        # Проверка обязательных полей
        if not self.lastname.text() or not self.firstname.text():
            QMessageBox.warning(self, "Ошибка", "Заполните фамилию и имя")
            return
        
        if not self.login.text() or not self.password.text():
            QMessageBox.warning(self, "Ошибка", "Заполните логин и пароль")
            return
        
        if not self.phone.text():
            QMessageBox.warning(self, "Ошибка", "Заполните телефон")
            return
        
        if self.position.currentText() == "Администратор" and not self.email.text():
            QMessageBox.warning(self, "Ошибка", "Для администратора укажите email")
            return
        
        if not self.db.connect():
            QMessageBox.critical(self, "Ошибка", "Не удалось подключиться к БД")
            return
        
        try:
            # Начинаем транзакцию
            self.db.connection.start_transaction()
            
            if self.employee:
                # Обновление существующего сотрудника
                query = """
                    UPDATE Employees SET
                        firstname = %s, lastname = %s, fathersname = %s,
                        login = %s, password = %s, phone = %s, dateofbirth = %s
                    WHERE id_emp = %s
                """
                
                params = (
                    self.firstname.text(),
                    self.lastname.text(),
                    self.fathersname.text() or None,
                    self.login.text(),
                    self.password.text(),
                    self.phone.text(),
                    self.dateofbirth.date().toString("yyyy-MM-dd"),
                    self.employee['id_emp']
                )
                
                self.db.execute_update(query, params)
                emp_id = self.employee['id_emp']
                
                # Удаляем старые роли
                self.db.execute_delete("DELETE FROM Admins WHERE id_emp = %s", (emp_id,))
                self.db.execute_delete("DELETE FROM Managers WHERE id_emp = %s", (emp_id,))
                
            else:
                # Создание нового сотрудника
                query = """
                    INSERT INTO Employees (
                        firstname, lastname, fathersname, login,
                        password, phone, dateofbirth, position
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """
                
                params = (
                    self.firstname.text(),
                    self.lastname.text(),
                    self.fathersname.text() or None,
                    self.login.text(),
                    self.password.text(),
                    self.phone.text(),
                    self.dateofbirth.date().toString("yyyy-MM-dd"),
                    self.position.currentText()
                )
                
                emp_id = self.db.execute_insert(query, params)
            
            # Добавляем новую роль
            if emp_id:
                if self.position.currentText() == "Администратор":
                    # Добавляем в админы
                    query = "INSERT INTO Admins (id_emp, email) VALUES (%s, %s)"
                    self.db.execute_insert(query, (emp_id, self.email.text()))
                    print(f"Администратор добавлен: {emp_id}, {self.email.text()}")
                else:
                    # Добавляем в менеджеры
                    query = "INSERT INTO Managers (id_emp) VALUES (%s)"
                    self.db.execute_insert(query, (emp_id,))
                    print(f"Менеджер добавлен: {emp_id}")
            
            # Подтверждаем транзакцию
            self.db.connection.commit()
            self.db.disconnect()
            
            QMessageBox.information(self, "Успех", "Сотрудник успешно сохранен")
            self.accept()
            
        except Exception as e:
            # Откатываем транзакцию в случае ошибки
            self.db.connection.rollback()
            self.db.disconnect()
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить сотрудника: {str(e)}")
            print(f"Детали ошибки: {e}")