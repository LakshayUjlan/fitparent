# FitParent — backend (Django REST)

Fitness coaching API for parents and older adults: safe exercise selection by injury,
AI-generated sessions (Gemini), weekly plans, pain/recovery logging, and YOLO-based
home-equipment scanning.

## Run it (Windows)

```powershell
cd fitparent
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt        # drop the ultralytics line if you don't need the scanner
copy .env.example .env                 # then put your GEMINI_API_KEY in .env
python manage.py migrate
python manage.py seed_exercises        # loads 873 exercises
python manage.py createsuperuser       # optional, for /admin
python manage.py runserver 0.0.0.0:8000
```

`0.0.0.0` matters: it lets your phone (on the same Wi-Fi) reach the server.
If Windows asks about the firewall for Python, allow it on private networks.

No `DB_NAME` in `.env` → SQLite (zero setup). Set the `DB_*` values and
`pip install "psycopg[binary]"` to use Postgres.

## API

| Area | Endpoints |
|---|---|
| Users | `POST users/register/`, `POST users/login/`, `GET/PATCH users/profile/`, `POST users/token/refresh/` |
| Coach | `POST coach/smart/` (intent → workout / week plan / schedule), `POST coach/message/`, `GET coach/workout-plan/` |
| Workouts | `POST workouts/session/start/`, `POST workouts/session/log-exercise/`, `POST workouts/session/<id>/complete/`, `GET workouts/session/history/`, `POST workouts/scan-equipment/` |
| Health | `POST health/pain/log/`, `POST health/recovery/log/`, `GET health/progress-summary/` |

AI responses include `"source": "ai"` or `"fallback"` so you can tell when Gemini
wasn't reached; the reason is logged in the server console.

Smoke test: `set FP_USER=you` / `set FP_PASS=...` then `python test_smart.py`.
