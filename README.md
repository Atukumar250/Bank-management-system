# SecureBank

SecureBank is a **production‑grade** banking web application built with **Python 3.11**, **Flask**, and a clean layered architecture.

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

## Quick Start (Development)

```bash
# Clone the repo and cd into it
git clone <repo-url>
cd securebank

# Create a virtual environment (optional but recommended)
python -m venv .venv
source .venv/bin/activate   # on Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables (copy from .env.example)
copy .env.example .env   # Windows

# Initialise the database
flask db upgrade

# Seed demo data
python seed.py

# Run the application
flask run
```

The app will be available at `http://127.0.0.1:5000/`.

## Default Credentials (Demo)

| Role   | Email               | Password |
|--------|---------------------|----------|
| Admin  | admin@example.com   | Admin123! |
| Customer 1 | alice@example.com | Customer123! |
| Customer 2 | bob@example.com   | Customer123! |
| Customer 3 | carol@example.com | Customer123! |

## Available Scripts

- `flask run` – start development server.
- `flask db migrate && flask db upgrade` – create/apply migrations.
- `pytest` – run all tests.
- `docker compose up --build` – run the app with PostgreSQL in Docker.

## Testing

```bash
pytest --cov=securebank
```

Coverage of the service layer should be **≥ 80 %**.

## Security Features

- CSRF protection on all state‑changing forms.
- Secure, HttpOnly, SameSite cookies.
- Content Security Policy, X‑Frame‑Options, X‑Content‑Type‑Options.
- Rate limiting on login and transaction endpoints.
- All secrets loaded from environment variables.
- Money stored as `Decimal`/`Numeric(14,2)` – never as float.

## Future Enhancements

- Replace SQLite with PostgreSQL in production.
- Add email verification and password reset workflows.
- Integrate external payment gateways.
- Implement a RESTful API alongside the web UI.
- Expand audit logging with tamper‑evidence (append‑only log storage).
