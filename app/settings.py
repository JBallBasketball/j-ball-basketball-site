from os import environ

SECRET_KEY = environ.get('SECRET_KEY')

# Contact form email (Gmail account + App Password: https://myaccount.google.com/apppasswords)
MAIL_USERNAME = environ.get('MAIL_USERNAME')
MAIL_APP_PASSWORD = environ.get('MAIL_APP_PASSWORD')
MAIL_RECIPIENT = environ.get('MAIL_RECIPIENT', 'jballbasketball@gmail.com')
