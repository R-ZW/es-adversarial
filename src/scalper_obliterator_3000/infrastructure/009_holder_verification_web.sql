ALTER TABLE orders
    ADD COLUMN verification_method TEXT NOT NULL DEFAULT 'synthetic'
    CHECK (verification_method IN ('synthetic', 'administrative'));

CREATE TABLE holder_verification_key (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    secret BLOB NOT NULL CHECK (length(secret) = 32)
);

CREATE TABLE holder_verification_decisions (
    order_id TEXT PRIMARY KEY NOT NULL REFERENCES orders (id),
    administrator_id TEXT NOT NULL REFERENCES accounts (id),
    verified INTEGER NOT NULL CHECK (verified IN (0, 1)),
    decided_at TEXT NOT NULL
);

CREATE TABLE web_demo_clock (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    instant TEXT NOT NULL
);
