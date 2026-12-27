SELECT *
FROM {{ ref('fct_weather_daily') }}
WHERE temp_max < temp_min