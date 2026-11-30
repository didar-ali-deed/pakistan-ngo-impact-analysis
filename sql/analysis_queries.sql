SET search_path TO ngo_analysis;

-- Aid coverage by poverty classification. Counts unique households, not deliveries.
WITH reached AS (
    SELECT DISTINCT household_id FROM assistance WHERE household_id IS NOT NULL
)
SELECT h.poverty_category,
       COUNT(DISTINCT h.household_id) AS registered_households,
       COUNT(DISTINCT r.household_id) AS households_reached,
       ROUND(100.0 * COUNT(DISTINCT r.household_id) / NULLIF(COUNT(DISTINCT h.household_id), 0), 2) AS coverage_pct,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY h.monthly_income) AS median_monthly_income_pkr
FROM households h LEFT JOIN reached r USING (household_id)
GROUP BY h.poverty_category ORDER BY median_monthly_income_pkr;

-- Delivery totals by aid type.
SELECT aid_type, COUNT(*) AS delivery_events,
       COUNT(DISTINCT household_id) AS unique_households,
       SUM(value) AS modeled_value_pkr,
       AVG(CASE WHEN is_verified = 1 THEN 1.0 ELSE 0.0 END) * 100 AS verified_pct,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY verified_date - given_date) AS median_verification_lag_days
FROM assistance GROUP BY aid_type ORDER BY delivery_events DESC;

-- Donations by currency are shown separately to avoid adding unlike units.
SELECT EXTRACT(YEAR FROM donation_date)::INT AS donation_year, currency,
       COUNT(*) AS donations, COUNT(DISTINCT donor_id) AS unique_donors,
       SUM(amount) AS total_in_original_currency
FROM donations GROUP BY donation_year, currency ORDER BY donation_year, currency;

-- Program reach and independently aggregated donations and aid values prevent fact-table fanout.
WITH reach AS (
    SELECT program_id, COUNT(DISTINCT household_id) AS households_reached
    FROM assistance GROUP BY program_id
), aid AS (
    SELECT program_id, SUM(value) AS modeled_aid_value_pkr
    FROM assistance GROUP BY program_id
), funds AS (
    SELECT program_id, SUM(amount_pkr) AS donations_pkr
    FROM donations GROUP BY program_id
)
SELECT p.program_code, p.sector, p.target_households,
       COALESCE(r.households_reached, 0) AS households_reached,
       ROUND(100.0 * r.households_reached / NULLIF(p.target_households, 0), 2) AS target_reach_pct,
       COALESCE(a.modeled_aid_value_pkr, 0) AS modeled_aid_value_pkr,
       COALESCE(f.donations_pkr, 0) AS donations_pkr
FROM programs p LEFT JOIN reach r USING (program_id)
LEFT JOIN aid a USING (program_id) LEFT JOIN funds f USING (program_id)
ORDER BY target_reach_pct DESC NULLS LAST;

-- Donor concentration (window function): running share after ordering by total giving.
WITH donor_totals AS (
    SELECT donor_id, SUM(amount_pkr) AS total_pkr FROM donations GROUP BY donor_id
)
SELECT donor_id, total_pkr,
       SUM(total_pkr) OVER (ORDER BY total_pkr DESC ROWS UNBOUNDED PRECEDING)
           / NULLIF(SUM(total_pkr) OVER (), 0) AS cumulative_value_share
FROM donor_totals ORDER BY total_pkr DESC;
