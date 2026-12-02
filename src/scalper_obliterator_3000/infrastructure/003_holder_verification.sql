ALTER TABLE accounts ADD COLUMN holder_code TEXT;
CREATE INDEX accounts_by_holder ON accounts (holder_code);

ALTER TABLE sale_sessions
    ADD COLUMN holder_verification_required INTEGER NOT NULL DEFAULT 0
    CHECK (holder_verification_required IN (0, 1));

CREATE TABLE orders_v3 (
    id TEXT PRIMARY KEY NOT NULL,
    account_id TEXT NOT NULL REFERENCES accounts (id),
    sale_id TEXT NOT NULL REFERENCES sale_sessions (id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_cents INTEGER NOT NULL CHECK (unit_price_cents >= 0),
    status TEXT NOT NULL CHECK (
        status IN ('confirmed', 'refused', 'in_review', 'awaiting_verification')
    ),
    refusal_reason TEXT CHECK (
        refusal_reason IN ('account_limit', 'insufficient_stock',
                           'review_rejected', 'holder_limit',
                           'verification_failed', 'reservation_expired')
    ),
    created_at TEXT NOT NULL,
    network_label TEXT,
    network_review_enabled INTEGER NOT NULL DEFAULT 0 CHECK (
        network_review_enabled IN (0, 1)
    ),
    holder_verification_required INTEGER NOT NULL DEFAULT 0 CHECK (
        holder_verification_required IN (0, 1)
    ),
    reservation_expires_at TEXT,
    CHECK ((status = 'refused') = (refusal_reason IS NOT NULL)),
    CHECK (status <> 'awaiting_verification'
           OR reservation_expires_at IS NOT NULL),
    CHECK (reservation_expires_at IS NULL OR holder_verification_required = 1)
);

INSERT INTO orders_v3 (
    id, account_id, sale_id, quantity, unit_price_cents, status,
    refusal_reason, created_at, network_label, network_review_enabled
)
SELECT id, account_id, sale_id, quantity, unit_price_cents, status,
       refusal_reason, created_at, network_label, network_review_enabled
FROM orders;

DROP TABLE orders;
ALTER TABLE orders_v3 RENAME TO orders;

CREATE INDEX orders_by_account_and_sale
    ON orders (account_id, sale_id, status);
CREATE INDEX orders_by_sale_and_network
    ON orders (sale_id, network_label, created_at);
CREATE INDEX orders_by_reservation_expiry
    ON orders (reservation_expires_at) WHERE status = 'awaiting_verification';
CREATE INDEX orders_by_sale_verification
    ON orders (sale_id) WHERE reservation_expires_at IS NOT NULL;

CREATE VIEW sale_balances AS
SELECT sale_sessions.*,
       COALESCE(verification.reserved_quantity, 0) AS reserved_quantity,
       COALESCE(verification.verification_count, 0) AS verification_count
FROM sale_sessions
LEFT JOIN (
    SELECT sale_id, COUNT(*) AS verification_count,
           SUM(CASE WHEN status = 'awaiting_verification'
                    THEN quantity ELSE 0 END) AS reserved_quantity
    FROM orders
    WHERE reservation_expires_at IS NOT NULL
    GROUP BY sale_id
) AS verification ON verification.sale_id = sale_sessions.id;
