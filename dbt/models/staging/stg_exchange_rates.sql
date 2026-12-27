SELECT
  date AS rate_date,
  base AS currency,
  rate AS rate_mad
FROM {{ source('raw', 'exchange_rates') }}