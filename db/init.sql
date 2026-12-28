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