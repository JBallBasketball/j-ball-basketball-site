import datetime
from pathlib import Path

import yaml
from dotenv import load_dotenv
from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

CONTENT_FILE = Path(__file__).parent / 'content.yaml'


def load_content():
	with open(CONTENT_FILE) as fp:
		return yaml.safe_load(fp)


def create_app():
	app = Flask(__name__)

	load_dotenv()
	app.config.from_pyfile('settings.py')

	# Vercel serves the site over HTTPS but passes requests on to Flask as HTTP. This makes Flask trust
	# Vercel's X-Forwarded-Proto header, so links it builds (like the Google sign-in callback) use https://
	app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1)

	content = load_content()

	@app.context_processor
	def inject_globals():
		# Re-read content.yaml on every request while developing so edits show up on refresh
		return {
			'content': load_content() if app.debug else content,
			'current_year': datetime.date.today().year,
		}

	from .auth import auth, oauth
	oauth.init_app(app)

	with app.app_context():
		from .views import views
		app.register_blueprint(views, url_prefix='/')

		from .api import api
		app.register_blueprint(api, url_prefix='/api/')

		app.register_blueprint(auth, url_prefix='/')

	return app
