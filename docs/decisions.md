# Technical decisions

## Local Airflow instead of Cloud Composer
Composer is billed continuously, even when no DAG is running. Docker Compose runs the same DAGs at no cost. The trade-off: the machine has to be on.

## Pinecone instead of BigQuery Vector Search
Both were allowed. BigQuery would have avoided one more service and one more key.

Reason for the choice: TO COMPLETE

## Date taken from the response, not from the request
On weekends, the exchange rate API returns the latest published rate. Files are therefore stored under the date found in the response. Using the requested date would have saved Thursday's rate as Saturday's.

## 7-day moving average on calendar days
The window uses `RANGE` on dates rather than `ROWS`. With `ROWS`, seven rows would span more than a week, because there are no rates on weekends.

## EcoActu replaced by Hespress
On 27 December 2026, the EcoActu feed started returning a 401 error. The source was replaced rather than working around the refusal. Articles already collected were kept.

## Agent safety in code, not only in the prompt
A model can ignore an instruction. `query_sql` therefore has BigQuery analyse every query before running it, and refuses anything other than a `SELECT` on the allowed tables.
