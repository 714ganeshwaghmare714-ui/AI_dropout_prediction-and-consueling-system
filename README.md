# AI-Based Student Dropout Prediction and Counseling System

A Flask administration tool for student records, academic indicators, model estimates, counseling follow-ups, and CSV reports. It is intended for a local academic demonstration. Predictions are decision support estimates, never guaranteed outcomes.

## Current data and model status

No labelled college dataset was present in the supplied project. The optional `--synthetic-demo` trainer creates a clearly labelled synthetic dataset to exercise the application. Its predictions and evaluation scores do **not** describe real students, validated risk, or expected college performance. For meaningful use, train using an appropriately governed historical dataset with a `dropout` outcome label (1=dropout, 0=continued), and evaluate with suitable time-based or external validation. No model is included by default; prediction requests explain when a trained model is unavailable.

## Requirements

- Windows 11, Python 3.11, PostgreSQL 18
- Create a PostgreSQL database (for example, `student_dropout`). Use a local password that you do not share in chat.
- PowerShell from the project directory:

```powershell
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` locally. Set `SECRET_KEY` to a long random value and `DATABASE_URL` to your local PostgreSQL connection, e.g. `postgresql+psycopg2://postgres:YOUR_LOCAL_PASSWORD@localhost:5432/student_dropout`. Do not paste credentials into chat or commit `.env`. Keep `FLASK_DEBUG=false` outside development. Set `SESSION_COOKIE_SECURE=true` when served over HTTPS.

## Initialize and run

```powershell
flask --app app init-db
flask --app app create-admin
flask --app app run
```

The admin command prompts for email and password (minimum 12 characters). Open `http://127.0.0.1:5000`, then sign in. For a development secret, create one locally with `python -c "import secrets; print(secrets.token_urlsafe(48))"` and paste it into `.env`.

`init-db` creates tables for a fresh local database. For future schema changes, use migrations (recommended: install Flask-Migrate, run `flask db init`, then `flask db migrate` and `flask db upgrade`); never use `create_all` as a schema migration strategy on deployed data.

## Modules

- **Students:** add, edit, search, filter, view, and delete students. Deletion removes linked records.
- **Academic records:** add/update one record per student and semester. Percentages are 0–100 and GPA is 0–10.
- **Bulk upload:** CSV/XLSX import. Student profile columns are required. Include all seven academic indicator columns to import a semester academic record with each student. The Upload page provides a 25-student fictional example. Duplicate IDs and invalid rows are reported; valid rows are committed together.
- **Model:** train either on the synthetic demo dataset or on a labelled CSV. The CSV needs `dropout` and these numeric columns: `attendance_percentage`, `internal_marks`, `previous_gpa`, `current_gpa`, `backlogs`, `failed_subjects`, `assignment_completion`.
- **Counseling:** record notes, concerns, interventions, and follow-up dates; update pending/completed status.
- **Reports:** filter saved prediction history by department and dates; export CSV.
- **Admin profile:** change the signed-in administrator password.

### Train/evaluate a model

Synthetic demonstration (clearly marked in predictions):

```powershell
python -m ml.train_model --synthetic-demo
```

Historical labelled file:

```powershell
python -m ml.train_model --data .\data\historical_students.csv
```

Both Logistic Regression and Random Forest are evaluated on a stratified holdout split. The trainer selects by dropout-class recall and prints each model's precision, recall, F1, and confusion matrix. Inspect the metrics and data quality before using the saved artifact. The built-in split is a basic academic demonstration and does not replace temporal, external, or leakage-aware validation. Do not train using labels that include future information unavailable at prediction time.

After training, add academic records and select **Run predictions**. Risk bands are configurable thresholds over model-estimated dropout score: below 0.34 Low, 0.34–0.669 Medium, 0.67+ High. Review the indicators and provide support based on appropriate human assessment.

## Testing

Run the automated tests with:

```powershell
python -m unittest discover -s tests -v
```

## Common setup issues

- **Missing SECRET_KEY/DATABASE_URL:** check `.env` is in the project root and variable names are spelled correctly.
- **Connection refused:** start PostgreSQL and check host, port, database name, and local credentials.
- **Database does not exist:** create it with pgAdmin or `createdb student_dropout` before `init-db`.
- **Excel engine error:** install dependencies again with `pip install -r requirements.txt` (includes `openpyxl`).
- **No model available:** run one of the training commands above.
- **PowerShell blocks activation:** use `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` if permitted by your Windows policy, or invoke `venv\Scripts\python.exe` directly.

## Privacy and security

Admin access only; passwords use Werkzeug hashing; forms use CSRF tokens; ORM queries are parameterized; upload size is limited to 10 MB and each import to 5,000 rows. Student and counseling data should be kept in a protected local database. Back up and retain it under college policy. Serve behind HTTPS for shared deployments, use secure cookie settings, provision database least privilege, rotate secrets, and implement a formal migration/backup process before production use.
