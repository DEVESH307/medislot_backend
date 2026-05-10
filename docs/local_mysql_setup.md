# Local MySQL Setup

This project uses MySQL for the real local run and SQLite only for automated tests.

## 1. Create Database

Open MySQL shell with the password you configured during MySQL installation:

```powershell
mysql -u root -p
```

Then run:

```sql
CREATE DATABASE IF NOT EXISTS medislot_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'medislot_user'@'localhost'
IDENTIFIED BY 'MedislotPass123!';

GRANT ALL PRIVILEGES ON medislot_db.* TO 'medislot_user'@'localhost';
FLUSH PRIVILEGES;
```

You can use another password, but then use the same password in `.env`.

## 2. Create `.env`

Copy `.env.example` to `.env`:

```powershell
Copy-Item E:\scaler\medislot_backend\.env.example E:\scaler\medislot_backend\.env
```

Update the database fields:

```text
DB_ENGINE=django.db.backends.mysql
DB_NAME=medislot_db
DB_USER=medislot_user
DB_PASSWORD=MedislotPass123!
DB_HOST=127.0.0.1
DB_PORT=3306
```

## 3. Run Migrations

```powershell
python E:\scaler\medislot_backend\manage.py migrate
```

## 4. Seed Demo Data

```powershell
python E:\scaler\medislot_backend\manage.py seed_demo_data
```

The command prints demo users and API tokens.

## 5. Start Server

```powershell
python E:\scaler\medislot_backend\manage.py runserver
```

Health check:

```text
GET http://127.0.0.1:8000/api/health/
```

Use this header for protected APIs:

```text
Authorization: Token <token-from-seed-command>
```
