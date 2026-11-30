# Warehouse API

Django REST Framework project. The initial scaffold was checked with Python 3.13.

```sh
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate --noinput
python manage.py seed_demo
python manage.py check
python manage.py runserver 127.0.0.1:8000 --noreload
```

Check readiness at `/health/`. Export values from `.env.example` as needed. SQLite defaults to `db.sqlite3`.


Before seeding, export the six `EVAL_*` variables listed in `.env.example` with distinct local usernames and disposable passwords. The command creates or updates the three designated demo accounts and rejects usernames owned by other accounts.

Login at `POST /api/auth/login/` with a JSON username and password. Pass the issued token as `Authorization: Token <token>` to `GET /api/auth/me/` and `POST /api/auth/logout/`. Django stores hashed passwords. DRF issues one token per user, so logging out revokes it for every session of that account.

`seed_demo` initializes the 25 map positions, one shuttle, and five synthetic pallets with matching load events. A1 is the transfer point, and a database constraint prevents storing pallets there. The seeded shuttle marks initialization, so rerunning the command preserves stock and history. Synthetic load dates are relative to the first seed date in Asia/Kolkata.

All authenticated roles can read the ordered map and pallet details at `GET /api/warehouse/`.
