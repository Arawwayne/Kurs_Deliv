from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QFormLayout, QLineEdit,
                             QComboBox, QDateEdit, QDialogButtonBox, QMessageBox)
from PyQt6.QtCore import QDate

class CourierDialog(QDialog):
    def __init__(self, db, parent=None, courier=None):
        super().__init__(parent)
        self.db = db
        self.courier = courier
        self.init_ui()
        
        if courier:
            self.load_courier_data()
    
    def init_ui(self):
        self.setWindowTitle("Регистрация курьера" if not self.courier else "Редактирование курьера")
        self.setMinimumSize(400, 400)
        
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
        self.tg_login = QLineEdit()
        self.tg_login.setPlaceholderText("@username")
        
        self.phone = QLineEdit()
        self.phone.setPlaceholderText("89001234567")
        
        form_layout.addRow("Telegram:", self.tg_login)
        form_layout.addRow("Телефон:", self.phone)
        
        # Дата рождения
        self.dateofbirth = QDateEdit()
        self.dateofbirth.setDate(QDate.currentDate().addYears(-25))
        self.dateofbirth.setCalendarPopup(True)
        form_layout.addRow("Дата рождения:", self.dateofbirth)
        
        # Транспорт
        self.deliv_var = QComboBox()
        self.deliv_var.addItems(["пеший", "велосипед", "авто", "мото"])
        form_layout.addRow("Транспорт:", self.deliv_var)
        
        # Статус
        self.work_status = QComboBox()
        self.work_status.addItems(["свободен", "занят"])
        form_layout.addRow("Статус:", self.work_status)
        
        # Водительское удостоверение (только для авто)
        self.license_num = QLineEdit()
        self.license_num.setPlaceholderText("Номер ВУ")
        form_layout.addRow("Номер ВУ:", self.license_num)
        
        layout.addLayout(form_layout)
        
        # Кнопки
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | 
            QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self.save_courier)
        button_box.rejected.connect(self.reject)
        
        layout.addWidget(button_box)
        
        # Связываем выбор транспорта с полем ВУ
        self.deliv_var.currentTextChanged.connect(self.toggle_license_field)
        self.toggle_license_field(self.deliv_var.currentText())
    
    def toggle_license_field(self, transport):
        """Показываем/скрываем поле ВУ в зависимости от транспорта"""
        if transport == "авто":
            self.license_num.setEnabled(True)
        else:
            self.license_num.setEnabled(False)
            self.license_num.clear()
    
    def load_courier_data(self):
        """Загрузка данных курьера"""
        self.lastname.setText(self.courier['lastname'])
        self.firstname.setText(self.courier['firstname'])
        self.fathersname.setText(self.courier['fathersname'] or '')
        self.tg_login.setText(self.courier['tg_login'])
        self.phone.setText(self.courier['phone'])
        
        self.dateofbirth.setDate(QDate.fromString(
            self.courier['dateofbirth'].strftime("%Y-%m-%d"),
            "yyyy-MM-dd"
        ))
        
        index = self.deliv_var.findText(self.courier['deliv_var'] or 'пеший')
        if index >= 0:
            self.deliv_var.setCurrentIndex(index)
        
        index = self.work_status.findText(self.courier['work_status'])
        if index >= 0:
            self.work_status.setCurrentIndex(index)
        
        # Загрузка ВУ
        if self.courier['deliv_var'] == 'авто':
            self.load_driving_license()
    
    def load_driving_license(self):
        """Загрузка водительского удостоверения"""
        if not self.db.connect():
            return
        
        query = "SELECT license_num FROM DrivingLicense WHERE id_cour = %s"
        result = self.db.execute_query(query, (self.courier['id_cour'],))
        self.db.disconnect()
        
        if result and len(result) > 0:
            self.license_num.setText(str(result[0]['license_num']))
    
    def save_courier(self):
        """Сохранение курьера"""
        # Проверка обязательных полей
        if not self.lastname.text() or not self.firstname.text():
            QMessageBox.warning(self, "Ошибка", "Заполните фамилию и имя")
            return
        
        if not self.tg_login.text() or not self.phone.text():
            QMessageBox.warning(self, "Ошибка", "Заполните Telegram и телефон")
            return
        
        if self.deliv_var.currentText() == "авто" and not self.license_num.text():
            QMessageBox.warning(self, "Ошибка", "Для автомобиля укажите номер ВУ")
            return
        
        if not self.db.connect():
            QMessageBox.critical(self, "Ошибка", "Не удалось подключиться к БД")
            return
        
        try:
            if self.courier:
                # Обновление
                query = """
                    UPDATE Couriers SET
                        firstname = %s, lastname = %s, fathersname = %s,
                        tg_login = %s, phone = %s, dateofbirth = %s,
                        deliv_var = %s, work_status = %s
                    WHERE id_cour = %s
                """
                
                params = (
                    self.firstname.text(),
                    self.lastname.text(),
                    self.fathersname.text() or None,
                    self.tg_login.text(),
                    self.phone.text(),
                    self.dateofbirth.date().toString("yyyy-MM-dd"),
                    self.deliv_var.currentText(),
                    self.work_status.currentText(),
                    self.courier['id_cour']
                )
                
                self.db.execute_update(query, params)
                courier_id = self.courier['id_cour']
            else:
                # Создание
                query = """
                    INSERT INTO Couriers (
                        firstname, lastname, fathersname, tg_login,
                        phone, dateofbirth, deliv_var, work_status
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """
                
                params = (
                    self.firstname.text(),
                    self.lastname.text(),
                    self.fathersname.text() or None,
                    self.tg_login.text(),
                    self.phone.text(),
                    self.dateofbirth.date().toString("yyyy-MM-dd"),
                    self.deliv_var.currentText(),
                    self.work_status.currentText()
                )
                
                courier_id = self.db.execute_insert(query, params)
            
            # Сохранение ВУ
            if courier_id and self.deliv_var.currentText() == "авто" and self.license_num.text():
                # Удаляем старое, если есть
                self.db.execute_delete("DELETE FROM DrivingLicense WHERE id_cour = %s", (courier_id,))
                
                # Добавляем новое
                query = "INSERT INTO DrivingLicense (id_cour, license_num) VALUES (%s, %s)"
                self.db.execute_insert(query, (courier_id, int(self.license_num.text())))
            
            self.db.disconnect()
            self.accept()
            
        except Exception as e:
            self.db.disconnect()
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить курьера: {e}")