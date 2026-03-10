from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                             QTableWidget, QTableWidgetItem, QLabel, QComboBox,
                             QHeaderView, QMessageBox, QFrame)
from PyQt6.QtCore import Qt
from desktop_app.courier_dialog import CourierDialog

class CouriersWindow(QWidget):
    def __init__(self, user, db):
        super().__init__()
        self.user = user
        self.db = db
        self.init_ui()
        self.load_couriers()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        
        # Верхняя панель
        top_frame = QFrame()
        top_frame.setFrameShape(QFrame.Shape.Box)
        top_layout = QHBoxLayout(top_frame)
        
        # Кнопка создания курьера
        self.create_btn = QPushButton("+ Зарегистрировать курьера")
        self.create_btn.setFixedSize(200, 30)
        self.create_btn.clicked.connect(self.create_courier)
        
        # КНОПКА ОБНОВЛЕНИЯ (новая)
        self.refresh_btn = QPushButton("🔄 Обновить")
        self.refresh_btn.setFixedSize(100, 30)
        self.refresh_btn.clicked.connect(self.load_couriers)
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
        
        # Фильтр по статусу
        status_label = QLabel("Статус:")
        self.status_filter = QComboBox()
        self.status_filter.addItems(["Все", "свободен", "занят"])
        self.status_filter.currentTextChanged.connect(self.apply_filters)
        
        # Кнопка сброса
        reset_btn = QPushButton("Сбросить")
        reset_btn.setFixedSize(80, 30)
        reset_btn.clicked.connect(self.reset_filters)
        
        top_layout.addWidget(self.create_btn)
        top_layout.addWidget(self.refresh_btn)  # Добавляем кнопку обновления
        top_layout.addStretch()
        top_layout.addWidget(status_label)
        top_layout.addWidget(self.status_filter)
        top_layout.addWidget(reset_btn)
        
        # Таблица курьеров
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "ID", "ФИО", "Telegram", "Телефон", 
            "Дата рождения", "Статус", "Транспорт", "Действия"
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
        header.setSectionResizeMode(7, QHeaderView.ResizeMode.ResizeToContents)
        
        layout.addWidget(top_frame)
        layout.addWidget(self.table)
    
    def load_couriers(self):
        """Загрузка курьеров из БД"""
        if not self.db.connect():
            QMessageBox.critical(self, "Ошибка", "Не удалось подключиться к БД")
            return
        
        query = """
            SELECT c.*, 
                   CONCAT(c.lastname, ' ', c.firstname, ' ', COALESCE(c.fathersname, '')) as fullname
            FROM Couriers c
            ORDER BY c.lastname
        """
        
        self.couriers = self.db.execute_query(query)
        self.db.disconnect()
        
        self.display_couriers()
        print(f"✅ Данные курьеров обновлены. Загружено {len(self.couriers)} записей")
    
    def display_couriers(self):
        """Отображение курьеров в таблице"""
        self.table.setRowCount(len(self.couriers))
        
        for i, courier in enumerate(self.couriers):
            # ID
            self.table.setItem(i, 0, QTableWidgetItem(str(courier['id_cour'])))
            
            # ФИО
            fio = f"{courier['lastname']} {courier['firstname']}"
            if courier.get('fathersname'):
                fio += f" {courier['fathersname']}"
            self.table.setItem(i, 1, QTableWidgetItem(fio))
            
            # Telegram
            self.table.setItem(i, 2, QTableWidgetItem(courier['tg_login']))
            
            # Телефон
            self.table.setItem(i, 3, QTableWidgetItem(courier['phone']))
            
            # Дата рождения
            birth_date = courier['dateofbirth'].strftime('%d.%m.%Y')
            self.table.setItem(i, 4, QTableWidgetItem(birth_date))
            
            # Статус
            status_item = QTableWidgetItem(courier['work_status'])
            if courier['work_status'] == 'свободен':
                status_item.setBackground(Qt.GlobalColor.green)
            else:
                status_item.setBackground(Qt.GlobalColor.yellow)
            self.table.setItem(i, 5, status_item)
            
            # Транспорт
            self.table.setItem(i, 6, QTableWidgetItem(courier['deliv_var'] or 'не указан'))
            
            # Кнопки действий
            btn_widget = QWidget()
            btn_layout = QHBoxLayout(btn_widget)
            btn_layout.setContentsMargins(2, 2, 2, 2)
            
            edit_btn = QPushButton("✎")
            edit_btn.setFixedSize(25, 25)
            edit_btn.clicked.connect(lambda checked, c=courier: self.edit_courier(c))
            
            btn_layout.addWidget(edit_btn)
            btn_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            
            self.table.setCellWidget(i, 7, btn_widget)
    
    def apply_filters(self):
        """Применение фильтров"""
        status = self.status_filter.currentText()
        
        filtered_couriers = []
        for courier in self.couriers:
            if status != "Все" and courier['work_status'] != status:
                continue
            filtered_couriers.append(courier)
        
        old_couriers = self.couriers
        self.couriers = filtered_couriers
        self.display_couriers()
        self.couriers = old_couriers
    
    def reset_filters(self):
        """Сброс фильтров"""
        self.status_filter.setCurrentIndex(0)
        self.display_couriers()
    
    def create_courier(self):
        """Создание нового курьера"""
        dialog = CourierDialog(self.db, self)
        if dialog.exec():
            self.load_couriers()
    
    def edit_courier(self, courier):
        """Редактирование курьера"""
        dialog = CourierDialog(self.db, self, courier)
        if dialog.exec():
            self.load_couriers()