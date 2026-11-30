# SecureBank

SecureBank is a Flask banking demo with separate customer and administrator dashboards. The web app can run on your computer and connect to a hosted database.

## Architecture Overview

```mermaid
flowchart TD
    UI[User Interface (Jinja2 + Bootstrap)] -->|HTTP| Routes[Blueprint Routes]
    Routes --> Services[Service Layer (business logic)]
    Services --> Repos[Repository / Model Layer]
    Repos --> DB[(Database)]
    Services --> Audit[AuditLog Service]
```

## ER Diagram

```mermaid
erDiagram
    USER ||--o{ ACCOUNT : "owns"
    ACCOUNT ||--o{ TRANSACTION : "has"
    USER ||--o{ AUDIT_LOG : "triggers"
    USER {
        int id PK
        string email UQ
        string phone
        string password_hash
        string role
        datetime created_at
    }
    ACCOUNT {
        int id PK
        int user_id FK
        string account_number UQ
        string type
        numeric balance
        string status
        datetime created_at
    }
    TRANSACTION {
        int id PK
        uuid reference_id UQ
        int account_id FK
        string type
        numeric amount
        numeric balance_after
        string status
        datetime created_at
    }
    AUDIT_LOG {
        int id PK
        int user_id FK
        string action
        string ip_address
        json payload
        datetime timestamp
    }
```

## Preview the dashboards without a database

Open `dashboard-preview/index.html` in a browser to see the customer dashboard.
Use **Admin Dashboard** to switch views. Keep the folder together when copying
it. In **Open Account**, choose the selected customer or enter a new customer name.
Use **Customer profile** to switch between customers. Admins can edit a customer's
name from any of their accounts. Account numbers, balances, and history stay linked
to the same customer when their name changes.

Both views share balances, transactions, and activity at the same browser address.
Browser storage retains existing records across upgrades and reloads. Keep the
same browser profile and address or offline file path to reuse them. Clearing
site data removes these records. Each operation saves accounts and history together
in a single browser storage entry. Browsers with Web Locks serialize changes across
tabs. This storage is scoped to the browser and does not provide server-side
authentication, cross-device sync, or database-grade durability.

To run the same preview with Flask on Windows, use PowerShell from the project
directory. If Flask is already installed in `.venv`, run only the last command.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install "Flask>=2.3,<3.0"
.\.venv\Scripts\python.exe -m flask --app preview run
```

Open [http://127.0.0.1:5000/](http://127.0.0.1:5000/) and switch between customer
and admin views. This mode requires no login, database, or `.env` settings. The full app uses the hosted setup below.

## Run locally with hosted PostgreSQL

Use Python 3.11 or newer and a hosted PostgreSQL database. The database user
needs permission to create tables for first-time setup.

From the project directory, create a virtual environment and install the dependencies.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -c 'import secrets; print(secrets.token_hex(32))'
```

On Windows PowerShell, use `py -m venv .venv`,
`.venv\Scripts\Activate.ps1`, and `Copy-Item .env.example .env`.

Set `DATABASE_URL` in `.env` to your provider's PostgreSQL connection URI.
Keep the provider's SSL options and use a direct connection URI when the provider
offers one. Set `SECRET_KEY` to the generated value. Keep `.env` private.

```bash
python -m flask --app wsgi init-db
python -m flask --app wsgi create-admin
python -m flask --app wsgi run
```

Open [http://127.0.0.1:5000/](http://127.0.0.1:5000/). Sign in with the
administrator you created or use the registration page to create a customer.
On subsequent runs, start Flask with the last command. Data stays in the hosted
database.

For sample accounts and transactions, run `python seed.py` against a separate,
empty hosted demo database in place of `create-admin`. The script prints the
generated credentials and refuses to seed an existing dataset.
