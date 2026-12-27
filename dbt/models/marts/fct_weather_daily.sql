{{ config(
    partition_by={"field": "weather_date", "data_type": "date"},
    cluster_by=["city"]
) }}

SELECT
  weather_date,
  city,
  temp_max,
  temp_min,
  ROUND((temp_max + temp_min) / 2, 1) AS temp_avg,
  precipitation_mm
FROM {{ ref('stg_weather') }}