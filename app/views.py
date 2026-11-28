import os

from flask import Blueprint, render_template, send_from_directory, redirect, request, current_app

from app.auth import admin_required, current_admin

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


@views.route('/merch/', methods=['GET'])
def merch():
	return render_template("merch.html")


@views.route('/admin/', methods=['GET'])
@admin_required
def admin():
	drive_folder_url = "https://drive.google.com/drive/folders/"
	return render_template(
		"admin.html",
		admin_email=current_admin(),
		event_photos_folder_url=drive_folder_url + os.environ["EVENT_PHOTOS_FOLDER_ID"],
		sponsors_folder_url=drive_folder_url + os.environ["SPONSORS_FOLDER_ID"],
	)
