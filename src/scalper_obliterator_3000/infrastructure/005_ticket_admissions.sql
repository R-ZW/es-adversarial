CREATE TABLE admission_signing_key (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    secret BLOB NOT NULL CHECK (length(secret) = 32)
);

CREATE TABLE ticket_admissions (
    ticket_id TEXT PRIMARY KEY NOT NULL REFERENCES tickets (id),
    holder_account_id TEXT NOT NULL REFERENCES accounts (id),
    admitted_at TEXT NOT NULL
);
