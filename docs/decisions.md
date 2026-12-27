# Décisions techniques

## Airflow en local plutôt que Cloud Composer
Composer est facturé en continu, même sans DAG en cours. Docker Compose exécute les mêmes DAGs sans coût. Contrepartie : la machine doit être allumée.

## Pinecone plutôt que BigQuery Vector Search
Les deux étaient acceptés. BigQuery aurait évité un service et une clé supplémentaires.

Raison du choix : À COMPLÉTER

## Date issue de la réponse, pas de la requête
Le week-end, l'API de change renvoie le dernier cours publié. Les fichiers sont donc rangés selon la date contenue dans la réponse. Utiliser la date demandée aurait enregistré le cours du jeudi comme celui du samedi.

## Moyenne mobile sur 7 jours calendaires
La fenêtre utilise `RANGE` sur les dates et non `ROWS`. Avec `ROWS`, sept lignes couvriraient plus d'une semaine, car il n'y a pas de cours le week-end.

## Remplacement d'EcoActu par Hespress
Le 27 décembre 2026, le flux d'EcoActu a commencé à renvoyer une erreur 401. La source a été remplacée plutôt que de contourner le refus. Les articles déjà collectés sont conservés.

## Sécurité de l'agent dans le code, pas seulement dans le prompt
Un modèle peut ignorer une consigne. `query_sql` fait donc analyser chaque requête par BigQuery avant de l'exécuter, et refuse tout ce qui n'est pas un `SELECT` sur les tables autorisées.
