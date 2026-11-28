import re

from flask import Blueprint, current_app, request

import app.database as database
from app.content import get_content, get_settings
from app.mail import send_form_email
from app.turnstile import verify_turnstile

api = Blueprint('api', __name__)

EMAIL_PATTERN = re.compile(r'[^@\s]+@[^@\s]+\.[^@\s]+')
# Most item lines one merch order request can have
MAX_ORDER_LINES = 10


@api.route('/standings-headers/')
def get_standings_headers():
	return database.get_standings_headers(get_settings()['standings_sheet'])


@api.route('/standings-data/', methods=['GET'])
def standings_data():
	return database.get_standings_sheet_data(get_settings()['standings_sheet'])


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
		items = {item['name']: item for item in get_content()['merch']['items']}
		# Each line of the form sends one item, size, and quantity, in order (size is "" for one-size items)
		names = request.form.getlist("item")
		sizes = request.form.getlist("size")
		quantities = request.form.getlist("quantity")
		notes = request.form.get("notes", "").strip()

		if not names or not len(names) == len(sizes) == len(quantities):
			raise FormError("Please pick an item.")
		if len(names) > MAX_ORDER_LINES:
			raise FormError(f"Please order at most {MAX_ORDER_LINES} different items per request.")
		if len(notes) > 2000:
			raise FormError("Please keep notes under 2000 characters.")

		lines = []
		for number, (item_name, size, quantity) in enumerate(zip(names, sizes, quantities), 1):
			# Only number the error when there's more than one line to tell apart
			where = f" (item {number})" if len(names) > 1 else ""
			item = items.get(item_name)
			if item is None:
				raise FormError(f"Please pick an item{where}.")
			if item.get('sizes') and size not in item['sizes']:
				raise FormError(f"Please pick a size for the {item['name']}{where}.")
			if not quantity.isdigit() or not 1 <= int(quantity) <= 20:
				raise FormError(f"Please enter a quantity from 1 to 20{where}.")
			size_text = f", size {size}" if item.get('sizes') else ""
			lines.append(f"- {item['name']}{size_text}: {int(quantity)} x {item['price']}")

		body = (f"Name: {name}\nEmail: {email}\n\nItems:\n" + "\n".join(lines) +
				f"\n\nNotes:\n{notes or '(none)'}")
		return "merch", f"Merch order request from {name}", body, email

	return _handle_form(build_email)

