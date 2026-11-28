import requests as req
from flask import current_app

VERIFY_URL = 'https://challenges.cloudflare.com/turnstile/v0/siteverify'


def verify_turnstile(token):
	"""Asks Cloudflare whether the Turnstile token from the contact form is from a real visitor"""
	if not token:
		return False

	response = req.post(VERIFY_URL, data={
		'secret': current_app.config['TURNSTILE_SECRET_KEY'],
		'response': token,
	}, timeout=10)
	result = response.json()

	if not result.get('success'):
		current_app.logger.warning("Turnstile check failed: %s", result.get('error-codes'))
	return result.get('success', False)
