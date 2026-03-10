from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                             QTableWidget, QTableWidgetItem, QLabel, QComboBox,
                             QHeaderView, QMessageBox, QFrame)
from PyQt6.QtCore import Qt
from desktop_app.employee_dialog import EmployeeDialog

class EmployeesWindow(QWidget):
    def __init__(self, user, db):
        super().__init__()
        self.user = user
        self.db = db
        self.init_ui()
        self.load_employees()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        
        # Верхняя панель
        top_frame = QFrame()
        top_frame.setFrameShape(QFrame.Shape.Box)
        top_layout = QHBoxLayout(top_frame)
        
        # Кнопка создания сотрудника
        self.create_btn = QPushButton("+ Зарегистрировать сотрудника")
        self.create_btn.setFixedSize(200, 30)
        self.create_btn.clicked.connect(self.create_employee)
        
        # КНОПКА ОБНОВЛЕНИЯ (новая)
        self.refresh_btn = QPushButton("🔄 Обновить")
        self.refresh_btn.setFixedSize(100, 30)
        self.refresh_btn.clicked.connect(self.load_employees)
        self.refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        
        # Фильтр по должности
        position_label = QLabel("Должность:")
        self.position_filter = QComboBox()
        self.position_filter.addItems(["Все", "Администратор", "Менеджер"])
        self.position_filter.currentTextChanged.connect(self.apply_filters)
        
        # Кнопка сброса
        reset_btn = QPushButton("Сбросить")
        reset_btn.setFixedSize(80, 30)
        reset_btn.clicked.connect(self.reset_filters)
        
        top_layout.addWidget(self.create_btn)
        top_layout.addWidget(self.refresh_btn)  # Добавляем кнопку обновления
        top_layout.addStretch()
        top_layout.addWidget(position_label)
        top_layout.addWidget(self.position_filter)
        top_layout.addWidget(reset_btn)
        
        # Таблица сотрудников
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "ID", "ФИО", "Логин", "Телефон", 
            "Дата рождения", "Должность", "Действия"
        ])
        
        # Растягиваем колонки
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)
        
        layout.addWidget(top_frame)
        layout.addWidget(self.table)
    
    def load_employees(self):
        """Загрузка сотрудников из БД"""
        if not self.db.connect():
            QMessageBox.critical(self, "Ошибка", "Не удалось подключиться к БД")
            return
        
        query = """
            SELECT e.*, 
                   CONCAT(e.lastname, ' ', e.firstname, ' ', COALESCE(e.fathersname, '')) as fullname,
                   CASE WHEN a.id_emp IS NOT NULL THEN 'Администратор'
                        WHEN m.id_emp IS NOT NULL THEN 'Менеджер'
                   END as role
            FROM Employees e
            LEFT JOIN Admins a ON e.id_emp = a.id_emp
            LEFT JOIN Managers m ON e.id_emp = m.id_emp
            ORDER BY e.lastname
        """
        
        self.employees = self.db.execute_query(query)
        self.db.disconnect()
        
        self.display_employees()
        print(f"✅ Данные сотрудников обновлены. Загружено {len(self.employees)} записей")
    
    def display_employees(self):
        """Отображение сотрудников в таблице"""
        self.table.setRowCount(len(self.employees))
        
        for i, emp in enumerate(self.employees):
            # ID
            self.table.setItem(i, 0, QTableWidgetItem(str(emp['id_emp'])))
            
            # ФИО
            fio = f"{emp['lastname']} {emp['firstname']}"
            if emp.get('fathersname'):
                fio += f" {emp['fathersname']}"
            self.table.setItem(i, 1, QTableWidgetItem(fio))
            
            # Логин
            self.table.setItem(i, 2, QTableWidgetItem(emp['login']))
            
            # Телефон
            self.table.setItem(i, 3, QTableWidgetItem(emp['phone']))
            
            # Дата рождения
            birth_date = emp['dateofbirth'].strftime('%d.%m.%Y')
            self.table.setItem(i, 4, QTableWidgetItem(birth_date))
            
            # Должность
            self.table.setItem(i, 5, QTableWidgetItem(emp['role'] or 'Не назначена'))
            
            # Кнопки действий
            btn_widget = QWidget()
            btn_layout = QHBoxLayout(btn_widget)
            btn_layout.setContentsMargins(2, 2, 2, 2)
            
            edit_btn = QPushButton("✎")
            edit_btn.setFixedSize(25, 25)
            edit_btn.clicked.connect(lambda checked, e=emp: self.edit_employee(e))
            
            btn_layout.addWidget(edit_btn)
            btn_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            
            self.table.setCellWidget(i, 6, btn_widget)
    
    def apply_filters(self):
        """Применение фильтров"""
        position = self.position_filter.currentText()
        
        filtered_employees = []
        for emp in self.employees:
            if position != "Все" and (emp['role'] or 'Не назначена') != position:
                continue
            filtered_employees.append(emp)
        
        old_employees = self.employees
        self.employees = filtered_employees
        self.display_employees()
        self.employees = old_employees
    
    def reset_filters(self):
        """Сброс фильтров"""
        self.position_filter.setCurrentIndex(0)
        self.display_employees()
    
    def create_employee(self):
        """Создание нового сотрудника"""
        dialog = EmployeeDialog(self.db, self)
        if dialog.exec():
            self.load_employees()
    
    def edit_employee(self, employee):
        """Редактирование сотрудника"""
        dialog = EmployeeDialog(self.db, self, employee)
        if dialog.exec():
            self.load_employees()


class NoAccessWindow(QWidget):
    """Окно для отображения при отсутствии доступа"""
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        label = QLabel("У вас нет доступа к этому разделу")
        label.setStyleSheet("font-size: 18px; color: red;")
        layout.addWidget(label)