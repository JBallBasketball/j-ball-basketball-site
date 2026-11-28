"""Template helpers for admin-edited content: Markdown text and image paths."""
import markdown as markdown_lib
import nh3
from flask import url_for
from markupsafe import Markup

# Only simple formatting is allowed. Markdown passes raw HTML through, so the output is sanitized: an admin
# account (or a mistake) shouldn't be able to put scripts or broken layout on the public pages.
ALLOWED_TAGS = {'p', 'br', 'strong', 'em', 'b', 'i', 'a', 'ul', 'ol', 'li', 'blockquote', 'code'}


def render_markdown(text):
	html = markdown_lib.markdown(text or '', extensions=['nl2br', 'sane_lists'])
	return Markup(nh3.clean(
		html,
		tags=ALLOWED_TAGS,
		attributes={'a': {'href'}},
		url_schemes={'http', 'https', 'mailto', 'tel', 'sms'},
		link_rel='noopener noreferrer',
	))


def image_url(path):
	"""Uploaded images are full URLs; the defaults in content.yaml are paths in public/static/img/"""
	if not path:
		return ''
	if path.startswith('https://'):
		return path
	return url_for('static', filename='img/' + path)
