from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QFormLayout,
                             QLineEdit, QDialogButtonBox, QMessageBox)

class DeliveryListDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.item_data = {}
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle("Добавление товара")
        self.setMinimumSize(300, 200)
        
        layout = QVBoxLayout(self)
        
        # Форма
        form_layout = QFormLayout()
        
        self.name = QLineEdit()
        self.name.setPlaceholderText("Например: Телевизор")
        
        self.weight = QLineEdit()
        self.weight.setPlaceholderText("Вес в кг")
        
        self.proportions = QLineEdit()
        self.proportions.setPlaceholderText("ДхШхВ в см")
        
        self.price = QLineEdit()
        self.price.setPlaceholderText("Цена в рублях")
        
        form_layout.addRow("Название:", self.name)
        form_layout.addRow("Вес (кг):", self.weight)
        form_layout.addRow("Габариты (см):", self.proportions)
        form_layout.addRow("Цена (₽):", self.price)
        
        layout.addLayout(form_layout)
        
        # Кнопки
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | 
            QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self.validate_and_accept)
        button_box.rejected.connect(self.reject)
        
        layout.addWidget(button_box)
    
    def validate_and_accept(self):
        """Проверка данных"""
        if not self.name.text():
            QMessageBox.warning(self, "Ошибка", "Введите название товара")
            return
        
        if not self.weight.text():
            QMessageBox.warning(self, "Ошибка", "Введите вес товара")
            return
        
        if not self.proportions.text():
            QMessageBox.warning(self, "Ошибка", "Введите габариты товара")
            return
        
        if not self.price.text():
            QMessageBox.warning(self, "Ошибка", "Введите цену товара")
            return
        
        try:
            float(self.weight.text())
            float(self.price.text())
        except ValueError:
            QMessageBox.warning(self, "Ошибка", "Вес и цена должны быть числами")
            return
        
        self.item_data = {
            'name': self.name.text(),
            'weight': self.weight.text(),
            'proportions': self.proportions.text(),
            'price': float(self.price.text())
        }
        
        self.accept()
    
    def get_data(self):
        """Получение данных"""
        return self.item_data