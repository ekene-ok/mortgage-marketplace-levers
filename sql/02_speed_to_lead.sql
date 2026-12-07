-- How the first call's timing relates to connecting and applying.
SELECT CASE WHEN minutes_to_first_call < 5 THEN '1 Under 5 min'
            WHEN minutes_to_first_call < 15 THEN '2 5 to 15 min'
            WHEN minutes_to_first_call < 60 THEN '3 15 to 60 min'
            ELSE '4 Over an hour' END AS time_to_first_call,
       COUNT(*) AS leads,
       AVG(connected::INT) AS connect_rate,
       AVG(submitted::INT) AS lead_to_submission
FROM leads
GROUP BY ALL
ORDER BY 1;
