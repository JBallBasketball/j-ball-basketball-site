import os

from flask import Blueprint, render_template, send_from_directory, redirect, request, url_for, current_app

import app.database as database

failed_login_attempts = {}
banned_ips = []

views = Blueprint('views', __name__)


@views.route('/sitemap.xml')
@views.route('/robots.txt')
def sitemap_and_robots():
	return send_from_directory(current_app.static_folder, request.path[1:])


@views.route("/<path:path>.html/", methods=['GET'])
def html_redirect(path):
	return redirect(f"/{path}")


@views.route('/', methods=['GET'])
def index():
	return render_template("index.html")


@views.route('/calendar/', methods=['GET'])
def calendar():
	return render_template("calendar.html")


@views.route('/photos/', methods=['GET'])
def photos():
	return render_template("photos.html")


@views.route('/standings/', methods=['GET'])
def standings():
	return render_template("standings.html")


@views.route('/contact/', methods=['GET'])
def contact():
	return render_template("contact.html")


@views.route('/signup/', methods=['GET'])
def signup():
	return render_template("signup.html")


@views.route('/admin/', methods=['GET'])
def admin():
	if ("auth" in request.args) and database.validate_temp_cred(request.remote_addr, request.args.get("auth")):
		drive_folder_url = "https://drive.google.com/drive/folders/"
		return render_template(
			"admin.html",
			event_photos_folder_url=drive_folder_url + os.environ["EVENT_PHOTOS_FOLDER_ID"],
			sponsors_folder_url=drive_folder_url + os.environ["SPONSORS_FOLDER_ID"],
		)
	return redirect(url_for("views.admin_login"))


@views.route('/admin-login/', methods=['GET'])
def admin_login():
	return render_template("admin-login.html")


@views.route('/admin-login/', methods=['POST'])
def admin_login_post():
	ip = request.remote_addr

	if ip in banned_ips:
		return redirect(url_for("views.admin_login"))

	username = request.form.get("username")
	password = request.form.get("password")

	valid_account_creds = [tuple(login.split(":")) for login in os.environ["ADMIN_LOGINS"].split(",")]
	if (username, password) in valid_account_creds:
		auth_code = database.add_temp_cred(ip)
		return redirect(url_for("views.admin", auth=auth_code))

	if ip not in failed_login_attempts:
		failed_login_attempts[ip] = 0
	failed_login_attempts[ip] += 1

	if failed_login_attempts[ip] > 20:
		banned_ips.append(ip)

	return redirect(url_for("views.admin_login"))
