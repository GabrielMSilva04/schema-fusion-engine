-- MySQL Demo Data for SchemaFusion Engine
-- Creates comprehensive e-commerce demo data

CREATE DATABASE IF NOT EXISTS testdb;
USE testdb;

-- Customers table
CREATE TABLE IF NOT EXISTS customers (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    country VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Products table
CREATE TABLE IF NOT EXISTS products (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(200) NOT NULL,
    category VARCHAR(50),
    price DECIMAL(10, 2) NOT NULL,
    stock INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Orders table
CREATE TABLE IF NOT EXISTS orders (
    id INT PRIMARY KEY AUTO_INCREMENT,
    customer_id INT NOT NULL,
    order_date DATE NOT NULL,
    total_amount DECIMAL(10, 2) NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',
    FOREIGN KEY (customer_id) REFERENCES customers(id)
);

-- Order Items table
CREATE TABLE IF NOT EXISTS order_items (
    id INT PRIMARY KEY AUTO_INCREMENT,
    order_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity INT NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);

-- Insert Customers
INSERT INTO customers (name, email, country) VALUES
('Alice Johnson', 'alice.j@example.com', 'USA'),
('Bob Smith', 'bob.smith@example.com', 'Canada'),
('Carol Williams', 'carol.w@example.com', 'UK'),
('David Brown', 'david.b@example.com', 'Australia'),
('Emma Davis', 'emma.d@example.com', 'USA'),
('Frank Miller', 'frank.m@example.com', 'Germany'),
('Grace Wilson', 'grace.w@example.com', 'France'),
('Henry Moore', 'henry.m@example.com', 'USA'),
('Iris Taylor', 'iris.t@example.com', 'Canada'),
('Jack Anderson', 'jack.a@example.com', 'UK'),
('Kate Thomas', 'kate.t@example.com', 'USA'),
('Leo Jackson', 'leo.j@example.com', 'Australia'),
('Maria White', 'maria.w@example.com', 'Spain'),
('Nathan Harris', 'nathan.h@example.com', 'USA'),
('Olivia Martin', 'olivia.m@example.com', 'Canada'),
('Paul Thompson', 'paul.t@example.com', 'UK'),
('Quinn Garcia', 'quinn.g@example.com', 'USA'),
('Rachel Martinez', 'rachel.m@example.com', 'Mexico'),
('Sam Robinson', 'sam.r@example.com', 'USA'),
('Tina Clark', 'tina.c@example.com', 'Canada');

-- Insert Products
INSERT INTO products (name, category, price, stock) VALUES
('Laptop Pro 15', 'Electronics', 1299.99, 50),
('Wireless Mouse', 'Electronics', 29.99, 200),
('USB-C Cable', 'Electronics', 12.99, 500),
('Desk Lamp', 'Office', 45.99, 100),
('Office Chair', 'Office', 299.99, 30),
('Standing Desk', 'Office', 599.99, 20),
('Notebook Set', 'Office', 15.99, 300),
('Coffee Mug', 'Kitchen', 9.99, 150),
('Water Bottle', 'Kitchen', 19.99, 200),
('Backpack', 'Accessories', 79.99, 80),
('Phone Case', 'Electronics', 24.99, 250),
('Headphones', 'Electronics', 89.99, 120),
('Keyboard', 'Electronics', 79.99, 90),
('Monitor 27"', 'Electronics', 399.99, 40),
('Webcam HD', 'Electronics', 69.99, 60),
('Microphone', 'Electronics', 129.99, 45),
('Desk Organizer', 'Office', 34.99, 110),
('Pen Set', 'Office', 12.99, 400),
('Planner 2024', 'Office', 19.99, 150),
('Mouse Pad', 'Electronics', 14.99, 300),
('Laptop Stand', 'Office', 49.99, 85),
('Cable Management', 'Office', 22.99, 180),
('USB Hub', 'Electronics', 39.99, 140),
('Phone Charger', 'Electronics', 19.99, 350),
('Power Bank', 'Electronics', 59.99, 100),
('Tablet 10"', 'Electronics', 449.99, 35),
('Smart Watch', 'Electronics', 299.99, 55),
('Fitness Band', 'Electronics', 99.99, 120),
('Portable Speaker', 'Electronics', 79.99, 90),
('Travel Adapter', 'Electronics', 24.99, 200);

-- Insert Orders
INSERT INTO orders (customer_id, order_date, total_amount, status) VALUES
(1, '2024-12-01', 1329.98, 'delivered'),
(2, '2024-12-02', 399.99, 'delivered'),
(3, '2024-12-02', 104.97, 'delivered'),
(4, '2024-12-03', 679.98, 'shipped'),
(5, '2024-12-03', 299.99, 'delivered'),
(1, '2024-12-04', 159.98, 'delivered'),
(6, '2024-12-05', 1899.97, 'pending'),
(7, '2024-12-05', 89.99, 'delivered'),
(8, '2024-12-06', 549.98, 'shipped'),
(9, '2024-12-06', 129.99, 'delivered'),
(10, '2024-12-07', 79.99, 'delivered'),
(11, '2024-12-08', 1699.98, 'shipped'),
(12, '2024-12-08', 299.99, 'pending'),
(13, '2024-12-09', 154.97, 'delivered'),
(14, '2024-12-10', 899.98, 'delivered'),
(15, '2024-12-10', 49.99, 'shipped'),
(3, '2024-12-11', 399.99, 'delivered'),
(16, '2024-12-11', 219.98, 'delivered'),
(17, '2024-12-12', 599.99, 'pending'),
(18, '2024-12-12', 89.99, 'delivered'),
(19, '2024-12-13', 1549.97, 'shipped'),
(20, '2024-12-13', 299.99, 'delivered'),
(5, '2024-12-14', 179.98, 'delivered'),
(2, '2024-12-14', 69.99, 'delivered'),
(7, '2024-12-15', 449.99, 'pending');

-- Insert Order Items
INSERT INTO order_items (order_id, product_id, quantity, price) VALUES
(1, 1, 1, 1299.99), (1, 2, 1, 29.99),
(2, 14, 1, 399.99),
(3, 12, 1, 89.99), (3, 3, 1, 12.99), (3, 20, 1, 14.99),
(4, 6, 1, 599.99), (4, 10, 1, 79.99),
(5, 5, 1, 299.99),
(6, 15, 1, 69.99), (6, 16, 1, 129.99),
(7, 1, 1, 1299.99), (7, 6, 1, 599.99),
(8, 12, 1, 89.99),
(9, 21, 1, 49.99), (9, 5, 1, 299.99), (9, 13, 1, 79.99), (9, 23, 1, 39.99), (9, 24, 2, 39.98),
(10, 16, 1, 129.99),
(11, 10, 1, 79.99),
(12, 1, 1, 1299.99), (12, 14, 1, 399.99),
(13, 27, 1, 299.99),
(14, 12, 1, 89.99), (14, 2, 1, 29.99), (14, 18, 1, 12.99), (14, 3, 1, 12.99), (14, 8, 1, 9.99),
(15, 1, 1, 1299.99), (15, 14, 1, 399.99),
(16, 21, 1, 49.99),
(17, 14, 1, 399.99),
(18, 29, 1, 79.99), (18, 2, 1, 29.99), (18, 22, 1, 22.99), (18, 17, 2, 69.98), (18, 9, 1, 19.99),
(19, 6, 1, 599.99),
(20, 12, 1, 89.99),
(21, 1, 1, 1299.99), (21, 13, 1, 79.99), (21, 7, 2, 31.98), (21, 18, 3, 38.97), (21, 25, 2, 119.98),
(22, 27, 1, 299.99),
(23, 15, 1, 69.99), (23, 29, 1, 79.99), (23, 2, 1, 29.99),
(24, 15, 1, 69.99),
(25, 26, 1, 449.99);

-- Legacy tables for backward compatibility (if they exist from browser testing)
CREATE TABLE IF NOT EXISTS users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL,
    email VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS transactions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT,
    amount DECIMAL(10, 2),
    transaction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
