-- 1. CLEANING
CREATE TABLE raw AS SELECT * FROM read_csv('orders.csv', header=true, types={'created_at':'VARCHAR'});
CREATE TABLE ist AS SELECT * EXCLUDE (created_at, city),
  CASE WHEN created_at LIKE '%Z' THEN strptime(created_at,'%Y-%m-%dT%H:%M:%SZ') + INTERVAL '330 minutes'
       ELSE strptime(created_at,'%Y-%m-%d %H:%M:%S') END AS ts,
  CASE WHEN lower(trim(city)) IN ('bengaluru','bangalore','blr') THEN 'Bengaluru'
       WHEN lower(trim(city)) IN ('mumbai','bombay') THEN 'Mumbai'
       WHEN lower(trim(city)) IN ('gurugram','gurgaon') THEN 'Gurugram'
       WHEN lower(trim(city)) IN ('hyderabad','hyd') THEN 'Hyderabad' END AS city
FROM raw;
-- one row per order_id (app and legacy_pos copies of the same order)
CREATE TABLE dedup AS SELECT * FROM ist
  QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system)=1;
CREATE TABLE clean AS SELECT * FROM dedup WHERE NOT is_test;
CREATE TABLE refunds AS SELECT replace(order_id,'-R','') AS order_id, -sum(gmv) AS refund
  FROM clean WHERE status='REFUNDED' GROUP BY 1;
-- delivered orders with flags, refunds and rider cost
CREATE TABLE o AS SELECT c.*, hour(ts)<4 AS is_night, ts>=TIMESTAMP '2026-09-28' AS since_launch,
  coalesce(r.refund,0) AS refund, k.rider_cost_per_order AS rider,
  0.22*(gmv-discount)+delivery_fee AS net_rev
FROM clean c LEFT JOIN refunds r USING(order_id)
JOIN read_csv('cost_rider_by_hour.csv') k ON k.hour=hour(c.ts)
WHERE status='DELIVERED';
-- night store cost: every night-enabled store, every night since launch
CREATE TABLE nightcost AS SELECT 2300.0 *
  (SELECT count(*) FROM read_csv('stores.csv') WHERE night_enabled) *
  (date_diff('day', DATE '2026-09-28', (SELECT max(ts)::DATE FROM o))+1) AS total,
  (SELECT count(*) FROM read_csv('stores.csv') WHERE night_enabled) AS stores,
  date_diff('day', DATE '2026-09-28', (SELECT max(ts)::DATE FROM o))+1 AS nights;

-- Q1
SELECT count(*) AS delivered_orders FROM o;
-- Q2
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM o WHERE since_launch GROUP BY 1 ORDER BY 2 DESC;
-- Q3
SELECT round(100.0*avg(is_night::INT),2) AS night_share_pct FROM o WHERE since_launch;
-- Q4 Q5 Q9
SELECT is_night, count(*) AS orders, round(avg(gmv),2) AS aov,
  round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct,
  round(100.0*sum(refund)/sum(gmv),2) AS refund_rate_pct
FROM o WHERE since_launch GROUP BY 1 ORDER BY 1;
-- Q6
SELECT is_night, round((sum(net_rev-rider-7) - CASE WHEN is_night THEN (SELECT total FROM nightcost) ELSE 0 END)/count(*),2) AS cm_per_order,
  round((sum(net_rev-rider-7-0.22*refund) - CASE WHEN is_night THEN (SELECT total FROM nightcost) ELSE 0 END)/count(*),2) AS cm_if_refunds_deducted
FROM o WHERE since_launch GROUP BY 1 ORDER BY 1;
-- Q7
SELECT city, round((sum(net_rev-rider-7) - 2300.0*(SELECT nights FROM nightcost)*
  (SELECT count(*) FROM read_csv('stores.csv') s WHERE s.night_enabled AND s.city=o.city))/count(*),2) AS night_cm_per_order
FROM o WHERE since_launch AND is_night GROUP BY city ORDER BY 2;
-- Q8
SELECT round(100.0*avg((n>=2)::INT),2) AS night_repeat_pct FROM
  (SELECT customer_id, count(*) n FROM o WHERE since_launch AND is_night GROUP BY 1);
-- Q10
SELECT (SELECT count(*) FROM ist)-(SELECT count(*) FROM dedup) AS duplicate_rows_removed;
-- Q11
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH g AS (SELECT experiment_group, count(*) users, sum(coalesce(n,0))*1.0/count(*) AS per_user
  FROM read_csv('experiment_assignment.csv') e
  LEFT JOIN (SELECT customer_id, count(*) n FROM o WHERE since_launch AND is_night GROUP BY 1) x USING(customer_id)
  GROUP BY 1)
SELECT *, round(100*(per_user/(SELECT per_user FROM g WHERE experiment_group='control')-1),2) AS lift_pct FROM g ORDER BY 1;

-- CHECKS
SELECT status, is_test, count(*) FROM dedup GROUP BY 1,2 ORDER BY 1,2;
SELECT count(*) unmapped_city FROM clean WHERE city IS NULL;
SELECT count(*) orphan_refunds FROM refunds WHERE order_id NOT IN (SELECT order_id FROM o);
SELECT nights, stores, total, (SELECT max(ts) FROM o), (SELECT count(*) FROM o WHERE ts>='2026-11-23') AS rows_on_23nov FROM nightcost;
SELECT count(*) night_rows_wrong_without_utc_fix FROM raw WHERE created_at LIKE '%Z' AND (substr(created_at,12,2)::INT<4) <> (hour(strptime(created_at,'%Y-%m-%dT%H:%M:%SZ')+INTERVAL '330 minutes')<4);
