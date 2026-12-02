CREATE TABLE web_order_drafts (
    id TEXT PRIMARY KEY NOT NULL,
    account_id TEXT NOT NULL REFERENCES accounts (id),
    sale_id TEXT NOT NULL REFERENCES sale_sessions (id),
    quantity INTEGER NOT NULL CHECK (quantity > 0)
);
