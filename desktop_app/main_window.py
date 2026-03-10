from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QPushButton, QLabel, QStackedWidget, QFrame)
from PyQt6.QtCore import Qt

class MainWindow(QMainWindow):
    def __init__(self, user, db):
        super().__init__()
        self.user = user
        self.db = db
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle(f"Служба доставки - {self.user['position']}")
        self.setMinimumSize(1200, 700)
        
        # Центральный виджет
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Главный макет
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        
        # Верхняя панель навигации
        nav_frame = QFrame()
        nav_frame.setFrameShape(QFrame.Shape.Box)
        nav_frame.setFixedHeight(50)
        nav_layout = QHBoxLayout(nav_frame)
        nav_layout.setContentsMargins(10, 5, 10, 5)
        
        # Кнопки навигации
        self.orders_btn = QPushButton("Заказы")
        self.orders_btn.setFixedSize(100, 30)
        self.orders_btn.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(0))
        
        self.employees_btn = QPushButton("Сотрудники")
        self.employees_btn.setFixedSize(100, 30)
        self.employees_btn.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(1))
        
        self.couriers_btn = QPushButton("Курьеры")
        self.couriers_btn.setFixedSize(100, 30)
        self.couriers_btn.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(2))
        
        # Информация о пользователе
        user_info = QLabel(f"{self.user['lastname']} {self.user['firstname']}")
        user_info.setStyleSheet("font-weight: bold;")
        
        # Кнопка выхода
        logout_btn = QPushButton("Выход")
        logout_btn.setFixedSize(80, 30)
        logout_btn.clicked.connect(self.logout)
        
        nav_layout.addWidget(self.orders_btn)
        nav_layout.addWidget(self.employees_btn)
        nav_layout.addWidget(self.couriers_btn)
        nav_layout.addStretch()
        nav_layout.addWidget(user_info)
        nav_layout.addWidget(logout_btn)
        
        # Стек виджетов
        self.stacked_widget = QStackedWidget()
        
        # Импорт окон
        from desktop_app.orders_window import OrdersWindow
        from desktop_app.employees_window import EmployeesWindow
        from desktop_app.couriers_window import CouriersWindow
        
        # Добавление окон в стек
        self.stacked_widget.addWidget(OrdersWindow(self.user, self.db))
        
        # Проверка прав для просмотра сотрудников
        if self.user['position'] == 'Администратор':
            self.stacked_widget.addWidget(EmployeesWindow(self.user, self.db))
        else:
            # Для менеджера показываем заглушку
            from desktop_app.employees_window import NoAccessWindow
            self.stacked_widget.addWidget(NoAccessWindow())
        
        self.stacked_widget.addWidget(CouriersWindow(self.user, self.db))
        
        # Добавление элементов в главный макет
        main_layout.addWidget(nav_frame)
        main_layout.addWidget(self.stacked_widget)
    
    def logout(self):
        from desktop_app.auth_window import AuthWindow
        self.auth_window = AuthWindow()
        self.auth_window.show()
        self.close()