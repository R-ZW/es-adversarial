ALTER TABLE sale_sessions
    ADD COLUMN nominal_tickets_enabled INTEGER NOT NULL DEFAULT 0
    CHECK (
        nominal_tickets_enabled IN (0, 1)
        AND (nominal_tickets_enabled = 0 OR holder_verification_required = 1)
    );

CREATE TABLE ticket_transfers (
    id TEXT PRIMARY KEY NOT NULL,
    ticket_id TEXT NOT NULL UNIQUE REFERENCES tickets (id),
    source_account_id TEXT NOT NULL REFERENCES accounts (id),
    destination_account_id TEXT NOT NULL REFERENCES accounts (id),
    face_value_cents INTEGER NOT NULL CHECK (face_value_cents >= 0),
    transferred_at TEXT NOT NULL,
    CHECK (source_account_id <> destination_account_id)
);

CREATE VIEW ticket_details AS
SELECT tickets.*, orders.account_id AS purchaser_id,
       orders.created_at AS ordered_at, orders.unit_price_cents AS face_value_cents,
       sale_sessions.event_id, sale_sessions.nominal_tickets_enabled AS is_nominal,
       (holders.holder_code IS NOT NULL) AS holder_verified,
       (ticket_transfers.id IS NOT NULL) AS already_transferred
FROM tickets
JOIN orders ON orders.id = tickets.order_id
JOIN sale_sessions ON sale_sessions.id = orders.sale_id
JOIN accounts AS holders ON holders.id = tickets.holder_account_id
LEFT JOIN ticket_transfers ON ticket_transfers.ticket_id = tickets.id;

CREATE VIEW ticket_transfer_history AS
SELECT ticket_transfers.*, sale_sessions.event_id
FROM ticket_transfers
JOIN tickets ON tickets.id = ticket_transfers.ticket_id
JOIN orders ON orders.id = tickets.order_id
JOIN sale_sessions ON sale_sessions.id = orders.sale_id;
