{{ config(
    partition_by={"field": "rate_date", "data_type": "date"},
    cluster_by=["currency"]
) }}

WITH with_previous AS (
  SELECT
    rate_date,
    currency,
    rate_mad,
    LAG(rate_mad) OVER (
      PARTITION BY currency
      ORDER BY rate_date
    ) AS previous_rate
  FROM {{ ref('stg_exchange_rates') }}
)

SELECT
  rate_date,
  currency,
  rate_mad,
  ROUND(rate_mad - previous_rate, 4) AS daily_change,
  ROUND(SAFE_DIVIDE(rate_mad - previous_rate, previous_rate) * 100, 2) AS daily_change_pct,
  ROUND(AVG(rate_mad) OVER (
    PARTITION BY currency
    ORDER BY UNIX_DATE(rate_date)
    RANGE BETWEEN 6 PRECEDING AND CURRENT ROW
  ), 4) AS moving_avg_7d
FROM with_previous