#!/bin/bash
set -e

if [ "$1" = "api-server" ]; then
    echo "Initializing Airflow database..."
    airflow db migrate
    echo "Creating admin user..."
    airflow users create \
        --username admin \
        --firstname Admin \
        --lastname User \
        --role Admin \
        --email admin@example.com \
        --password admin || true
fi

if [ "$1" = "scheduler" ]; then
   # For Airflow 3, we must run the dag-processor. 
   # We can run it in background here or use a separate service. 
   # Given the user's simple compose, running it in background is easier than adding a whole new service block.
   airflow dag-processor &
fi

exec airflow "$@"