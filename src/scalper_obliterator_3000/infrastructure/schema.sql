CREATE TABLE IF NOT EXISTS events (
    id TEXT PRIMARY KEY NOT NULL,
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    starts_at TEXT NOT NULL,
    price_cents INTEGER NOT NULL CHECK (price_cents >= 0),
    capacity INTEGER NOT NULL CHECK (capacity > 0),
    account_limit INTEGER NOT NULL CHECK (account_limit > 0)
);

CREATE TABLE IF NOT EXISTS sale_sessions (
    id TEXT PRIMARY KEY NOT NULL,
    event_id TEXT NOT NULL REFERENCES events (id),
    initial_capacity INTEGER NOT NULL CHECK (initial_capacity > 0),
    available_quantity INTEGER NOT NULL
        CHECK (available_quantity BETWEEN 0 AND initial_capacity),
    account_limit INTEGER NOT NULL CHECK (account_limit > 0)
);

CREATE UNIQUE INDEX IF NOT EXISTS one_manual_sale_per_event
    ON sale_sessions (event_id);

CREATE TABLE IF NOT EXISTS accounts (
    id TEXT PRIMARY KEY NOT NULL,
    display_name TEXT NOT NULL CHECK (length(trim(display_name)) > 0),
    username TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY NOT NULL,
    account_id TEXT NOT NULL REFERENCES accounts (id),
    sale_id TEXT NOT NULL REFERENCES sale_sessions (id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_cents INTEGER NOT NULL CHECK (unit_price_cents >= 0),
    status TEXT NOT NULL CHECK (status IN ('confirmed', 'refused')),
    refusal_reason TEXT CHECK (
        refusal_reason IN ('account_limit', 'insufficient_stock')
    ),
    created_at TEXT NOT NULL,
    CHECK (
        (status = 'confirmed' AND refusal_reason IS NULL)
        OR (status = 'refused' AND refusal_reason IS NOT NULL)
    )
);

CREATE INDEX IF NOT EXISTS orders_by_account_and_sale
    ON orders (account_id, sale_id, status);

CREATE TABLE IF NOT EXISTS tickets (
    id TEXT PRIMARY KEY NOT NULL,
    order_id TEXT NOT NULL REFERENCES orders (id),
    holder_account_id TEXT NOT NULL REFERENCES accounts (id),
    unit_number INTEGER NOT NULL CHECK (unit_number > 0),
    UNIQUE (order_id, unit_number)
);

CREATE INDEX IF NOT EXISTS tickets_by_holder ON tickets (holder_account_id);
