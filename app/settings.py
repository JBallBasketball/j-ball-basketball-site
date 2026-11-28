from os import environ

SECRET_KEY = environ.get('SECRET_KEY')

# Contact form email (Gmail account + App Password: https://myaccount.google.com/apppasswords)
MAIL_USERNAME = environ.get('MAIL_USERNAME')
MAIL_APP_PASSWORD = environ.get('MAIL_APP_PASSWORD')
MAIL_RECIPIENT = environ.get('MAIL_RECIPIENT', 'jballbasketball@gmail.com')

# Cloudflare Turnstile spam check on the contact form (https://dash.cloudflare.com/?to=/:account/turnstile)
TURNSTILE_SITE_KEY = environ.get('TURNSTILE_SITE_KEY')
TURNSTILE_SECRET_KEY = environ.get('TURNSTILE_SECRET_KEY')
