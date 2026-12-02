ALTER TABLE sale_sessions
    ADD COLUMN network_review_enabled INTEGER NOT NULL DEFAULT 0
    CHECK (network_review_enabled IN (0, 1));

CREATE TABLE orders_v2 (
    id TEXT PRIMARY KEY NOT NULL,
    account_id TEXT NOT NULL REFERENCES accounts (id),
    sale_id TEXT NOT NULL REFERENCES sale_sessions (id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_cents INTEGER NOT NULL CHECK (unit_price_cents >= 0),
    status TEXT NOT NULL CHECK (
        status IN ('confirmed', 'refused', 'in_review')
    ),
    refusal_reason TEXT CHECK (
        refusal_reason IN ('account_limit', 'insufficient_stock',
                           'review_rejected')
    ),
    created_at TEXT NOT NULL,
    network_label TEXT,
    network_review_enabled INTEGER NOT NULL DEFAULT 0 CHECK (
        network_review_enabled IN (0, 1)
    ),
    CHECK (
        (status IN ('confirmed', 'in_review') AND refusal_reason IS NULL)
        OR (status = 'refused' AND refusal_reason IS NOT NULL)
    )
);

INSERT INTO orders_v2 (
    id, account_id, sale_id, quantity, unit_price_cents, status,
    refusal_reason, created_at
)
SELECT id, account_id, sale_id, quantity, unit_price_cents, status,
       refusal_reason, created_at
FROM orders;

DROP TABLE orders;
ALTER TABLE orders_v2 RENAME TO orders;

CREATE INDEX orders_by_account_and_sale
    ON orders (account_id, sale_id, status);
CREATE INDEX orders_by_sale_and_network
    ON orders (sale_id, network_label, created_at);

CREATE TABLE order_reviews (
    order_id TEXT PRIMARY KEY NOT NULL REFERENCES orders (id),
    matching_order_id TEXT NOT NULL REFERENCES orders (id),
    appeal_text TEXT,
    appealed_at TEXT,
    decision TEXT CHECK (decision IN ('approve', 'reject')),
    decision_note TEXT,
    decided_at TEXT,
    CHECK ((appeal_text IS NULL) = (appealed_at IS NULL)),
    CHECK ((decision IS NULL) = (decision_note IS NULL)),
    CHECK ((decision IS NULL) = (decided_at IS NULL))
);
