CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS components (
    id TEXT PRIMARY KEY,
    category TEXT NOT NULL,
    name TEXT NOT NULL,
    price INT NOT NULL CHECK(price > 0),
    description TEXT NOT NULL,
    embedding vector(1024),
    specs JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS orders(
    id uuid PRIMARY KEY,
    items JSONB NOT NULL,
    total_price INT NOT NULL CHECK(total_price > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);