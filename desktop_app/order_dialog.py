from PyQt6.QtWidgets import (QWidget, QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
                             QLabel, QLineEdit, QPushButton, QMessageBox,
                             QDateTimeEdit, QComboBox, QTableWidget,
                             QTableWidgetItem, QHeaderView, QFrame, QDialogButtonBox)
from PyQt6.QtCore import Qt, QDateTime
from desktop_app.delivery_list_dialog import DeliveryListDialog
from datetime import datetime
import requests
import json
from telegram_bot.bot import courier_chats, send_order_notification

class OrderDialog(QDialog):
    def __init__(self, user, db, parent=None, order=None):
        super().__init__(parent)
        self.user = user
        self.db = db
        self.order = order
        self.delivery_items = []
        self.init_ui()
        
        if order:
            self.load_order_data()
    
    def init_ui(self):
        self.setWindowTitle("Создание заказа" if not self.order else "Редактирование заказа")
        self.setMinimumSize(600, 500)
        
        layout = QVBoxLayout(self)
        
        # Форма с данными заказа
        form_widget = QFrame()
        form_widget.setFrameShape(QFrame.Shape.Box)
        form_layout = QFormLayout(form_widget)
        
        # Данные клиента
        self.firstname = QLineEdit()
        self.lastname = QLineEdit()
        self.fathersname = QLineEdit()
        self.phone = QLineEdit()
        
        form_layout.addRow("Имя клиента:", self.firstname)
        form_layout.addRow("Фамилия клиента:", self.lastname)
        form_layout.addRow("Отчество клиента:", self.fathersname)
        form_layout.addRow("Телефон клиента:", self.phone)
        
        # Адреса
        self.address_from = QLineEdit()
        self.address_to = QLineEdit()
        
        form_layout.addRow("Адрес отправки:", self.address_from)
        form_layout.addRow("Адрес доставки:", self.address_to)
        
        # Даты
        self.creation_date = QDateTimeEdit()
        self.creation_date.setDateTime(QDateTime.currentDateTime())
        self.creation_date.setCalendarPopup(True)
        
        self.delivery_date = QDateTimeEdit()
        self.delivery_date.setDateTime(QDateTime.currentDateTime().addDays(1))
        self.delivery_date.setCalendarPopup(True)
        
        form_layout.addRow("Дата создания:", self.creation_date)
        form_layout.addRow("Дата доставки:", self.delivery_date)
        
        # Статус
        self.status = QComboBox()
        self.status.addItems(["создан", "в работе", "выполнен", "отменён"])
        form_layout.addRow("Статус:", self.status)
        
        # Общая сумма
        self.total_price = QLabel("0.00 ₽")
        form_layout.addRow("Общая сумма:", self.total_price)
        
        layout.addWidget(form_widget)
        
        # Список товаров
        list_label = QLabel("Список товаров:")
        layout.addWidget(list_label)
        
        self.items_table = QTableWidget()
        self.items_table.setColumnCount(5)
        self.items_table.setHorizontalHeaderLabels([
            "Название", "Вес", "Габариты", "Цена", "Действия"
        ])
        
        header = self.items_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        
        layout.addWidget(self.items_table)
        
        # Кнопки управления списком
        btn_layout = QHBoxLayout()
        
        add_item_btn = QPushButton("+ Добавить товар")
        add_item_btn.clicked.connect(self.add_item)
        
        btn_layout.addWidget(add_item_btn)
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
        
        # Кнопки диалога
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | 
            QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self.save_order)
        button_box.rejected.connect(self.reject)
        
        layout.addWidget(button_box)
    
    def load_order_data(self):
        """Загрузка данных заказа"""
        self.firstname.setText(self.order['firstname'] or '')
        self.lastname.setText(self.order['lastname'] or '')
        self.fathersname.setText(self.order['fathersname'] or '')
        self.phone.setText(self.order['phone'])
        self.address_from.setText(self.order['adress_from'])
        self.address_to.setText(self.order['address_to'])
        
        self.creation_date.setDateTime(QDateTime.fromString(
            self.order['creation_date'].strftime("%Y-%m-%d %H:%M:%S"),
            "yyyy-MM-dd HH:mm:ss"
        ))
        self.delivery_date.setDateTime(QDateTime.fromString(
            self.order['delivery_date'].strftime("%Y-%m-%d %H:%M:%S"),
            "yyyy-MM-dd HH:mm:ss"
        ))
        
        index = self.status.findText(self.order['status'])
        if index >= 0:
            self.status.setCurrentIndex(index)
        
        # Загрузка списка товаров
        self.load_delivery_items()
    
    def load_delivery_items(self):
        """Загрузка списка товаров"""
        if not self.db.connect():
            return
        
        query = "SELECT * FROM DeliveryList WHERE id_ord = %s ORDER BY `index`"
        self.delivery_items = self.db.execute_query(query, (self.order['id_ord'],))
        self.db.disconnect()
        
        self.display_items()
        self.calculate_total()
    
    def display_items(self):
        """Отображение товаров в таблице"""
        self.items_table.setRowCount(len(self.delivery_items))
        
        for i, item in enumerate(self.delivery_items):
            self.items_table.setItem(i, 0, QTableWidgetItem(item['name']))
            self.items_table.setItem(i, 1, QTableWidgetItem(item['weight']))
            self.items_table.setItem(i, 2, QTableWidgetItem(item['proportions']))
            self.items_table.setItem(i, 3, QTableWidgetItem(f"{item['price']:.2f} ₽"))
            
            # Кнопка удаления
            btn_widget = QWidget()
            btn_layout = QHBoxLayout(btn_widget)
            btn_layout.setContentsMargins(2, 2, 2, 2)
            
            delete_btn = QPushButton("×")
            delete_btn.setFixedSize(25, 25)
            delete_btn.clicked.connect(lambda checked, idx=i: self.delete_item(idx))
            
            btn_layout.addWidget(delete_btn)
            btn_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            
            self.items_table.setCellWidget(i, 4, btn_widget)
    
    def calculate_total(self):
        """Расчет общей суммы"""
        total = sum(item['price'] for item in self.delivery_items)
        self.total_price.setText(f"{total:.2f} ₽")
        return total
    
    def add_item(self):
        """Добавление товара"""
        dialog = DeliveryListDialog(self)
        if dialog.exec():
            item_data = dialog.get_data()
            
            if not self.delivery_items:
                index = 0
            else:
                index = max(item['index'] for item in self.delivery_items) + 1
            
            item_data['index'] = index
            self.delivery_items.append(item_data)
            self.display_items()
            self.calculate_total()
    
    def delete_item(self, index):
        """Удаление товара"""
        from PyQt6.QtWidgets import QMessageBox
        
        reply = QMessageBox.question(
            self, "Подтверждение",
            "Удалить товар из списка?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            del self.delivery_items[index]
            self.display_items()
            self.calculate_total()
    
    def save_order(self):
        """Сохранение заказа"""
        # Проверка обязательных полей
        if not self.phone.text() or not self.address_from.text() or not self.address_to.text():
            QMessageBox.warning(self, "Ошибка", "Заполните обязательные поля")
            return
        
        if not self.delivery_items:
            QMessageBox.warning(self, "Ошибка", "Добавьте хотя бы один товар")
            return
        
        if not self.db.connect():
            QMessageBox.critical(self, "Ошибка", "Не удалось подключиться к БД")
            return
        
        try:
            # Начинаем транзакцию
            self.db.connection.start_transaction()
            
            if self.order:
                # Обновление существующего заказа
                query = """
                    UPDATE Orders SET
                        firstname = %s, lastname = %s, fathersname = %s,
                        phone = %s, adress_from = %s, address_to = %s,
                        delivery_date = %s, status = %s, price = %s
                    WHERE id_ord = %s
                """
                
                params = (
                    self.firstname.text() or None,
                    self.lastname.text() or None,
                    self.fathersname.text() or None,
                    self.phone.text(),
                    self.address_from.text(),
                    self.address_to.text(),
                    self.delivery_date.dateTime().toString("yyyy-MM-dd HH:mm:ss"),
                    self.status.currentText(),
                    self.calculate_total(),
                    self.order['id_ord']
                )
                
                self.db.execute_update(query, params)
                
                # Удаление старых товаров
                self.db.execute_delete("DELETE FROM DeliveryList WHERE id_ord = %s", 
                                      (self.order['id_ord'],))
                
                order_id = self.order['id_ord']
            else:
                # Создание нового заказа
                query = """
                    INSERT INTO Orders (
                        creation_date, delivery_date, firstname, lastname,
                        fathersname, phone, adress_from, address_to, status, price
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                
                params = (
                    self.creation_date.dateTime().toString("yyyy-MM-dd HH:mm:ss"),
                    self.delivery_date.dateTime().toString("yyyy-MM-dd HH:mm:ss"),
                    self.firstname.text() or None,
                    self.lastname.text() or None,
                    self.fathersname.text() or None,
                    self.phone.text(),
                    self.address_from.text(),
                    self.address_to.text(),
                    'создан',
                    self.calculate_total()
                )
                
                order_id = self.db.execute_insert(query, params)
                
                # Назначение ответственного менеджера
                if order_id:
                    # Проверяем, является ли пользователь менеджером
                    check_manager = self.db.execute_query(
                        "SELECT * FROM Managers WHERE id_emp = %s", 
                        (self.user['id_emp'],)
                    )
                    
                    if check_manager and len(check_manager) > 0:
                        # Пользователь уже в таблице Managers
                        query = "INSERT INTO RespManagers (id_emp, id_ord) VALUES (%s, %s)"
                        self.db.execute_insert(query, (self.user['id_emp'], order_id))
                        print(f"Менеджер {self.user['id_emp']} назначен на заказ {order_id}")
                    else:
                        # Проверяем, может пользователь администратор?
                        check_admin = self.db.execute_query(
                            "SELECT * FROM Admins WHERE id_emp = %s", 
                            (self.user['id_emp'],)
                        )
                        
                        if check_admin and len(check_admin) > 0:
                            # Администратор тоже может создавать заказы
                            print(f"Администратор {self.user['id_emp']} создал заказ {order_id}")
                        else:
                            # Если нет ни в одной таблице ролей - добавляем как менеджера
                            print(f"Добавляем сотрудника {self.user['id_emp']} в менеджеры")
                            self.db.execute_insert(
                                "INSERT IGNORE INTO Managers (id_emp) VALUES (%s)",
                                (self.user['id_emp'],)
                            )
                            query = "INSERT INTO RespManagers (id_emp, id_ord) VALUES (%s, %s)"
                            self.db.execute_insert(query, (self.user['id_emp'], order_id))
            
            # Сохранение товаров
            if order_id:
                for i, item in enumerate(self.delivery_items):
                    query = """
                        INSERT INTO DeliveryList (id_ord, `index`, name, weight, proportions, price)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """
                    params = (
                        order_id, i, item['name'],
                        item['weight'], item['proportions'], item['price']
                    )
                    self.db.execute_insert(query, params)
                
                # Если заказ новый, отправляем в Telegram
                if not self.order:
                    self.send_order_to_telegram(order_id)
            
            # Подтверждаем транзакцию
            self.db.connection.commit()
            self.db.disconnect()
            
            QMessageBox.information(self, "Успех", "Заказ успешно сохранен")
            self.accept()
            
        except Exception as e:
            # Откатываем транзакцию в случае ошибки
            self.db.connection.rollback()
            self.db.disconnect()
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить заказ: {str(e)}")
            print(f"Детали ошибки: {e}")
    
    def send_order_to_telegram(self, order_id):
        """Отправка заказа в Telegram"""
        try:
            # Импортируем словарь с chat_id из бота
            # Для этого нужно добавить импорт в начале файла:
            # from telegram_bot.bot import courier_chats, send_order_notification
            
            # Формируем данные заказа
            order_data = {
                'id': order_id,
                'adress_from': self.address_from.text(),
                'address_to': self.address_to.text(),
                'phone': self.phone.text(),
                'price': self.calculate_total(),
                'items': self.delivery_items
            }
            
            # Отправляем через функцию бота
            results = send_order_notification(order_id, order_data)
            
            if results:
                print(f"✅ Отправлено {len(results)} курьерам")
            else:
                print("❌ Нет курьеров для отправки")
                
        except Exception as e:
            print(f"❌ Ошибка при отправке заказа в Telegram: {e}")