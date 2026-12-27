# Phishing URL Detector with Browser Extension

A beginner-friendly BCA final-year project built with HTML, CSS, JavaScript,
Flask, scikit-learn, MySQL, and a Chrome Manifest V3 extension.

## Dashboard preview

![CTI Defender dashboard screenshot](docs/dashboard-screenshot.png)

### Detection history preview

The history screenshot uses illustrative sample entries, not records from the
local database.

![CTI Defender detection history screenshot](docs/history-screenshot.png)

> **Educational demo only:** the included model uses a small synthetic,
> hand-labelled dataset and URL text patterns. It is not a threat-intelligence
> service, can make mistakes, and must not be used as the sole protection for
> real accounts or devices. The app analyzes URL text; it does not visit the
> submitted website.

## Project structure

```text
phishing-url-detector/
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── run.py
│   ├── app/
│   │   ├── __init__.py
│   │   ├── routes/api.py
│   │   ├── services/
│   │   │   ├── database.py
│   │   │   └── detector.py
│   │   ├── static/
│   │   │   ├── css/style.css
│   │   │   └── js/dashboard.js
│   │   └── templates/index.html
│   ├── database/schema.sql
│   └── ml/
│       ├── data/training_urls.csv
│       ├── models/                 # generated url_model.joblib
│       └── training/train_model.py
├── docs/diagrams/
│   ├── detection-flow.mmd
│   └── system-architecture.mmd
├── extension/
│   ├── manifest.json
│   └── popup/
│       ├── popup.css
│       ├── popup.html
│       └── popup.js
└── tests/test_detector.py
```

## Requirements

- Python 3.10 or newer
- MySQL Server 8.x (or a compatible MySQL server)
- Google Chrome
- Internet access is only needed to install Python packages. Google Fonts in
  the dashboard also load from the web; the application itself does not send
  URL data to a third party.

## Install and run on Windows (PowerShell)

Open PowerShell in this project folder:

1. **Create and activate a virtual environment** in the backend:

   ```powershell
   cd backend
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```

   If PowerShell blocks activation, use `.\.venv\Scripts\python.exe` instead of
   `python` in the following commands.

2. **Configure database credentials.** Copy the sample configuration and edit
   the MySQL settings to match your local server:

   ```powershell
   Copy-Item .env.example .env
   notepad .env
   ```

   `MYSQL_USER=root` and an empty password are examples, not required defaults.
   Change them to your local MySQL account. Keep `.env` private.

3. **Create the database and table.** Start MySQL, then run this from the
   project root in MySQL Workbench, or import it with the MySQL command-line
   client:

   ```powershell
   mysql -u root -p < backend\database\schema.sql
   ```

   Use the same username as `MYSQL_USER`. If your MySQL client is not on PATH,
   open `backend\database\schema.sql` in MySQL Workbench and execute it.

4. **Train the demo model** (from the `backend` folder):

   ```powershell
   python ml\training\train_model.py
   ```

   This prints a holdout accuracy for the small demo data and generates
   `backend\ml\models\url_model.joblib`. The sample accuracy is not a measure
   of real-world phishing detection performance.

