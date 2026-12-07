-- Renewals by when they mature: reached in time (30+ days before maturity), kept, and HELOC or refinance add-ons.
SELECT maturity_period,
       COUNT(*) AS renewals,
       SUM(balance) AS balance,
       AVG(reached_early::INT) AS reached_30_plus_days_out,
       AVG(retained::INT) AS retention,
       SUM(heloc_refi::INT) AS heloc_or_refi
FROM renewals
GROUP BY maturity_period
ORDER BY maturity_period;
