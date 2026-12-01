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

Admins and technicians can use `POST /api/warehouse/load/` with `location`, `number`, `barcode`, `product_name`, and `quantity`. Unload uses `POST /api/warehouse/unload/` with `location` and the currently displayed `pallet_id`. Each write records a movement in the same transaction as the inventory change. Occupied locations, duplicate active identifiers, and stale unload requests return HTTP 409. SQLite lock contention returns HTTP 503 so the caller can refresh and retry. The service uses Django row locks on databases that support them.

- `GET /api/shuttle/` returns the database-backed identifier, status, and battery to all authenticated roles.
- `GET /api/dashboard/` is available to auditors and admins. It returns inventory and seven IST calendar days. Today uses current stock. Earlier dates use end-of-day counts reconstructed from later load and unload events. Stock and movements are read from one transaction snapshot.
- Admins use `GET /api/users/` to list accounts, `POST /api/users/` to create an auditor or technician, and `PATCH /api/users/<id>/` to change role or access status. `POST /api/users/<id>/reset-password/` replaces a password. Password reset and deactivation revoke tokens. Administrator accounts are protected from changes through these endpoints.

## PythonAnywhere deployment

The [hosted API](https://mihirpanchal.pythonanywhere.com/health/) uses PythonAnywhere's free web worker and a SQLite file in the account's persistent home directory. SQLite uses database-level locking, so overlapping writes can return a retryable error. Use the web app's actual hostname and the exact [Cloudflare UI](https://rough-sun-7519.mp06121.workers.dev/) origin in the configuration below.

From a PythonAnywhere Bash console, clone the public API repository into `~/warehouse-api`. Create a Python 3.13 virtualenv named `warehouse-api` and install dependencies:

```sh
mkvirtualenv --python=python3.13 warehouse-api
cd ~/warehouse-api
python -m pip install -r requirements.txt python-dotenv
mkdir -p ~/warehouse-data
```

Create `~/.warehouse-api.env` outside the Git checkout. Restrict it to your account with `chmod 600 ~/.warehouse-api.env`. Use the following keys with your own hostnames and a randomly generated secret:

```dotenv
DJANGO_DEBUG=false
DJANGO_SECRET_KEY='replace-with-a-private-random-value'
DJANGO_ALLOWED_HOSTS=your-account.pythonanywhere.com
CORS_ALLOWED_ORIGINS=https://your-project.workers.dev
SQLITE_PATH=/home/your-account/warehouse-data/warehouse.sqlite3
```

In the same Bash console, run:

```sh
set -a
source ~/.warehouse-api.env
set +a
python manage.py migrate --noinput

export EVAL_ADMIN_USERNAME=demo_admin EVAL_AUDITOR_USERNAME=demo_auditor EVAL_TECHNICIAN_USERNAME=demo_technician
read -rsp 'Admin password: ' EVAL_ADMIN_PASSWORD; echo
read -rsp 'Auditor password: ' EVAL_AUDITOR_PASSWORD; echo
read -rsp 'Technician password: ' EVAL_TECHNICIAN_PASSWORD; echo
export EVAL_ADMIN_PASSWORD EVAL_AUDITOR_PASSWORD EVAL_TECHNICIAN_PASSWORD
python manage.py seed_demo
unset EVAL_ADMIN_PASSWORD EVAL_AUDITOR_PASSWORD EVAL_TECHNICIAN_PASSWORD
```

Use a distinct disposable password of 12–128 characters with no whitespace for each account. In the **Web** tab, create a Python 3.13 app with **Manual configuration**, select the `warehouse-api` virtualenv, and put this in the WSGI file linked from that tab:

```python
import sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path.home() / ".warehouse-api.env", override=True)
sys.path.insert(0, str(Path.home() / "warehouse-api"))

from config.wsgi import application
```

Enable the provider's HTTPS redirect, reload the app, and check `/health/`. After the UI is published, confirm its exact origin in `CORS_ALLOWED_ORIGINS`, reload, and verify browser login. Check that the app expiry shown in the Web tab covers the review period.

[PythonAnywhere Django deployment](https://help.pythonanywhere.com/pages/DeployExistingDjangoProject/) · [Environment variables](https://help.pythonanywhere.com/pages/EnvironmentVariables/)
