#!/usr/bin/env bash
set -euo pipefail

# Container names from docker-compose.yml
PG_CONTAINER=schemafusion-postgres
MONGO_CONTAINER=schemafusion-mongo

echo "Seeding Postgres customers table..."
docker exec -i "$PG_CONTAINER" psql -U "${POSTGRES_USER:-postgres}" -d "${POSTGRES_DB:-postgres}" <<'SQL'
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
  id SERIAL PRIMARY KEY,
  email TEXT NOT NULL,
  full_name TEXT NOT NULL,
  country TEXT,
  created_at TIMESTAMPTZ DEFAULT now()
);

INSERT INTO customers (email, full_name, country) VALUES
  ('alice@example.com',   'Alice Smith',   'US'),
  ('bob@example.com',     'Bob Johnson',  'UK'),
  ('carol@example.com',   'Carol Davis',  'PT'),
  ('david@example.com',   'David Wilson', 'DE'),
  ('eve@example.com',     'Eve Miller',   'US');
SQL

echo "Seeding Mongo customers collection..."
docker exec -i "$MONGO_CONTAINER" mongosh -u "${MONGO_USER:-trino}" -p "${MONGO_PASSWORD:-trino}" --authenticationDatabase admin <<'JS'
use testdb;
db.customers.deleteMany({});
db.customers.insertMany([
  { _id: 1, email: "alice@example.com", full_name: "Alice Smith",   country: "US",  segment: "enterprise" },
  { _id: 2, email: "bob@example.com",   full_name: "Bob Johnson",   country: "UK",  segment: "smb" },
  { _id: 3, email: "carol@example.com", full_name: "Carol Davis",   country: "PT",  segment: "smb" },
  { _id: 4, email: "zoe@example.com",   full_name: "Zoe Martin",    country: "FR",  segment: "prospect" }
]);
JS

echo "Done. In Trino you now have:"
echo "- postgres.public.customers"
echo "- mongo.testdb.customers"
