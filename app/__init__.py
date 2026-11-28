import datetime
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, request
from werkzeug.middleware.proxy_fix import ProxyFix

# Files Vercel serves straight from its CDN, without running Flask (see README: Deployment)
PUBLIC_DIR = Path(__file__).parent.parent / 'public'


def create_app():
	# Static files live in public/static/ so Vercel's CDN serves /static/... directly. Flask only serves them in
	# local development, and url_for('static', ...) still builds the same /static/... URLs either way.
	app = Flask(__name__, static_folder=PUBLIC_DIR / 'static')

	load_dotenv()
	app.config.from_pyfile('settings.py')

	# Vercel serves the site over HTTPS but passes requests on to Flask as HTTP. This makes Flask trust
	# Vercel's X-Forwarded-Proto header, so links it builds (like the Google sign-in callback) use https://
	app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1)

	from .content import get_content
	from .formatting import image_url, render_markdown

	app.add_template_filter(render_markdown, 'markdown')
	app.add_template_global(image_url)

	@app.context_processor
	def inject_globals():
		return {
			# Admin-edited content (content.yaml + saved changes), as content.<section>.<field>
			'content': get_content(),
			'current_year': datetime.date.today().year,
		}

	@app.after_request
	def keep_out_of_search_engines(response):
		# Staging (and local) shouldn't show up in search results at all, and neither should the admin pages.
		# This header is what actually keeps a page out of Google; robots.txt only stops crawling, which would
		# hide this header from Google, so robots.txt deliberately doesn't block these pages.
		if not app.config['IS_PRODUCTION'] or request.blueprint in ('auth', 'admin'):
			response.headers['X-Robots-Tag'] = 'noindex, nofollow'
		return response

	from .auth import auth, oauth
	oauth.init_app(app)

	with app.app_context():
		from .views import views
		app.register_blueprint(views, url_prefix='/')

		from .api import api
		app.register_blueprint(api, url_prefix='/api/')

		from .admin import admin
		app.register_blueprint(admin, url_prefix='/')

		app.register_blueprint(auth, url_prefix='/')

	return app
