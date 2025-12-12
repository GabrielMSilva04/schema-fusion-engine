#!/bin/bash
# Import CSV files from docker/trino/csv-data/ into PostgreSQL

set -e

echo "📥 Importing CSV files into PostgreSQL..."

# Copy CSV files into PostgreSQL container
echo "Copying CSV files..."
docker compose cp docker/trino/csv-data/customers.csv postgres:/tmp/customers.csv 2>/dev/null || true
docker compose cp docker/trino/csv-data/products.csv postgres:/tmp/products.csv 2>/dev/null || true
docker compose cp docker/trino/csv-data/sales.csv postgres:/tmp/sales.csv 2>/dev/null || true

# Import customers.csv
echo "Importing customers.csv..."
docker compose exec -T postgres psql -U postgres -d postgres <<EOF
DROP TABLE IF EXISTS customers CASCADE;
CREATE TABLE customers (
    customer_id INTEGER,
    customer_name VARCHAR(255),
    email VARCHAR(255),
    city VARCHAR(100),
    country VARCHAR(100)
);
COPY customers FROM '/tmp/customers.csv' WITH CSV HEADER;
SELECT COUNT(*) as customer_count FROM customers;
EOF

# Import products.csv
echo "Importing products.csv..."
docker compose exec -T postgres psql -U postgres -d postgres <<EOF
DROP TABLE IF EXISTS products CASCADE;
CREATE TABLE products (
    product_id INTEGER,
    product_name VARCHAR(255),
    category VARCHAR(100),
    price DECIMAL(10,2),
    stock_quantity INTEGER
);
COPY products FROM '/tmp/products.csv' WITH CSV HEADER;
SELECT COUNT(*) as product_count FROM products;
EOF

# Import sales.csv
echo "Importing sales.csv..."
docker compose exec -T postgres psql -U postgres -d postgres <<EOF
DROP TABLE IF EXISTS sales CASCADE;
CREATE TABLE sales (
    sale_id INTEGER,
    customer_id INTEGER,
    product_id INTEGER,
    quantity INTEGER,
    sale_date DATE,
    amount DECIMAL(10,2)
);
COPY sales FROM '/tmp/sales.csv' WITH CSV HEADER;
SELECT COUNT(*) as sale_count FROM sales;
EOF

echo ""
echo "✅ CSV files imported successfully!"
echo ""
echo "Query via Trino:"
echo "  docker compose exec trino trino --execute \"SELECT * FROM postgres.public.customers\""
echo ""
echo "Or via API:"
echo "  curl -X POST http://localhost:8000/query -H 'Content-Type: application/json' -d '{\"query\": \"SELECT * FROM postgres.public.customers\"}'"
