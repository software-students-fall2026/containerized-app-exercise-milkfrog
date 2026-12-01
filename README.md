[![ml-client](https://github.com/software-students-fall2026/containerized-app-exercise-milkfrog/actions/workflows/ml-client.yml/badge.svg)](https://github.com/software-students-fall2026/containerized-app-exercise-milkfrog/actions/workflows/ml-client.yml)
[![web-app](https://github.com/software-students-fall2026/containerized-app-exercise-milkfrog/actions/workflows/web-app.yml/badge.svg)](https://github.com/software-students-fall2026/containerized-app-exercise-milkfrog/actions/workflows/web-app.yml)

# ExpiryMate

ExpiryMate keeps track of when your food expires. You take a photo of the date on a
package, our machine learning client reads the text and finds thedate. 
You check it, save the food, and the reminders page shows what is already past
its date or coming up soon.

## Team

- [Kevin Han](https://github.com/kevinhan923)
- [Tony Dong](https://github.com/tongdong016)
- [Spark](https://github.com/SparkFan-ui)
- [Yutong Xiao](https://github.com/yx3295-star)

## Running it

1. Clone the repo and go into it:

   ```sh
   git clone https://github.com/software-students-fall2026/containerized-app-exercise-milkfrog.git
   cd containerized-app-exercise-milkfrog
   ```

2. Make a `.env` file from the example. On macOS or Linux run `cp .env.example .env`,
   and in Windows PowerShell run `Copy-Item .env.example .env`.
   For real image recognition, change `MOCK_OCR=1` to `MOCK_OCR=0` in `.env`.

3. Start the web app, client and MongoDB:

   ```sh
   docker compose --profile full up --build -d
   ```

   The first build takes a few minutes because it installs the OCR libraries.

4. Go to [http://localhost:5000](http://localhost:5000).

For a local demo without the OCR client, keep `MOCK_OCR=1` and run
`docker compose up --build -d`. Stop the complete system with
`docker compose --profile full down`; the database volume is retained.

Compose automatically loads `compose.override.yaml`, which starts
`integrated_app:create_app()`. This entry point adds the reminder pages to the
original application factory. Keep the override file alongside `compose.yaml`.
When using explicit `-f` options, include both files:

```sh
docker compose -f compose.yaml -f compose.override.yaml --profile full up --build -d
```

For local Flask development, run `pipenv run flask --app integrated_app run` from
`web-app/`, with MongoDB running and the required environment variables set.
When running the web image directly, override its command with
`gunicorn --bind 0.0.0.0:5000 --workers 1 --threads 4 --timeout 45 'integrated_app:create_app()'`
and provide the database and OCR environment variables.


## Environment variables

- `WEB_PORT`: port of the web app
- `MONGO_DBNAME`: database used by both parts
- `MOCK_OCR`: set it to `1` to skip client and save a fake scan instead
- `ML_URL`: where the web app sends photos
- `SECRET_KEY`: Flask session key

## Database

MongoDB runs from the official `mongo` image inside Docker Compose, so
nothing to install. No starter data is needed.
