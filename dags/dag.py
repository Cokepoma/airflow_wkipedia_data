from airflow import DAG
from datetime import datetime , timedelta
from airflow.operators.python import PythonOperator
#functions
from functions.wikipedia_pipeline import extract_wikipedia_data , transform_wikipedia_data , write_wikipedia_data


default_args = {
    "owner": "Jorge Pons",
    "start_date": datetime(2025, 7, 29),
    "schedule_interval":None,
}

with DAG(
    dag_id="Extract_football_data",
    default_args=default_args,
    
    catchup=False
) as dag:
    # Extract
    extract_data_from_wikipedia = PythonOperator(
        task_id="extract_data_from_wikipedia",
        python_callable=extract_wikipedia_data,
        op_kwargs={
            "url": "https://en.wikipedia.org/wiki/List_of_association_football_stadiums_by_capacity"
        }
    )
    transform_data_from_wikipedia = PythonOperator(
        task_id="transform_data_from_wikipedia",
        python_callable=transform_wikipedia_data
    )
#T
#L  
    write_task  = PythonOperator(
        task_id = "write_wikipedia_data",
        python_callable = write_wikipedia_data
    )

    extract_data_from_wikipedia >> transform_data_from_wikipedia >> write_task 