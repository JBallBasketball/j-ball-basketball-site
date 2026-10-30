import datetime
from pathlib import Path

import yaml
from dotenv import load_dotenv
from flask import Flask

CONTENT_FILE = Path(__file__).parent / 'content.yaml'


def load_content():
	with open(CONTENT_FILE) as fp:
		return yaml.safe_load(fp)


def create_app():
	app = Flask(__name__)

	load_dotenv()
	app.config.from_pyfile('settings.py')

	content = load_content()

	@app.context_processor
	def inject_globals():
		# Re-read content.yaml on every request while developing so edits show up on refresh
		return {
			'content': load_content() if app.debug else content,
			'current_year': datetime.date.today().year,
		}

	with app.app_context():
		from .views import views
		app.register_blueprint(views, url_prefix='/')

		from .api import api
		app.register_blueprint(api, url_prefix='/api/')

	return app
