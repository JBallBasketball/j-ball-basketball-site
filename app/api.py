import re

from flask import Blueprint, current_app, request

import app.database as database
from app.mail import send_contact_email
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


@api.route("/contact/", methods=['POST'])
def contact():
	# Hidden "website" field: real visitors leave it empty, spam bots usually fill it in
	if request.form.get("website"):
		return {"success": True}, 200

	name = request.form.get("name", "").strip()
	email = request.form.get("email", "").strip()
	message = request.form.get("message", "").strip()

	if not (name and email and message) \
			or len(name) > 200 or len(message) > 5000 \
			or "\n" in name or not EMAIL_PATTERN.fullmatch(email):
		return {"success": False, "error": "Please fill in your name, a valid email, and a message."}, 400

	# Cloudflare Turnstile adds this token to the form once it decides the visitor isn't a bot
	try:
		is_human = verify_turnstile(request.form.get("cf-turnstile-response"))
	except Exception:
		current_app.logger.exception("Failed checking Turnstile token")
		is_human = False
	if not is_human:
		return {"success": False, "error": "Please complete the verification check and try again."}, 400

	try:
		send_contact_email(name, email, message)
	except Exception:
		current_app.logger.exception("Failed sending contact form email")
		return {"success": False, "error": "Sorry, your message couldn't be sent. Please email us directly."}, 500

	return {"success": True}, 200


@api.route("/update-events/", methods=['POST'])
def update_events():
	if "auth" not in request.args:
		print("Unauthorized event post attempt: No auth param!")
		return {"success": False}, 401

	if not database.validate_temp_cred(request.remote_addr, request.args.get("auth")):  # 1 hour
		print("Unauthorized event post attempt: Invalid auth param!")
		return {"success": False}, 401

	database.update_events()

	return {"success": True}, 200


@api.route("/update-sponsors/", methods=['POST'])
def update_sponsors():
	if "auth" not in request.args:
		print("Unauthorized event post attempt: No auth param!")
		return {"success": False}, 401

	if not database.validate_temp_cred(request.remote_addr, request.args.get("auth")):  # 1 hour
		print("Unauthorized event post attempt: Invalid auth param!")
		return {"success": False}, 401

	database.update_sponsors()

	return {"success": True}, 200


@api.route("/check-login-validity/", methods=['GET'])
def check_login_validity():
	if "auth" not in request.args:
		print("Unauthorized event post attempt: No auth param!")
		return {"success": False}, 400

	if not database.validate_temp_cred(request.remote_addr, request.args.get("auth")):  # 1 hour
		print("Unauthorized event post attempt: Invalid auth param!")
		return {"success": False}, 401

	return {"success": True}, 200
