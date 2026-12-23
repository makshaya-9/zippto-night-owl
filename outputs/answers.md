# Zippto Night Owl: answer table

## Q1
```sql
SELECT count(*) AS delivered_orders FROM o;
```
|   delivered_orders |
|-------------------:|
|             316981 |

## Q2
```sql
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM o WHERE since_launch GROUP BY 1 ORDER BY 2 DESC;
```
| city      |     net_gmv |
|:----------|------------:|
| Bengaluru | 32123771.74 |
| Mumbai    | 29164027.49 |
| Gurugram  | 17017372.66 |
| Hyderabad | 16815852.52 |

## Q3
```sql
SELECT round(100.0*avg(is_night::INT),2) AS night_share_pct FROM o WHERE since_launch;
```
|   night_share_pct |
|------------------:|
|             16.89 |

## Q4 Q5 Q9
```sql
SELECT is_night, count(*) AS orders, round(avg(gmv),2) AS aov,
  round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct,
  round(100.0*sum(refund)/sum(gmv),2) AS refund_rate_pct
FROM o WHERE since_launch GROUP BY 1 ORDER BY 1;
```
| is_night   |   orders |    aov |   on_time_pct |   refund_rate_pct |
|:-----------|---------:|-------:|--------------:|------------------:|
| False      |   144383 | 575.30 |         66.58 |              1.81 |
| True       |    29343 | 475.08 |         80.31 |              2.72 |

## Q6
```sql
SELECT is_night, round((sum(net_rev-rider-7) - CASE WHEN is_night THEN (SELECT total FROM nightcost) ELSE 0 END)/count(*),2) AS cm_per_order,
  round((sum(net_rev-rider-7-0.22*refund) - CASE WHEN is_night THEN (SELECT total FROM nightcost) ELSE 0 END)/count(*),2) AS cm_if_refunds_deducted
FROM o WHERE since_launch GROUP BY 1 ORDER BY 1;
```
| is_night   |   cm_per_order |   cm_if_refunds_deducted |
|:-----------|---------------:|-------------------------:|
| False      |          97.17 |                    94.88 |
| True       |         -21.52 |                   -24.36 |

## Q7
```sql
SELECT city, round((sum(net_rev-rider-7) - 2300.0*(SELECT nights FROM nightcost)*
  (SELECT count(*) FROM read_csv('stores.csv') s WHERE s.night_enabled AND s.city=o.city))/count(*),2) AS night_cm_per_order
FROM o WHERE since_launch AND is_night GROUP BY city ORDER BY 2;
```
| city      |   night_cm_per_order |
|:----------|---------------------:|
| Hyderabad |               -52.14 |
| Gurugram  |               -50.65 |
| Mumbai    |                -9.41 |
| Bengaluru |                -1.77 |

## Q8
```sql
SELECT round(100.0*avg((n>=2)::INT),2) AS night_repeat_pct FROM
  (SELECT customer_id, count(*) n FROM o WHERE since_launch AND is_night GROUP BY 1);
```
|   night_repeat_pct |
|-------------------:|
|              85.72 |

## Q10
```sql
SELECT (SELECT count(*) FROM ist)-(SELECT count(*) FROM dedup) AS duplicate_rows_removed;
```
|   duplicate_rows_removed |
|-------------------------:|
|                     3702 |

## Q11
```sql
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
```
|   utc_rows |
|-----------:|
|     102224 |

## Q12
```sql
WITH g AS (SELECT experiment_group, count(*) users, sum(coalesce(n,0))*1.0/count(*) AS per_user
  FROM read_csv('experiment_assignment.csv') e
  LEFT JOIN (SELECT customer_id, count(*) n FROM o WHERE since_launch AND is_night GROUP BY 1) x USING(customer_id)
  GROUP BY 1)
SELECT *, round(100*(per_user/(SELECT per_user FROM g WHERE experiment_group='control')-1),2) AS lift_pct FROM g ORDER BY 1;
```
| experiment_group   |   users |   per_user |   lift_pct |
|:-------------------|--------:|-----------:|-----------:|
| control            |   20902 |       0.65 |       0.00 |
| free_delivery      |   21098 |       0.75 |      14.85 |
