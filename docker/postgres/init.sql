-- PostgreSQL Demo Data for SchemaFusion Engine
-- Creates similar structure with variations for schema matching demo

-- Customers table (with slight variations for matching demo)
CREATE TABLE IF NOT EXISTS customers (
    id SERIAL PRIMARY KEY,
    customer_name VARCHAR(100) NOT NULL,
    email_address VARCHAR(100) NOT NULL UNIQUE,
    country_code VARCHAR(50),
    registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Products table
CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    product_name VARCHAR(200) NOT NULL,
    product_category VARCHAR(50),
    unit_price DECIMAL(10, 2) NOT NULL,
    inventory_count INT DEFAULT 0,
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Orders table
CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    customer_id INT NOT NULL,
    order_timestamp DATE NOT NULL,
    total DECIMAL(10, 2) NOT NULL,
    order_status VARCHAR(20) DEFAULT 'pending',
    FOREIGN KEY (customer_id) REFERENCES customers(id)
);

-- Order Items table
CREATE TABLE IF NOT EXISTS order_items (
    id SERIAL PRIMARY KEY,
    order_id INT NOT NULL,
    product_id INT NOT NULL,
    qty INT NOT NULL,
    unit_price DECIMAL(10, 2) NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);

-- Insert Customers (overlapping but different from MySQL)
INSERT INTO customers (customer_name, email_address, country_code) VALUES
('Alice Johnson', 'alice.johnson@example.com', 'US'),
('Bob Smith', 'bob.s@example.com', 'CA'),
('Daniel Lee', 'daniel.lee@example.com', 'UK'),
('Emily Chen', 'emily.ch@example.com', 'AU'),
('Frank Zhang', 'frank.z@example.com', 'DE'),
('Grace Wang', 'grace.wang@example.com', 'FR'),
('Hannah Kim', 'hannah.k@example.com', 'US'),
('Ivan Petrov', 'ivan.p@example.com', 'CA'),
('Julia Santos', 'julia.s@example.com', 'UK'),
('Kevin O''Brien', 'kevin.o@example.com', 'US'),
('Laura Gonzalez', 'laura.g@example.com', 'AU'),
('Michael Park', 'michael.p@example.com', 'ES'),
('Nina Patel', 'nina.patel@example.com', 'US'),
('Oscar Lopez', 'oscar.l@example.com', 'MX'),
('Patricia Silva', 'patricia.s@example.com', 'BR');

-- Insert Products (partially overlapping with MySQL)
INSERT INTO products (product_name, product_category, unit_price, inventory_count) VALUES
('Laptop Pro 15', 'Electronics', 1299.99, 45),
('Wireless Keyboard', 'Electronics', 59.99, 150),
('USB-C Hub', 'Electronics', 49.99, 180),
('LED Desk Lamp', 'Office', 39.99, 120),
('Ergonomic Chair', 'Office', 349.99, 25),
('Adjustable Desk', 'Office', 549.99, 18),
('Journal Set', 'Office', 18.99, 250),
('Travel Mug', 'Kitchen', 14.99, 180),
('Insulated Bottle', 'Kitchen', 24.99, 220),
('Laptop Bag', 'Accessories', 89.99, 70),
('Smartphone Case', 'Electronics', 19.99, 300),
('Noise-Canceling Headphones', 'Electronics', 149.99, 95),
('Mechanical Keyboard', 'Electronics', 119.99, 75),
('4K Monitor 27"', 'Electronics', 449.99, 35),
('HD Webcam', 'Electronics', 79.99, 55),
('Studio Microphone', 'Electronics', 159.99, 40),
('Desk Drawer Organizer', 'Office', 29.99, 130),
('Fountain Pen', 'Office', 24.99, 200),
('Weekly Planner', 'Office', 22.99, 170),
('RGB Mouse Pad', 'Electronics', 34.99, 250),
('Vertical Laptop Stand', 'Office', 54.99, 90),
('Cable Organizer Box', 'Office', 19.99, 200),
('10-Port USB Hub', 'Electronics', 59.99, 110),
('Fast Phone Charger', 'Electronics', 24.99, 400),
('20000mAh Power Bank', 'Electronics', 69.99, 85);

-- Insert Orders (different from MySQL)
INSERT INTO orders (customer_id, order_timestamp, total, order_status) VALUES
(1, '2024-12-05', 1349.98, 'delivered'),
(2, '2024-12-06', 549.99, 'shipped'),
(3, '2024-12-06', 179.98, 'delivered'),
(4, '2024-12-07', 349.99, 'delivered'),
(5, '2024-12-08', 1699.98, 'pending'),
(6, '2024-12-08', 149.99, 'delivered'),
(7, '2024-12-09', 89.99, 'shipped'),
(8, '2024-12-10', 224.98, 'delivered'),
(9, '2024-12-10', 449.99, 'delivered'),
(10, '2024-12-11', 119.99, 'shipped'),
(1, '2024-12-12', 549.99, 'delivered'),
(11, '2024-12-13', 69.99, 'pending'),
(12, '2024-12-13', 299.97, 'delivered'),
(13, '2024-12-14', 1299.99, 'shipped'),
(14, '2024-12-15', 159.99, 'delivered');

-- Insert Order Items
INSERT INTO order_items (order_id, product_id, qty, unit_price) VALUES
(1, 1, 1, 1299.99), (1, 18, 2, 49.98),
(2, 6, 1, 549.99),
(3, 12, 1, 149.99), (3, 8, 2, 29.98),
(4, 5, 1, 349.99),
(5, 1, 1, 1299.99), (5, 14, 1, 449.99),
(6, 12, 1, 149.99),
(7, 10, 1, 89.99),
(8, 16, 1, 159.99), (8, 19, 1, 22.99), (8, 3, 1, 49.99),
(9, 14, 1, 449.99),
(10, 13, 1, 119.99),
(11, 6, 1, 549.99),
(12, 25, 1, 69.99),
(13, 11, 3, 59.97), (13, 2, 1, 59.99), (13, 20, 2, 69.98), (13, 21, 2, 109.98),
(14, 1, 1, 1299.99),
(15, 16, 1, 159.99);
