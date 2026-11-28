import re

from flask import Blueprint, current_app, request

import app.database as database
from app.auth import admin_required
from app import load_content
from app.mail import send_form_email
from app.turnstile import verify_turnstile

api = Blueprint('api', __name__)

EMAIL_PATTERN = re.compile(r'[^@\s]+@[^@\s]+\.[^@\s]+')


@api.route('/standings-headers/')
def get_standings_headers():
	return database.get_standings_headers()


@api.route('/standings-data/', methods=['GET'])
def standings_data():
	return database.get_standings_sheet_data()


@api.route("/get-all-events/", methods=['GET'])
def get_all_events():
	return database.get_all_events()


@api.route("/get-sponsors/", methods=['GET'])
def get_sponsors():
	return database.get_sponsors()


class FormError(Exception):
	"""A problem with a form submission, with a message that's safe to show the visitor"""


def _require_sender():
	"""Checks the name and email fields every form has, and returns them"""
	name = request.form.get("name", "").strip()
	email = request.form.get("email", "").strip()
	if not (name and email) or len(name) > 200 or "\n" in name or not EMAIL_PATTERN.fullmatch(email):
		raise FormError("Please fill in your name and a valid email.")
	return name, email


def _check_turnstile():
	# Cloudflare Turnstile adds this token to the form once it decides the visitor isn't a bot
	try:
		is_human = verify_turnstile(request.form.get("cf-turnstile-response"))
	except Exception:
		current_app.logger.exception("Failed checking Turnstile token")
		is_human = False
	if not is_human:
		raise FormError("Please complete the verification check and try again.")


def _handle_form(build_email):
	"""Shared flow for the public forms: spam checks, then build_email() returns (tag, subject, body, reply_to)
	for send_form_email, raising FormError if the visitor's input is invalid"""
	# Hidden "website" field: real visitors leave it empty, spam bots usually fill it in
	if request.form.get("website"):
		return {"success": True}, 200

	try:
		email_args = build_email()
		_check_turnstile()
	except FormError as error:
		return {"success": False, "error": str(error)}, 400

	try:
		send_form_email(*email_args)
	except Exception:
		current_app.logger.exception("Failed sending %s form email", email_args[0])
		return {"success": False, "error": "Sorry, your message couldn't be sent. Please email us directly."}, 500

	return {"success": True}, 200


@api.route("/contact/", methods=['POST'])
def contact():
	def build_email():
		name, email = _require_sender()
		message = request.form.get("message", "").strip()
		if not message or len(message) > 5000:
			raise FormError("Please fill in your name, a valid email, and a message.")
		return "contact", f"Contact form submission from {name}", f"Name: {name}\nEmail: {email}\n\n{message}", email

	return _handle_form(build_email)


@api.route("/merch/", methods=['POST'])
def merch():
	def build_email():
		name, email = _require_sender()
		items = {item['name']: item for item in load_content()['merch']['items']}
		item = items.get(request.form.get("item", ""))
		size = request.form.get("size", "")
		quantity = request.form.get("quantity", "")
		notes = request.form.get("notes", "").strip()

		if item is None:
			raise FormError("Please pick an item.")
		if item.get('sizes') and size not in item['sizes']:
			raise FormError(f"Please pick a size for the {item['name']}.")
		if not quantity.isdigit() or not 1 <= int(quantity) <= 20:
			raise FormError("Please enter a quantity from 1 to 20.")
		if len(notes) > 2000:
			raise FormError("Please keep notes under 2000 characters.")

		size_line = f"Size: {size}\n" if item.get('sizes') else ""
		body = (f"Name: {name}\nEmail: {email}\n\nItem: {item['name']}\n{size_line}Quantity: {quantity}\n"
				f"\nNotes:\n{notes or '(none)'}")
		return "merch", f"Merch order request from {name}", body, email

	return _handle_form(build_email)


@api.route("/update-events/", methods=['POST'])
@admin_required
def update_events():
	database.update_events()
	return {"success": True}, 200


@api.route("/update-sponsors/", methods=['POST'])
@admin_required
def update_sponsors():
	database.update_sponsors()
	return {"success": True}, 200
