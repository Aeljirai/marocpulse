SELECT rate_date, currency, COUNT(*) AS n
FROM {{ ref('fct_exchange_rates_daily') }}
GROUP BY rate_date, currency
HAVING n > 1