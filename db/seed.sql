-- Made-up sample data. Run once, after schema.sql.

INSERT INTO customers (full_name, email) VALUES
    ('Tariro Moyo',     'tariro@example.com'),   -- id 1
    ('Kudzai Ncube',    'kudzai@example.com'),   -- id 2
    ('Rudo Chikafu',    'rudo@example.com'),     -- id 3
    ('Tendai Sibanda',  'tendai@example.com');   -- id 4: has never sent a transfer

INSERT INTO recipients (customer_id, full_name, phone) VALUES
    (1, 'Chipo Moyo',      '+263000000001'),     -- id 1
    (1, 'Farai Dube',      '+263000000002'),     -- id 2
    (2, 'Nyasha Ncube',    '+263000000003'),     -- id 3
    (3, 'Blessing Phiri',  '+263000000004'),     -- id 4
    (4, 'Simba Sibanda',   '+263000000005');     -- id 5

INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status, created_at) VALUES
    (1, 1,  100.00,  3.00,  103.00, 'PAID',      now() - interval '10 minutes'),
    (1, 2,   50.00,  2.00,   52.00, 'PENDING',   now() - interval '5 minutes'),
    (1, 1,  250.00,  7.50,  257.50, 'PENDING',   now() - interval '3 hours'),
    (1, 2,   10.00,  2.00,   12.00, 'CANCELLED', now() - interval '20 minutes'),
    (1, 1,  400.00, 12.00,  412.00, 'PAID',      now() - interval '40 days'),
    (2, 3, 1000.00, 30.00, 1030.00, 'PAID',      now() - interval '15 minutes'),
    (2, 3,   66.67,  2.00,   68.67, 'PENDING',   now() - interval '2 days'),
    (2, 3,  500.00, 15.00,  515.00, 'FAILED',    now() - interval '30 minutes'),
    (3, 4,   75.00,  2.25,   77.25, 'PAID',      now() - interval '25 minutes'),
    (3, 4,  120.00,  3.60,  123.60, 'FAILED',    now() - interval '35 days'),
    (3, 4,  300.00,  9.00,  309.00, 'PAID',      now() - interval '65 days');