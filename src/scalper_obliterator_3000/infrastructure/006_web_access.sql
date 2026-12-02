CREATE TABLE web_credentials (
    account_id TEXT PRIMARY KEY NOT NULL REFERENCES accounts (id),
    role TEXT NOT NULL CHECK (role IN ('buyer', 'admin')),
    password_hash TEXT NOT NULL
);

CREATE TABLE web_sessions (
    token_hash TEXT PRIMARY KEY NOT NULL,
    csrf_token TEXT NOT NULL,
    expires_at INTEGER NOT NULL,
    role TEXT CHECK (role IN ('buyer', 'admin')),
    account_id TEXT REFERENCES accounts (id),
    CHECK (CASE role
        WHEN 'buyer' THEN account_id IS NOT NULL
        WHEN 'admin' THEN 1
        ELSE account_id IS NULL
    END)
);

CREATE INDEX web_sessions_by_expiration ON web_sessions (expires_at);
