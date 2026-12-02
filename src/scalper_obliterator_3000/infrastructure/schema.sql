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
