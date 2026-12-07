-- How concentrated the renewal book's value at risk is: share held by the top fifth of clients.
WITH ranked AS (
  SELECT *, NTILE(5) OVER (ORDER BY value_at_risk DESC) AS fifth FROM renewals
)
SELECT fifth,
       COUNT(*) AS renewals,
       SUM(value_at_risk) / SUM(SUM(value_at_risk)) OVER () AS share_of_value_at_risk,
       AVG(balance) AS average_balance,
       AVG((ltv < 0.6)::INT) AS share_with_heloc_room
FROM ranked
GROUP BY fifth
ORDER BY fifth;
