CREATE TABLE web_transfer_drafts (
    id TEXT PRIMARY KEY NOT NULL,
    ticket_id TEXT NOT NULL REFERENCES tickets (id),
    source_account_id TEXT NOT NULL REFERENCES accounts (id),
    destination_account_id TEXT NOT NULL REFERENCES accounts (id),
    CHECK (source_account_id <> destination_account_id)
);
