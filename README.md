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

3. Start the web app, client and MongoDB:

   ```sh
   docker compose up --build -d
   ```

   The first build takes a few minutes because it installs the OCR libraries.

4. Go to [http://localhost:5000](http://localhost:5000).


## Environment variables

- `WEB_PORT`: port of the web app
- `MONGO_DBNAME`: database used by both parts
- `MOCK_OCR`: set it to `1` to skip client and save a fake scan instead
- `ML_URL`: where the web app sends photos
- `SECRET_KEY`: Flask session key

## Database

MongoDB runs from the official `mongo` image inside Docker Compose, so
nothing to install. No starter data is needed.
