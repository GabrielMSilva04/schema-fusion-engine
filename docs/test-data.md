# Test Data Documentation

SchemaFusion includes a test data loader that populates multiple databases with sample datasets for testing schema matching, fusion views, and data federation features.

## Enabling Test Data

Set the `LOAD_TEST_DATA` environment variable to `true` in your `.env` file:

```bash
LOAD_TEST_DATA=true
```

Then start the services with the test-data profile:

```bash
docker compose --profile test-data up
```

Or run manually:

```bash
docker compose run test-data-loader
```

## Test Data Structure

The test data loader creates related datasets across different databases that are useful for testing various SchemaFusion features:

### PostgreSQL (Relational Database)

**Database**: `postgres`

#### `customers` Table
| Column | Type | Description |
|--------|------|-------------|
| id | SERIAL | Primary key |
| email | VARCHAR(255) | Unique email address |
| full_name | VARCHAR(255) | Customer full name |
| age | INTEGER | Customer age |
| country | VARCHAR(100) | Country of residence |
| signup_date | DATE | Registration date |
| is_premium | BOOLEAN | Premium account flag |

**Sample Data**: 5 customers (John Doe, Jane Smith, Bob Johnson, Alice Williams, Charlie Brown)

#### `orders` Table
| Column | Type | Description |
|--------|------|-------------|
| order_id | SERIAL | Primary key |
| customer_id | INTEGER | Foreign key to customers |
| order_date | TIMESTAMP | Order timestamp |
| total_amount | DECIMAL(10,2) | Order total |
| status | VARCHAR(50) | Order status |

**Sample Data**: 6 orders linked to customers

#### `products` Table
| Column | Type | Description |
|--------|------|-------------|
| product_id | SERIAL | Primary key |
| product_name | VARCHAR(255) | Product name |
| category | VARCHAR(100) | Product category |
| price | DECIMAL(10,2) | Product price |
| stock_quantity | INTEGER | Available stock |

**Sample Data**: 5 products (electronics, furniture, appliances)

---

### MySQL (Different Schema, Overlapping Data)

**Database**: `mysql`

#### `users` Table
| Column | Type | Description |
|--------|------|-------------|
| user_id | INT | Primary key |
| email_address | VARCHAR(255) | Unique email (note: different column name) |
| name | VARCHAR(255) | User name (note: different column name) |
| birth_year | INT | Birth year (note: different from age) |
| location | VARCHAR(100) | User location (note: different column name) |
| created_at | DATETIME | Account creation (note: different column name) |
| account_type | VARCHAR(50) | Account type (note: different from is_premium) |

**Sample Data**: 4 users, **2 overlap with PostgreSQL** (john.doe@email.com, jane.smith@email.com)

**Note**: This table demonstrates:
- Different column names for same semantic data
- Different data types (birth_year vs age)
- Useful for testing schema matching and column mapping

#### `transactions` Table
| Column | Type | Description |
|--------|------|-------------|
| transaction_id | INT | Primary key |
| user_id | INT | Foreign key to users |
| transaction_date | DATETIME | Transaction timestamp |
| amount | DECIMAL(10,2) | Transaction amount |
| payment_method | VARCHAR(50) | Payment method |

**Sample Data**: 4 transactions linked to users

---

### MongoDB (Document Database)

**Database**: `testdb`

#### `members` Collection
```json
{
  "_id": "user_001",
  "email": "john.doe@email.com",
  "profile": {
    "fullName": "John Doe",
    "age": 32,
    "country": "USA"
  },
  "preferences": {
    "newsletter": true,
    "notifications": true
  },
  "joinDate": ISODate("2023-01-15")
}
```

**Sample Data**: 3 members, **1 overlaps with PostgreSQL/MySQL** (john.doe@email.com)

**Note**: Demonstrates:
- Nested document structure
- Different field naming conventions (camelCase)
- Same user across all three databases

#### `events` Collection
```json
{
  "userId": "user_001",
  "eventType": "login",
  "timestamp": ISODate("..."),
  "metadata": {
    "ip": "192.168.1.1",
    "device": "desktop"
  }
}
```

**Sample Data**: 3 events (login, purchase) linked to members

---

## Use Cases for Test Data

### 1. Schema Matching
Test matching columns with different names:
- `customers.email` (PostgreSQL) ↔ `users.email_address` (MySQL) ↔ `members.email` (MongoDB)
- `customers.full_name` (PostgreSQL) ↔ `users.name` (MySQL) ↔ `members.profile.fullName` (MongoDB)
- `customers.country` (PostgreSQL) ↔ `users.location` (MySQL) ↔ `members.profile.country` (MongoDB)

### 2. Fusion Views (JOIN)
Create a global customer view joining PostgreSQL and MySQL:
```sql
-- Test 2-source fusion view
-- Join customers and users on email
-- john.doe@email.com and jane.smith@email.com exist in both
```

### 3. Fusion Views (UNION)
Create a unified user list combining all databases:
```sql
-- Test multi-source UNION
-- Combine PostgreSQL customers + MySQL users + MongoDB members
-- Deduplicate overlapping users
```

### 4. Type Coercion
Test automatic type conversion:
- `customers.age` (INT) ↔ `users.birth_year` (INT) - requires calculation
- Different date/timestamp formats across databases

### 5. Cross-Database Queries
Test federated queries:
```sql
-- Query across PostgreSQL orders and MySQL transactions
-- Join MongoDB events with relational data
```

### 6. Star Schema
Test dimensional modeling:
- Fact Table: `orders` + `transactions`
- Dimensions: `customers`/`users`, `products`, `members`

## Accessing Test Data

Once loaded, you can query the test data through Trino:

```sql
-- PostgreSQL
SELECT * FROM postgres.public.customers;

-- MySQL
SELECT * FROM mysql.mysql.users;

-- MongoDB
SELECT * FROM mongo.testdb.members;
```

## Overlapping Data Summary

| Email | PostgreSQL | MySQL | MongoDB |
|-------|------------|-------|---------|
| john.doe@email.com | ✓ | ✓ | ✓ |
| jane.smith@email.com | ✓ | ✓ | ✗ |

This overlap is intentional to test:
- Data deduplication
- Cross-database joins
- Global schema creation
- Multi-source fusion views
