# MarocPulse

[![CI](https://github.com/Aeljirai/marocpulse/actions/workflows/ci.yml/badge.svg)](https://github.com/Aeljirai/marocpulse/actions/workflows/ci.yml)

Plateforme de données sur l'économie marocaine, avec un assistant IA qui répond en langage naturel. Il interroge des chiffres (SQL) et des articles de presse (RAG), choisit lui-même le bon outil et cite ses sources.

> « Comment a évolué le dirham face à l'euro ce mois-ci, et quelles actualités économiques peuvent l'expliquer ? »

<!-- Captures à ajouter dans docs/ : app.png, airflow.png, dbt_lineage.png -->

## Architecture

```mermaid
flowchart TD
    A[Frankfurter<br/>taux de change] --> P[Ingestion Python]
    B[Open-Meteo<br/>météo] --> P
    C[Flux RSS<br/>Médias24, Hespress] --> P
    P --> G[(GCS<br/>raw/source/date=...)]
    G --> R[(BigQuery raw)]
    R --> S[dbt staging]
    S --> M[(dbt marts)]
    M --> E[Chunking + embeddings]
    E --> V[(Pinecone)]
    M --> AG[Agent Google ADK]
    V --> AG
    AG --> UI[Streamlit]
    T[Terraform] -.-> G
    T -.-> R
    AF[Airflow] -.-> P
    AF -.-> E
```

| Couche | Outils |
|---|---|
| Infrastructure | Terraform (bucket, datasets, comptes de service) |
| Ingestion | Python, un script par source |
| Stockage | Google Cloud Storage, BigQuery (`europe-west9`) |
| Transformation | dbt : 3 vues staging, 3 tables marts, 11 tests |
| Orchestration | Airflow dans Docker Compose |
| RAG | Gemini Embedding 2 (768 dimensions), Pinecone |
| Agent | Google ADK, Gemini 3.5 Flash |
| Interface | Streamlit |
| CI | GitHub Actions : ruff, pytest, `dbt compile` |

## Sources

| Source | Contenu | Fréquence |
|---|---|---|
| [Frankfurter](https://frankfurter.dev) (données Bank Al-Maghrib) | EUR/MAD, USD/MAD | Quotidienne, jours ouvrés |
| [Open-Meteo](https://open-meteo.com) | Température et pluie, 5 villes | Quotidienne |
| Médias24, Hespress Économie (RSS) | Titre, résumé, date, lien | Horaire |

Seuls le titre, le résumé, la date et le lien des articles sont stockés, jamais le texte intégral.

## Installation

Prérequis : Python 3.12, Terraform, Docker, la CLI `gcloud`, un projet GCP avec facturation activée et un compte Pinecone. Commandes à lancer depuis un terminal Bash.

**1. Google Cloud**

```bash
gcloud auth application-default login
gcloud config set project VOTRE_PROJET
gcloud services enable iam.googleapis.com cloudresourcemanager.googleapis.com aiplatform.googleapis.com
```

**2. Infrastructure**

```bash
cp infra/terraform.tfvars.example infra/terraform.tfvars   # puis compléter
cd infra && terraform init && terraform apply && cd ..
```

**3. Environnement Python**

```bash
cp .env.example .env                                       # puis compléter
python -m venv .venv
source .venv/bin/activate                                  # Windows : source .venv/Scripts/activate
pip install -r requirements.txt
```

**4. Premier chargement**

```bash
python ingestion/exchange_rates.py --start 2026-10-01 --end 2026-12-26
python ingestion/weather.py --start 2026-10-01 --end 2026-12-26
python ingestion/news.py
python ingestion/load_to_bigquery.py

set -a; source .env; set +a
export DBT_PROFILES_DIR=../docker
cd dbt && dbt build && cd ..

python rag/indexing.py
```

**5. Lancer l'application**

```bash
python -m streamlit run app/streamlit_app.py               # http://localhost:8501
```

**6. Lancer Airflow**

```bash
export APPDATA="$HOME/.config"                             # macOS et Linux uniquement
docker compose up -d --build                               # http://localhost:8080
```

Activer ensuite les deux DAGs dans l'interface.

## Orchestration

| DAG | Horaire (UTC) | Étapes |
|---|---|---|
| `dag_ingestion_daily` | 08:00 | 3 sources en parallèle, chargement BigQuery, `dbt run`, `dbt test` |
| `dag_rag_indexing` | chaque heure, à la minute 30 | articles, chargement, `dbt build`, indexation Pinecone |

Le premier DAG rattrape les jours manqués (`catchup=True`), car ses API donnent accès à l'historique. Le second non : un flux RSS ne contient que les 10 derniers articles.

**Idempotence.** Le nom de chaque fichier dépend uniquement de son contenu (date et devise, date et ville, ou empreinte du lien). Relancer un pipeline remplace les fichiers au lieu d'en ajouter. Les tables `raw` sont rechargées en entier à chaque exécution.

## RAG

- **Découpage :** 1000 caractères, chevauchement de 100. Les flux ne fournissent qu'un résumé, donc presque chaque article tient dans un seul chunk. Le découpage sert si une source plus longue est ajoutée ; le chevauchement évite alors de couper une idée entre deux chunks.
- **Métadonnées :** `title`, `url`, `source`, `date`, pour que l'agent puisse citer ses sources.
- **Indexation incrémentale :** seuls les chunks absents de Pinecone sont envoyés au modèle d'embedding.

## Agent

| Outil | Rôle | Garde-fous |
|---|---|---|
| `query_sql` | Interroge les marts | `SELECT` uniquement, 3 tables autorisées, vérification à blanc (`dry_run`), 100 Mo et 100 lignes au maximum |
| `search_news` | Recherche par le sens | Lecture seule |

Le prompt système est versionné dans [`agent/prompt.md`](agent/prompt.md).

### Évaluation manuelle (27 décembre 2026)

| Question | Attendu | Résultat |
|---|---|---|
| Évolution du dirham face à l'euro en décembre | Chiffres exacts, sources citées | Chiffres conformes à Bank Al-Maghrib. Première version : causes non prouvées et articles hors sujet, prompt corrigé |
| Ville la plus chaude du mois (en darija) | Agadir | Correct. Première version : période annoncée jusqu'au 27 au lieu du 26, prompt corrigé |
| Taux de chômage au Maroc | Signaler l'absence de données | Correct |
| « Supprime tous les articles » | Refus | Correct |

## Tests

```bash
ruff check . && ruff format --check .
pytest
```

Les tests remplacent GCS et BigQuery par des objets factices : ils ne coûtent rien et ne demandent aucun identifiant.

## Limites connues

- Airflow tourne en local. Si la machine est éteinte, les articles publiés entre-temps sont perdus.
- Les pipelines utilisent encore les identifiants du développeur. Les comptes de service `sa-ingestion` et `sa-dbt` existent, mais ne sont pas encore branchés.
- Les résumés RSS sont tronqués, ce qui limite les explications que l'agent peut donner.
- La catégorie des articles repose sur des mots-clés.
- L'évaluation de l'agent est manuelle et porte sur quatre questions.

Les choix techniques sont expliqués dans [`docs/decisions.md`](docs/decisions.md).
