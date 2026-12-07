-- The new-lead funnel before, during and after the rate drop.
SELECT period,
       COUNT(*) / COUNT(DISTINCT day) AS leads_per_day,
       AVG((source = 'Paid')::INT) AS paid_share,
       SUM(marketing_cost) / COUNT(*) AS cost_per_lead,
       MEDIAN(minutes_to_first_call) AS median_minutes_to_first_call,
       AVG(connected::INT) AS connect_rate,
       AVG(qualified::INT) AS qualified_rate,
       AVG(submitted::INT) AS lead_to_submission,
       SUM(funded::INT) / COUNT(DISTINCT day) AS funded_per_day,
       SUM(marketing_cost) / NULLIF(SUM(funded::INT), 0) AS marketing_cost_per_funded
FROM leads
GROUP BY period
ORDER BY period;
