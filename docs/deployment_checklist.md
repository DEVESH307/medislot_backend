# Deployment Checklist

Use this checklist before presenting or deploying the project.

## Code Readiness

- Run `python manage.py check`.
- Run `python manage.py test apps.accounts apps.doctors apps.appointments apps.analytics apps.core --settings=config.test_settings`.
- Run `python manage.py makemigrations --check --dry-run --settings=config.test_settings`.
- Confirm `.env` is not committed with real secrets.
- Confirm `DEBUG=False` in production.

## Database

- Create production MySQL database.
- Create a least-privilege MySQL user for the app.
- Run `python manage.py migrate --settings=config.production_settings`.
- Do not run `seed_demo_data` in production unless demo data is explicitly required.

## Security

- Use HTTPS.
- Store secrets in environment variables, Parameter Store, or Secrets Manager.
- Restrict RDS access to the app server security group.
- Restrict admin panel access where possible.
- Use strong admin passwords.
- Rotate tokens if demo tokens were exposed.

## Runtime

- Run Django behind Gunicorn.
- Put Gunicorn behind a load balancer or reverse proxy.
- Send logs to CloudWatch or another log system.
- Configure health checks against `/api/health/`.
- Keep database backups enabled.

## Report Evidence

Capture screenshots of:

- Successful health check
- Successful login
- Doctor list API
- Slot search API
- Booking API
- Waitlist API
- Analytics summary API
- Database tables in MySQL
