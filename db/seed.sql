-- Sample data. Every name, phone number, ID number and address is FAKE.
--
-- Dates are relative to now() so the queries always have something to show:
-- some PENDING transfers are older than 1 hour and some are newer, some
-- transfers are this month and some are last month, and one customer
-- (Farai Chikwanha) has never sent a transfer.
--
-- On a fresh database the IDs come out as 1, 2, 3... in insert order.

INSERT INTO customers (full_name, email, phone, national_id, address) VALUES
    ('Tendai Moyo',     'tendai.moyo@example.com',     '+263770000001', '00-000001-A-00', '1 Sample Road, Harare'),
    ('Chipo Dube',      'chipo.dube@example.com',      '+263770000002', '00-000002-B-00', '2 Example Avenue, Bulawayo'),
    ('Tatenda Sibanda', 'tatenda.sibanda@example.com', '+263770000003', '00-000003-C-00', '3 Test Street, Mutare'),
    ('Farai Chikwanha', 'farai.chikwanha@example.com', '+263770000004', '00-000004-D-00', '4 Demo Close, Gweru');

INSERT INTO recipients (customer_id, full_name, phone, address) VALUES
    (1, 'Rudo Ncube',     '+263780000001', '10 Fake Lane, Harare'),   -- id 1, Tendai's
    (1, 'Kuda Mlambo',    '+263780000002', NULL),                     -- id 2, Tendai's
    (2, 'Nyasha Phiri',   '+263780000003', '12 Pretend Road, Masvingo'), -- id 3, Chipo's
    (3, 'Tapiwa Banda',   '+263780000004', NULL),                     -- id 4, Tatenda's
    (3, 'Ruvimbo Zulu',   '+263780000005', '14 Mock Drive, Kwekwe');  -- id 5, Tatenda's

-- fee = 3% of amount, minimum 2.00, rounded to cents; total = amount + fee
INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status, created_at) VALUES
    (1, 1,  100.00,  3.00,  103.00, 'PENDING',   now() - interval '3 hours'),    -- pending, old
    (1, 2,   50.00,  2.00,   52.00, 'PENDING',   now() - interval '10 minutes'), -- pending, new
    (1, 1,  250.00,  7.50,  257.50, 'PAID',      now() - interval '2 hours'),
    (1, 2, 1000.00, 30.00, 1030.00, 'PAID',      now() - interval '40 days'),    -- last month
    (2, 3,   75.00,  2.25,   77.25, 'PENDING',   now() - interval '5 hours'),    -- pending, old
    (2, 3,   20.00,  2.00,   22.00, 'FAILED',    now() - interval '90 minutes'),
    (2, 3,  500.00, 15.00,  515.00, 'PAID',      now() - interval '30 minutes'),
    (3, 4,   66.67,  2.00,   68.67, 'CANCELLED', now() - interval '4 hours'),
    (3, 5,  150.00,  4.50,  154.50, 'PAID',      now() - interval '45 minutes'),
    (3, 4,  300.00,  9.00,  309.00, 'PENDING',   now() - interval '20 minutes'), -- pending, new
    (3, 5,   10.00,  2.00,   12.00, 'PAID',      now() - interval '35 days'),    -- last month
    (2, 3,  820.00, 24.60,  844.60, 'PENDING',   now() - interval '26 hours');   -- pending, old
