-- Team capacity against demand: SDR load and how advisor hours were split.
SELECT period,
       AVG(load_vs_capacity) AS leads_vs_sdr_capacity,
       AVG(hours_on_new_leads / advisor_hours) AS advisor_share_on_new_leads,
       AVG(hours_on_renewals / advisor_hours) AS advisor_share_on_renewals,
       AVG(1 - (hours_on_new_leads + hours_on_renewals) / advisor_hours) AS advisor_share_idle,
       MAX(qualified_waiting) AS most_qualified_leads_waiting
FROM daily
GROUP BY period
ORDER BY period;
