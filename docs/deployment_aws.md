# AWS Deployment Guide

This is the deployment design to describe in the project report.

## Target Architecture

```text
Client / Postman
   |
HTTPS
   |
Application Load Balancer
   |
EC2 / Elastic Beanstalk / ECS running Django + Gunicorn
   |
Amazon RDS MySQL
```

Optional supporting services:

- CloudWatch Logs for application logs
- Secrets Manager or Parameter Store for environment variables
- S3 or a reverse proxy for static files
- ElastiCache Redis if slot search caching is added later

## Recommended Components

- **EC2 or Elastic Beanstalk**: runs the Django API service.
- **RDS MySQL**: stores users, doctors, schedules, slots, bookings, queue counters, waitlist entries, and analytics data.
- **Application Load Balancer**: terminates HTTPS and forwards traffic to the app.
- **Security Groups**:
  - ALB allows inbound `443`.
  - App server allows inbound only from ALB.
  - RDS allows inbound `3306` only from the app server security group.
- **CloudWatch**: stores app logs and deployment logs.

## Environment Variables

Use [.env.production.example](</E:/scaler/medislot_backend/.env.production.example>) as the base.

Important production values:

```text
DJANGO_SETTINGS_MODULE=config.production_settings
DJANGO_SECRET_KEY=<long-random-secret>
DJANGO_ALLOWED_HOSTS=<api-domain-or-load-balancer-dns>
DJANGO_CSRF_TRUSTED_ORIGINS=https://<api-domain>
DB_HOST=<rds-endpoint>
DB_USER=<rds-user>
DB_PASSWORD=<rds-password>
```

Do not commit real production secrets.

## Deployment Commands

Install dependencies:

```bash
pip install -r requirements.txt
```

Run migrations:

```bash
python manage.py migrate --settings=config.production_settings
```

Collect static files:

```bash
python manage.py collectstatic --noinput --settings=config.production_settings
```

Run app server:

```bash
gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3
```

## Docker Option

Build:

```bash
docker build -t medislot-backend .
```

Run with production environment variables:

```bash
docker run --env-file .env.production -p 8000:8000 medislot-backend
```

## Verification

Health check:

```text
GET /api/health/
```

Expected:

```json
{
  "status": "ok",
  "service": "MediSlot Backend",
  "message": "API is running"
}
```

Admin analytics smoke check:

```text
GET /api/analytics/summary/
Authorization: Token <admin-token>
```
