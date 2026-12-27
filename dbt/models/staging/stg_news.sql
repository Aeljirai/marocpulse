WITH deduplicated AS (
  SELECT *
  FROM {{ source('raw', 'news') }}
  WHERE title IS NOT NULL
  QUALIFY ROW_NUMBER() OVER (
    PARTITION BY article_id
    ORDER BY published_at DESC
  ) = 1
),

no_footer AS (
  SELECT
    * EXCEPT (summary),
    REGEXP_REPLACE(summary, r'(?s)(Cet article|L\S{1,8}article|The post)\s*<a\s.*$', '') AS summary
  FROM deduplicated
),

no_html AS (
  SELECT
    * EXCEPT (summary),
    REGEXP_REPLACE(summary, r'<[^>]+>', ' ') AS summary
  FROM no_footer
),

no_entities AS (
  SELECT
    * EXCEPT (summary),
    REPLACE(
      REGEXP_REPLACE(
        REGEXP_REPLACE(
          REGEXP_REPLACE(summary, r'\[?(&#8230;|&hellip;|…)\]?', ' '),
          r'&rsquo;|&lsquo;|&#8217;|&#8216;', '’'),
        r'&nbsp;|&#160;', ' '),
      '&amp;', '&') AS summary
  FROM no_html
)

SELECT
  article_id,
  source,
  TRIM(title) AS title,
  link AS url,
  published_at,
  DATE(published_at) AS published_date,
  TRIM(REGEXP_REPLACE(summary, r'\s+', ' ')) AS summary
FROM no_entities