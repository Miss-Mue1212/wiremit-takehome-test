-- Wiremit transfers service: database schema (PostgreSQL 16)
--
-- Money is stored as NUMERIC(12,2), never FLOAT, so cents are exact.
-- Times are stored as TIMESTAMPTZ (timestamp with time zone).


-- customers: the people who send money
CREATE TABLE customers (
    id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name    VARCHAR(100) NOT NULL CHECK (length(trim(full_name)) > 0),
    email        VARCHAR(255) NOT NULL UNIQUE CHECK (email LIKE '%_@_%'),
    phone        VARCHAR(20)  NOT NULL CHECK (phone ~ '^\+?[0-9]{7,15}$'),
    national_id  VARCHAR(30)  NOT NULL UNIQUE,   
    address      TEXT         NOT NULL,         
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- recipients: people a customer has saved; each belongs to ONE customer

CREATE TABLE recipients (
    id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id  BIGINT       NOT NULL REFERENCES customers (id),
    full_name    VARCHAR(100) NOT NULL CHECK (length(trim(full_name)) > 0),
    phone        VARCHAR(20)  NOT NULL CHECK (phone ~ '^\+?[0-9]{7,15}$'),
    address      TEXT,                           -- optional for recipients
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT now(),

    -- Lets transfers point at (recipient, customer) together; see below.
    UNIQUE (id, customer_id)
);

CREATE INDEX idx_recipients_customer ON recipients (customer_id);
    
-- transfers: one row per money transfer
CREATE TABLE transfers (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id   BIGINT        NOT NULL REFERENCES customers (id),
    recipient_id  BIGINT        NOT NULL,
    amount        NUMERIC(12,2) NOT NULL CHECK (amount BETWEEN 10 AND 1000),
    fee           NUMERIC(12,2) NOT NULL CHECK (fee >= 2),
    total         NUMERIC(12,2) NOT NULL,
    status        VARCHAR(10)   NOT NULL DEFAULT 'PENDING'
                  CHECK (status IN ('PENDING', 'PAID', 'FAILED', 'CANCELLED')),
    created_at    TIMESTAMPTZ   NOT NULL DEFAULT now(),

    -- The customer pays the amount plus the fee.
    CONSTRAINT total_is_amount_plus_fee CHECK (total = amount + fee),

    -- The database itself refuses a transfer to a recipient that belongs to a
    -- different customer, even if the API had a bug.
    CONSTRAINT recipient_belongs_to_customer
        FOREIGN KEY (recipient_id, customer_id)
        REFERENCES recipients (id, customer_id)
);

-- Speeds up "list a customer's transfers, newest first" (API + query b).
CREATE INDEX idx_transfers_customer_created ON transfers (customer_id, created_at DESC);

-- Speeds up "PENDING transfers older than 1 hour" (query a).
CREATE INDEX idx_transfers_status_created ON transfers (status, created_at);
