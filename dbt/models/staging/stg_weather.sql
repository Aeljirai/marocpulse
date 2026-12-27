SELECT
  date AS weather_date,
  city,
  temp_max,
  temp_min,
  precipitation AS precipitation_mm
FROM {{ source('raw', 'weather') }}