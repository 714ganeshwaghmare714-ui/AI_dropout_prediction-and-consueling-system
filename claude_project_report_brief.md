# Project brief for Claude

## Prompt

Using the project information below, write a clear final-year engineering project report for the **AI-Based Student Dropout Prediction and Counseling System**. Use simple, formal academic English suitable for an undergraduate student. Structure it with a title page (leave student, institution, department, guide, and submission date as editable placeholders), abstract, table of contents, introduction, problem statement, objectives, scope, requirements, system architecture, database design, implementation, machine-learning method, testing, results, limitations, future work, conclusion, and references only for sources actually used.

Do not invent institutional facts, real student outcomes, deployment claims, user counts, or unsupported citations. Clearly distinguish implemented features from recommendations. The ML model described here was trained on synthetic demonstration data because no labelled college dataset was available. Do not present its metrics or scores as real-world accuracy or real dropout probabilities. Leave any information not supplied as a clearly marked placeholder.

## Project summary

This is a local Flask web application for college administrators. Its purpose is to organize student profiles and academic records, display model-estimated dropout risk categories, record counseling sessions and follow-ups, and export filtered reports. It is decision-support software: an administrator must review the student’s context, and a model estimate is not a guaranteed outcome.

## Technology used

- Python 3.11 and Flask
- Flask-SQLAlchemy and SQLAlchemy
- PostgreSQL for the application database
- Flask-Login and Werkzeug password hashing for administrator authentication
- Flask-WTF CSRF protection
- HTML, CSS, Bootstrap, JavaScript, and Chart.js
- Pandas, NumPy, scikit-learn, and joblib for model training and prediction
- CSV and Excel (`.xlsx`) import, with `openpyxl`
- `python-dotenv` for environment configuration

The application requires local `SECRET_KEY` and `DATABASE_URL` values in `.env`. Do not reproduce or request their secret values in the report.

## Implemented functions

- Admin-only sign-in, sign-out, password change, and a command-line admin password reset.
- Student create, edit, delete, search, department/semester filters, and profile pages.
- Semester academic records: attendance percentage, internal marks, previous/current GPA, backlogs, failed subjects, assignment completion, and optional fee status.
- CSV/XLSX upload for student profiles and optional academic fields, with duplicate-ID checks and row-level validation. A fictional 25-student sample CSV is provided for demonstration.
- Model-training command compares Logistic Regression and Random Forest. For synthetic training, use `python -m ml.train_model --synthetic-demo`. Historical training accepts a labelled CSV with a `dropout` outcome column and seven academic features.
- Saved predictions include a timestamp, model version, risk category, estimated score, and input indicators. The interface defaults to each student’s latest prediction, supports viewing history, orders results High-to-Low, and skips unchanged duplicate prediction runs.
- Counseling page lists students whose latest estimate is High or Medium, ordered High first; admins can record private notes, concerns, interventions, and follow-up dates/status.
- Dashboard with database-backed counts and charts. Reports can filter by department, semester, and risk category, show latest or full history, and export CSV.
- PostgreSQL table creation through `flask --app app init-db`. Schema migrations are not currently implemented; README recommends adding a migration workflow before deployment.

## Data and model caveat

No labelled historical college outcome data was supplied. The optional demo trainer generates a synthetic dataset of 1,000 records using a simulated relationship between academic indicators and a generated dropout label. It uses a stratified 75/25 train/test split, reports precision, recall, F1, and a confusion matrix, and chooses the model with higher dropout-class recall. This is an application demonstration only. It does not show actual college performance, and generated scores must not be interpreted as real student dropout probabilities.

In one recorded synthetic run, Logistic Regression had dropout-class precision about 0.376, recall about 0.778, and F1 about 0.507. Random Forest had dropout-class precision about 0.373, recall about 0.556, and F1 about 0.446. These values are only illustrative synthetic holdout results and may vary by training run/code version. Do not call either result validated real-world accuracy.

## Verification observed

The project’s automated `unittest` suite was run after implementation changes and passed 7 tests. Coverage includes authentication access, primary page rendering, admin password reset, academic CSV import, and latest/history/risk-filter report behavior. Do not claim a successful production deployment or an end-to-end test against a college dataset.

## Project structure

- `app.py`, `config.py`, `database/`
- `models/` for users, students, academics, predictions, counseling, and audit log
- `routes/` for auth, students, academics, uploads, counseling, and reports
- `services/` for student validation and audit logging
- `ml/` for training and prediction
- `templates/` and `static/` for the admin interface
- `tests/` for automated tests
- `README.md` for Windows setup and usage

## Report-writing instructions

Explain the workflow in plain terms: administrator adds or imports students, adds or imports academic indicators, trains or loads a model, generates a risk estimate, reviews it, and records counseling/follow-up when appropriate. Explain that the present demo has synthetic ML data and fictional sample profiles. Include a limitations section that identifies the missing real labelled dataset, need for temporal/external validation, privacy/security deployment work, and migration/backup planning. Keep implementation claims tied to this brief; ask the user to confirm any missing cover-page details instead of guessing.
