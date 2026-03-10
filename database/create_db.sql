-- Создание базы данных
CREATE DATABASE IF NOT EXISTS Deliv;
USE Deliv;

-- Таблица сотрудников
CREATE TABLE IF NOT EXISTS Employees (
    id_emp INT AUTO_INCREMENT PRIMARY KEY,
    firstname VARCHAR(45) NOT NULL,
    lastname VARCHAR(45) NOT NULL,
    fathersname VARCHAR(45),
    login VARCHAR(45) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    phone VARCHAR(15) UNIQUE NOT NULL,
    dateofbirth DATETIME NOT NULL,
    position VARCHAR(20) NOT NULL
);

-- Таблица администраторов
CREATE TABLE IF NOT EXISTS Admins (
    id_emp INT PRIMARY KEY,
    email VARCHAR(45) UNIQUE NOT NULL,
    FOREIGN KEY (id_emp) REFERENCES Employees(id_emp) ON DELETE CASCADE
);

-- Таблица менеджеров
CREATE TABLE IF NOT EXISTS Managers (
    id_emp INT PRIMARY KEY,
    FOREIGN KEY (id_emp) REFERENCES Employees(id_emp) ON DELETE CASCADE
);

-- Таблица курьеров (с chat_id)
CREATE TABLE IF NOT EXISTS Couriers (
    id_cour INT AUTO_INCREMENT PRIMARY KEY,
    tg_login VARCHAR(45) UNIQUE NOT NULL,
    work_status VARCHAR(15) DEFAULT 'свободен',
    firstname VARCHAR(45) NOT NULL,
    lastname VARCHAR(45) NOT NULL,
    fathersname VARCHAR(45),
    phone VARCHAR(15) UNIQUE NOT NULL,
    dateofbirth DATETIME NOT NULL,
    deliv_var VARCHAR(20),
    chat_id BIGINT  -- Добавлено поле для хранения Telegram chat_id
);

-- Таблица водительских прав
CREATE TABLE IF NOT EXISTS DrivingLicense (
    id_cour INT PRIMARY KEY,
    license_num INT UNIQUE NOT NULL,
    FOREIGN KEY (id_cour) REFERENCES Couriers(id_cour) ON DELETE CASCADE
);

-- Таблица заказов
CREATE TABLE IF NOT EXISTS Orders (
    id_ord INT AUTO_INCREMENT PRIMARY KEY,
    creation_date DATETIME NOT NULL,
    delivery_date DATETIME NOT NULL,
    firstname VARCHAR(45),
    lastname VARCHAR(45),
    fathersname VARCHAR(45),
    phone VARCHAR(15) NOT NULL,
    adress_from VARCHAR(45) NOT NULL,
    address_to VARCHAR(45) NOT NULL,
    status VARCHAR(15) DEFAULT 'создан',
    price DOUBLE DEFAULT 0
);

-- Таблица состава заказа
CREATE TABLE IF NOT EXISTS DeliveryList (
    id_ord INT,
    `index` INT,
    weight VARCHAR(45) NOT NULL,
    proportions VARCHAR(45) NOT NULL,
    price DOUBLE NOT NULL,
    name VARCHAR(45) NOT NULL,
    PRIMARY KEY (id_ord, `index`),
    FOREIGN KEY (id_ord) REFERENCES Orders(id_ord) ON DELETE CASCADE
);

-- Таблица ответственных менеджеров
CREATE TABLE IF NOT EXISTS RespManagers (
    id_emp INT,
    id_ord INT,
    PRIMARY KEY (id_emp, id_ord),
    FOREIGN KEY (id_emp) REFERENCES Managers(id_emp) ON DELETE CASCADE,
    FOREIGN KEY (id_ord) REFERENCES Orders(id_ord) ON DELETE CASCADE
);

-- Таблица ответственных курьеров
CREATE TABLE IF NOT EXISTS RespCouriers (
    id_cour INT,
    id_ord INT,
    PRIMARY KEY (id_cour, id_ord),
    FOREIGN KEY (id_cour) REFERENCES Couriers(id_cour) ON DELETE CASCADE,
    FOREIGN KEY (id_ord) REFERENCES Orders(id_ord) ON DELETE CASCADE
);


-- Проверка
SELECT 'База данных успешно создана!' as message;
SELECT CONCAT('Добавлено сотрудников: ', COUNT(*)) as info FROM Employees;
SELECT CONCAT('Добавлено курьеров: ', COUNT(*)) as info FROM Couriers;
SELECT 'Колонка chat_id добавлена' as info FROM Couriers LIMIT 1;