import smtplib
from email.message import EmailMessage

from flask import current_app


def send_contact_email(name, email, message):
	config = current_app.config

	msg = EmailMessage()
	msg['Subject'] = f'J-Ball website message from {name}'
	msg['From'] = config['MAIL_USERNAME']
	msg['To'] = config['MAIL_RECIPIENT']
	msg['Reply-To'] = email
	msg.set_content(f'Name: {name}\nEmail: {email}\n\n{message}')

	with smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=10) as smtp:
		smtp.login(config['MAIL_USERNAME'], config['MAIL_APP_PASSWORD'])
		smtp.send_message(msg)
