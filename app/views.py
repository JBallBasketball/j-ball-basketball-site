from flask import Blueprint, render_template, send_from_directory, redirect, request

from app import PUBLIC_DIR
from app.api import MAX_ORDER_LINES

views = Blueprint('views', __name__)


# On Vercel the CDN serves these from public/ before a request reaches Flask; this is for local development
@views.route('/sitemap.xml')
@views.route('/robots.txt')
def sitemap_and_robots():
	return send_from_directory(PUBLIC_DIR, request.path[1:])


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
	return render_template("merch.html", max_order_lines=MAX_ORDER_LINES)

