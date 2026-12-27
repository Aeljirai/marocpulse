{{ config(
    partition_by={"field": "published_date", "data_type": "date"},
    cluster_by=["category", "source"]
) }}

WITH articles AS (
  SELECT
    *,
    LOWER(CONCAT(title, ' ', COALESCE(summary, ''))) AS search_text
  FROM {{ ref('stg_news') }}
)

SELECT
  article_id,
  source,
  title,
  summary,
  url,
  published_at,
  published_date,
  CASE
    
    WHEN REGEXP_CONTAINS(search_text, r'agricol|agriculture|récolte|poisson|pêche|céréale') THEN 'agriculture'
    WHEN REGEXP_CONTAINS(search_text, r'touris|hôtel|aérien|aéroport') THEN 'tourisme'
    WHEN REGEXP_CONTAINS(search_text, r'énergie|énergétique|électricité|pétrol|carburant|gazoduc|solaire|éolien|hydrogène') THEN 'energie'
    WHEN REGEXP_CONTAINS(search_text, r'hôpital|hôpitaux|médecin|vaccin|santé') THEN 'sante'
    WHEN REGEXP_CONTAINS(search_text, r'\bsport|football|basketball|tennis') THEN 'sport'
    WHEN REGEXP_CONTAINS(search_text, r'\bart\b|musique|cinéma|théâtre|musée') THEN 'culture'
    WHEN REGEXP_CONTAINS(search_text, r'\btech\b|start-up|startup|numérique|digital|intelligence artificielle') THEN 'technologie'
    WHEN REGEXP_CONTAINS(search_text, r'climatique|pollution|écologi|environnement') THEN 'environnement'
    WHEN REGEXP_CONTAINS(search_text, r'bourse|banque|bancaire|inflation|crédit|monétaire|fiscal|budget|taux de change|dirham face|cours du dirham') THEN 'finance'
    WHEN REGEXP_CONTAINS(search_text, r'éducation|université|universitaire|école|enseignement') THEN 'education'
    WHEN REGEXP_CONTAINS(search_text, r'gouvernement|ministre|parlement|élection') THEN 'politique'
    ELSE 'autre'
  END AS category
FROM articles