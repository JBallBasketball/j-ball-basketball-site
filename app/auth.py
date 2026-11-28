"""Admin login through Google sign-in.

Google confirms who the person is; we only let them in if their email is in ADMIN_EMAILS.
The login is kept in Flask's session cookie, which is signed with SECRET_KEY (so it can't be forged)
and HttpOnly (so page scripts can't read it).
"""
import time
from functools import wraps

from authlib.integrations.flask_client import OAuth, OAuthError
from flask import Blueprint, current_app, redirect, render_template, request, session, url_for

auth = Blueprint('auth', __name__)

oauth = OAuth()
# Reads GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET from the app config
oauth.register(
	'google',
	server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
	client_kwargs={'scope': 'openid email'},
)


def _admin_emails():
	return {email.strip().lower() for email in current_app.config['ADMIN_EMAILS'].split(',') if email.strip()}


def current_admin():
	"""Returns the signed-in admin's email, or None if nobody valid is signed in"""
	email = session.get('admin_email')
	login_time = session.get('admin_login_time')
	if not email or not login_time:
		return None

	# Checked on every request, rather than trusting the cookie's own expiry, so the login lasts
	# exactly this long, and taking someone out of ADMIN_EMAILS locks them out right away
	if time.time() - login_time > current_app.config['PERMANENT_SESSION_LIFETIME'].total_seconds():
		return None
	if email not in _admin_emails():
		return None
	return email


def admin_required(view):
	"""Lets only signed-in admins through: pages redirect to the login page, API calls get a 401"""

	@wraps(view)
	def wrapper(*args, **kwargs):
		if current_admin():
			return view(*args, **kwargs)
		if request.path.startswith('/api/'):
			return {"success": False, "error": "Not signed in"}, 401
		return redirect(url_for('auth.login'))

	return wrapper


@auth.route('/admin-login/', methods=['GET'])
def login():
	if current_admin():
		return redirect(url_for('admin.dashboard'))
	return render_template("admin-login.html", error=session.pop('login_error', None))


@auth.route('/admin-login/', methods=['POST'])
def start_google_login():
	# prompt=select_account lets people with several Google accounts pick the admin one
	return oauth.google.authorize_redirect(url_for('auth.google_callback', _external=True), prompt='select_account')


@auth.route('/admin-login/callback/', methods=['GET'])
def google_callback():
	try:
		# Also checks the state and nonce, so this can't be a replayed or forged response
		user = oauth.google.authorize_access_token()['userinfo']
	except OAuthError as error:
		current_app.logger.warning("Google sign-in failed: %s", error)
		session['login_error'] = "Google sign-in didn't finish. Please try again."
		return redirect(url_for('auth.login'))

	email = user.get('email', '').lower()
	if not user.get('email_verified') or email not in _admin_emails():
		current_app.logger.warning("Admin login refused for %s", email)
		session['login_error'] = f"{email} isn't an admin account."
		return redirect(url_for('auth.login'))

	session.clear()
	session['admin_email'] = email
	session['admin_login_time'] = time.time()
	session.permanent = True
	return redirect(url_for('admin.dashboard'))


@auth.route('/admin-logout/', methods=['POST'])
def logout():
	session.clear()
	return redirect(url_for('auth.login'))
