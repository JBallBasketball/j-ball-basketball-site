import smtplib
from email.message import EmailMessage

from flask import current_app

from app.content import get_content

SUBJECT_PREFIXES = {'preview': '[STAGING] ', 'development': '[LOCAL] '}


def tagged_address(address, tag):
	"""jballbasketball@gmail.com + "merch" -> jballbasketball+merch@gmail.com

	Gmail delivers these to the normal inbox, but the tag lets a filter label each form's messages.
	"""
	local, domain = address.rsplit('@', 1)
	return f'{local}+{tag}@{domain}'


def send_form_email(tag, subject, body, reply_to):
	"""Emails a form submission to the recipient on the admin Settings tab, tagged with the form's name
	(e.g. "contact")"""
	config = current_app.config
	content = get_content()
	# Falls back to the public email if neither the setting nor MAIL_RECIPIENT is set
	recipient = content['settings']['mail_recipient'] or content['contact']['email']

	# Mark test submissions so they can't be mistaken for real ones in the shared inbox
	prefix = SUBJECT_PREFIXES.get(config['ENVIRONMENT'], '')

	msg = EmailMessage()
	msg['Subject'] = prefix + subject
	msg['From'] = config['MAIL_USERNAME']
	msg['To'] = tagged_address(recipient, tag)
	msg['Reply-To'] = reply_to
	msg.set_content(body)

	with smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=10) as smtp:
		smtp.login(config['MAIL_USERNAME'], config['MAIL_APP_PASSWORD'])
		smtp.send_message(msg)
