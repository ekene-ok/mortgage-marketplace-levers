-- Load the as-run exports and label the three periods of the six months.
CREATE OR REPLACE VIEW leads AS
SELECT *, CASE WHEN day < 63 THEN '1 Before the rate drop' WHEN day < 91 THEN '2 Rate drop' ELSE '3 After' END AS period
FROM read_csv_auto('data/leads.csv');
CREATE OR REPLACE VIEW renewals AS
SELECT *, CASE WHEN maturity_day < 63 THEN '1 Before the rate drop' WHEN maturity_day < 91 THEN '2 Rate drop'
               WHEN maturity_day < 121 THEN '3 Month after' ELSE '4 Later' END AS maturity_period
FROM read_csv_auto('data/renewals.csv');
CREATE OR REPLACE VIEW daily AS
SELECT *, CASE WHEN day < 63 THEN '1 Before the rate drop' WHEN day < 91 THEN '2 Rate drop' ELSE '3 After' END AS period
FROM read_csv_auto('data/daily_capacity.csv');
