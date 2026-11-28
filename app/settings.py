from datetime import timedelta
from os import environ

# Which deployment this is. Vercel sets VERCEL_ENV to "production" for jballbasketball.com and "preview"
# for every other deployment, including stage.jballbasketball.com. Locally it isn't set.
ENVIRONMENT = environ.get('VERCEL_ENV', 'development')
IS_PRODUCTION = ENVIRONMENT == 'production'

# Signs the session cookie that keeps admins logged in. Must be long and random:
# python3 -c "import secrets; print(secrets.token_hex(32))"
SECRET_KEY = environ.get('SECRET_KEY')

# Admin login: Google sign-in, only for the comma separated accounts in ADMIN_EMAILS
GOOGLE_CLIENT_ID = environ.get('GOOGLE_OAUTH_CLIENT_ID')
GOOGLE_CLIENT_SECRET = environ.get('GOOGLE_OAUTH_CLIENT_SECRET')
ADMIN_EMAILS = environ.get('ADMIN_EMAILS', '')
PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
# Biggest request body Flask accepts (Vercel's own limit is 4.5 MB). Admin image uploads are the largest.
MAX_CONTENT_LENGTH = 5 * 1024 * 1024
# Lax: the browser won't send the cookie with POSTs from other sites, which stops them from
# pressing the admin buttons on a signed-in admin's behalf
SESSION_COOKIE_SAMESITE = 'Lax'
# Only send the cookie over HTTPS on Vercel (VERCEL is set there); local development is plain HTTP
SESSION_COOKIE_SECURE = bool(environ.get('VERCEL'))

# Contact + merch form email (Gmail account + App Password: https://myaccount.google.com/apppasswords)
MAIL_USERNAME = environ.get('MAIL_USERNAME')
MAIL_APP_PASSWORD = environ.get('MAIL_APP_PASSWORD')
# Where form emails go is an admin setting now; MAIL_RECIPIENT is only its default (see content.py)

# Cloudflare Turnstile spam check on the contact form (https://dash.cloudflare.com/?to=/:account/turnstile)
TURNSTILE_SITE_KEY = environ.get('TURNSTILE_SITE_KEY')
TURNSTILE_SECRET_KEY = environ.get('TURNSTILE_SECRET_KEY')