5. **Start Flask** (still in `backend`):

   ```powershell
   python run.py
   ```

   Open [http://127.0.0.1:5000](http://127.0.0.1:5000). The health endpoint is
   [http://127.0.0.1:5000/health](http://127.0.0.1:5000/health).

6. **Load the Chrome extension.** Visit `chrome://extensions`, enable
   **Developer mode**, choose **Load unpacked**, and select this project's
   `extension` folder. Keep Flask and MySQL running, then open a regular
   HTTP/HTTPS tab and click the CTI Defender toolbar icon.

The extension uses `activeTab` and sends the current tab's URL to the local
Flask server only when its popup is opened. Chrome internal pages and other
non-HTTP(S) URLs cannot be analyzed.

## Deploy to Render

The root `render.yaml` describes a free Render web service. Render's managed
relational database offering is PostgreSQL, so this project keeps MySQL by
connecting to a **separate hosted MySQL server**. A MySQL server running only
on your computer is not reachable by the deployed service. A hosted database
may have its own costs and network-access requirements; check its current
pricing and configure network access securely.

1. Put the project in a GitHub repository. Keep it private if preferred. Do
   **not** upload `backend/.env`, database passwords, or other credentials.
2. In Render, choose **New → Blueprint**, connect that repository, and deploy
   the detected `render.yaml`.
3. In the Render service's environment settings, provide `MYSQL_HOST`,
   `MYSQL_PORT`, `MYSQL_USER`, and `MYSQL_PASSWORD` from your hosted MySQL
   provider. Use a dedicated database user for this app, not the MySQL root
   account. The blueprint generates `SECRET_KEY` and sets
   `MYSQL_DATABASE=phishing_detector`.
4. Create the `phishing_detector` database and `detections` table on your
   hosted MySQL server using `backend/database/schema.sql` (or its equivalent
   in that provider's SQL console). If the provider created a database for
   you, select it and run only the `CREATE TABLE` statement from the schema.
5. Redeploy after setting environment variables. Wait for `/health` to pass,
   then open the Render service URL. Verify `GET /api/dashboard` returns
   history data; database errors are reported rather than silently ignored.

Do not expose a home computer's MySQL port directly to the internet. Prefer a
managed MySQL provider with encrypted connections and restrict database
network access to the app where the provider and Render plan allow it. Never
put connection credentials in `render.yaml`, GitHub, screenshots, or chat.
Anyone who can reach the public demo can submit URLs, and scanned URLs are
stored in its database; do not scan URLs containing private tokens or personal
information. This is a student demo, not a production threat-intelligence
service.

The Chrome extension currently talks to `http://127.0.0.1:5000`. To use it
with a deployed instance, change that API URL in `extension/popup/popup.js` to
the Render HTTPS URL, and change `host_permissions` in
`extension/manifest.json` to that exact HTTPS origin. Reload the unpacked
extension in Chrome. Avoid broad host permissions.

## API

- `GET /health` — confirms Flask is responding.
- `POST /api/analyze` — accepts `{"url":"https://example.com"}`, predicts a
  class and 0–100 risk score, then stores it in MySQL.
- `GET /api/dashboard` — returns summary counts and the ten most recent scans.

Example request (from PowerShell while Flask is running):

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:5000/api/analyze `
  -Method Post -ContentType "application/json" `
  -Body '{"url":"https://www.example.com"}'
```

If MySQL is not running, the dashboard displays a setup error and the analysis
endpoint returns an error rather than claiming that a scan was saved.

## Test

From the project root, activate the virtual environment if needed, then run:

```powershell
python -m unittest discover -s tests -v
```

Try these sample URLs through the dashboard after training and starting MySQL:

| Sample | Expected demo behavior |
|---|---|
| `https://www.example.com` | Usually Safe |
| `https://docs.python.org/3/` | Usually Safe |
| `https://secure-account-verify-login.example.test/session/confirm?user=1` | Usually Phishing |
| `http://192.0.2.10/account/verify` | Usually Suspicious or Phishing |
| `javascript:alert(1)` | Rejected as an unsupported URL |

These are illustrative tests, not ground-truth security determinations. Model
results can vary if you change the training data or model.

## How it works

1. The dashboard or extension submits URL text to the local Flask API.
2. The detector validates the URL and extracts lexical features such as URL
   length, host structure, HTTPS use, suspicious words, and query presence.
3. A scikit-learn Random Forest estimates a phishing probability. The displayed
   risk score is that probability as a percentage: 0–34 Safe, 35–69
   Suspicious, and 70–100 Phishing.
4. Flask saves the URL, classification, score, and timestamp in MySQL.
5. The dashboard displays counts and recent history.

The feature list is deliberately explainable and small for a student demo.
HTTPS alone does not mean a site is safe, and the classifier does not inspect
page content, redirects, domain age, or live threat feeds.

## Database

`backend/database/schema.sql` creates the `phishing_detector` database and its
`detections` table. Scans are append-only in this demo. Avoid using real
personal or confidential URLs when presenting the project.

## Diagrams

- [System architecture](docs/diagrams/system-architecture.mmd)
- [Detection flow](docs/diagrams/detection-flow.mmd)

The `.mmd` files use Mermaid syntax and can be previewed in a Mermaid-compatible
Markdown viewer.
