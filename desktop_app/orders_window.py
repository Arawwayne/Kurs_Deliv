from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                             QTableWidget, QTableWidgetItem, QLabel, QComboBox,
                             QDateEdit, QHeaderView, QMessageBox, QFrame)
from PyQt6.QtCore import Qt, QDate
from desktop_app.order_dialog import OrderDialog

class OrdersWindow(QWidget):
    def __init__(self, user, db):
        super().__init__()
        self.user = user
        self.db = db
        self.init_ui()
        self.load_orders()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        
        # Верхняя панель с фильтрами
        filter_frame = QFrame()
        filter_frame.setFrameShape(QFrame.Shape.Box)
        filter_layout = QHBoxLayout(filter_frame)
        
        # Кнопка создания заказа
        self.create_btn = QPushButton("+ Создать заказ")
        self.create_btn.setFixedSize(120, 30)
        self.create_btn.clicked.connect(self.create_order)
        
        # КНОПКА ОБНОВЛЕНИЯ (новая)
        self.refresh_btn = QPushButton("🔄 Обновить")
        self.refresh_btn.setFixedSize(100, 30)
        self.refresh_btn.clicked.connect(self.load_orders)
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
        self.status_filter.addItems(["Все", "создан", "в работе", "выполнен", "отменён"])
        self.status_filter.currentTextChanged.connect(self.apply_filters)
        
        # Фильтр по дате
        date_label = QLabel("Дата создания:")
        self.date_filter = QDateEdit()
        self.date_filter.setDate(QDate.currentDate())
        self.date_filter.setCalendarPopup(True)
        self.date_filter.dateChanged.connect(self.apply_filters)
        
        # Кнопка сброса фильтров
        reset_btn = QPushButton("Сбросить")
        reset_btn.setFixedSize(80, 30)
        reset_btn.clicked.connect(self.reset_filters)
        
        filter_layout.addWidget(self.create_btn)
        filter_layout.addWidget(self.refresh_btn)  # Добавляем кнопку обновления
        filter_layout.addStretch()
        filter_layout.addWidget(status_label)
        filter_layout.addWidget(self.status_filter)
        filter_layout.addWidget(date_label)
        filter_layout.addWidget(self.date_filter)
        filter_layout.addWidget(reset_btn)
        
        # Статистика
        stats_frame = QFrame()
        stats_frame.setFrameShape(QFrame.Shape.Box)
        stats_layout = QHBoxLayout(stats_frame)
        
        self.total_label = QLabel("Всего: 0")
        self.created_label = QLabel("Создано: 0")
        self.inwork_label = QLabel("В работе: 0")
        self.completed_label = QLabel("Выполнено: 0")
        self.cancelled_label = QLabel("Отменено: 0")
        self.total_price_label = QLabel("Сумма: 0 ₽")
        
        stats_layout.addWidget(self.total_label)
        stats_layout.addWidget(self.created_label)
        stats_layout.addWidget(self.inwork_label)
        stats_layout.addWidget(self.completed_label)
        stats_layout.addWidget(self.cancelled_label)
        stats_layout.addStretch()
        stats_layout.addWidget(self.total_price_label)
        
        # Таблица заказов
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "ID", "Дата создания", "Клиент", "Телефон", 
            "Откуда", "Куда", "Статус", "Действия"
        ])
        
        # Растягиваем колонки
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(7, QHeaderView.ResizeMode.ResizeToContents)
        
        # Добавление элементов
        layout.addWidget(filter_frame)
        layout.addWidget(stats_frame)
        layout.addWidget(self.table)
    
    def load_orders(self):
        """Загрузка заказов из БД"""
        if not self.db.connect():
            QMessageBox.critical(self, "Ошибка", "Не удалось подключиться к БД")
            return
        
        query = """
            SELECT o.*, 
                   CONCAT(o.lastname, ' ', o.firstname, ' ', COALESCE(o.fathersname, '')) as fullname
            FROM Orders o
            ORDER BY o.creation_date DESC
        """
        
        self.orders = self.db.execute_query(query)
        self.db.disconnect()
        
        self.display_orders()
        self.update_stats()
        
        # Показываем уведомление об обновлении
        print(f"✅ Данные заказов обновлены. Загружено {len(self.orders)} записей")
    
    def display_orders(self):
        """Отображение заказов в таблице"""
        self.table.setRowCount(len(self.orders))
        
        for i, order in enumerate(self.orders):
            # ID
            self.table.setItem(i, 0, QTableWidgetItem(str(order['id_ord'])))
            
            # Дата создания
            creation_date = order['creation_date'].strftime('%d.%m.%Y %H:%M')
            self.table.setItem(i, 1, QTableWidgetItem(creation_date))
            
            # Клиент
            client_name = f"{order['lastname']} {order['firstname']}"
            if order.get('fathersname'):
                client_name += f" {order['fathersname']}"
            self.table.setItem(i, 2, QTableWidgetItem(client_name))
            
            # Телефон
            self.table.setItem(i, 3, QTableWidgetItem(order['phone']))
            
            # Адреса
            self.table.setItem(i, 4, QTableWidgetItem(order['adress_from']))
            self.table.setItem(i, 5, QTableWidgetItem(order['address_to']))
            
            # Статус
            status_item = QTableWidgetItem(order['status'])
            if order['status'] == 'выполнен':
                status_item.setBackground(Qt.GlobalColor.green)
            elif order['status'] == 'отменён':
                status_item.setBackground(Qt.GlobalColor.red)
            elif order['status'] == 'в работе':
                status_item.setBackground(Qt.GlobalColor.yellow)
            self.table.setItem(i, 6, status_item)
            
            # Кнопки действий
            btn_widget = QWidget()
            btn_layout = QHBoxLayout(btn_widget)
            btn_layout.setContentsMargins(2, 2, 2, 2)
            
            edit_btn = QPushButton("✎")
            edit_btn.setFixedSize(25, 25)
            edit_btn.clicked.connect(lambda checked, o=order: self.edit_order(o))
            
            btn_layout.addWidget(edit_btn)
            btn_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            
            self.table.setCellWidget(i, 7, btn_widget)
    
    def update_stats(self):
        """Обновление статистики"""
        total = len(self.orders)
        created = sum(1 for o in self.orders if o['status'] == 'создан')
        inwork = sum(1 for o in self.orders if o['status'] == 'в работе')
        completed = sum(1 for o in self.orders if o['status'] == 'выполнен')
        cancelled = sum(1 for o in self.orders if o['status'] == 'отменён')
        total_price = sum(o['price'] for o in self.orders if o['status'] != 'отменён')
        
        self.total_label.setText(f"Всего: {total}")
        self.created_label.setText(f"Создано: {created}")
        self.inwork_label.setText(f"В работе: {inwork}")
        self.completed_label.setText(f"Выполнено: {completed}")
        self.cancelled_label.setText(f"Отменено: {cancelled}")
        self.total_price_label.setText(f"Сумма: {total_price:.2f} ₽")
    
    def apply_filters(self):
        """Применение фильтров"""
        status = self.status_filter.currentText()
        date = self.date_filter.date().toString("yyyy-MM-dd")
        
        filtered_orders = []
        for order in self.orders:
            if status != "Все" and order['status'] != status:
                continue
            
            order_date = order['creation_date'].strftime("%Y-%m-%d")
            if order_date != date:
                continue
            
            filtered_orders.append(order)
        
        # Временное отображение отфильтрованных
        old_orders = self.orders
        self.orders = filtered_orders
        self.display_orders()
        self.orders = old_orders
    
    def reset_filters(self):
        """Сброс фильтров"""
        self.status_filter.setCurrentIndex(0)
        self.date_filter.setDate(QDate.currentDate())
        self.display_orders()
    
    def create_order(self):
        """Создание нового заказа"""
        dialog = OrderDialog(self.user, self.db, self)
        if dialog.exec():
            self.load_orders()
    
    def edit_order(self, order):
        """Редактирование заказа"""
        dialog = OrderDialog(self.user, self.db, self, order)
        if dialog.exec():
            self.load_orders()