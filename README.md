# HELP HUB – Complete Project

A responsive community help portal built with Python Flask and SQLAlchemy.

## Features
- Registration, login, logout and hashed passwords
- Seeker, volunteer and both account roles
- Post help requests and volunteer offers
- Browse and filter requests by area/category
- Suggested matching prioritises same area and relevant categories
- Volunteers can respond; request owners accept/decline
- Mark accepted help as completed
- Private message thread after acceptance
- Admin view and account activation/deactivation
- SQLite default; optional MySQL database support

## Run
1. Install Python 3.10+.
2. Open terminal in this folder.
3. Create environment: `python -m venv venv`
4. Activate it: Windows `venv\\Scripts\\activate`; macOS/Linux `source venv/bin/activate`
5. Install: `pip install -r requirements.txt`
6. Copy `.env.example` to `.env`, then change SECRET_KEY and ADMIN_PASSWORD.
7. Run: `python app.py`
8. Visit http://127.0.0.1:5000

SQLite tables are created automatically. For MySQL, create a database and set DATABASE_URL in `.env` to:
`mysql+pymysql://username:password@localhost/helphub?charset=utf8mb4`

Create the admin account after setting environment variables:
`flask --app app create-admin`
Then sign in and visit `/admin`.

## Notes
Matching is a simple rule-based suggestion, not a trained AI model. Area matching depends on the text entered by users. This demo needs production hardening before public launch: CSRF protection, email/phone verification, password reset, rate limiting, HTTPS, moderation, backups and privacy policy. Do not share sensitive personal information. For life-threatening emergencies, contact emergency services directly; HELP HUB is not an emergency dispatch service.
