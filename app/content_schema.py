"""What admins can edit: every section (admin tab) and its fields.

The admin page builds its forms from this, and content.py uses it to clean up whatever the admin page sends
before saving it. To make something new editable: add a field here, give it a default in content.yaml, and use
it in a template as content.<section>.<key>.
"""
import re
from dataclasses import dataclass

# Images uploaded from the admin page live in Vercel Blob
BLOB_URL_PATTERN = re.compile(r'https://[a-z0-9]+\.public\.blob\.vercel-storage\.com/[\w./-]+')
# A default image from content.yaml: a path inside public/static/img/. Checked by its shape rather than on disk,
# since on Vercel public/ is served by the CDN and isn't part of the Flask function.
STATIC_IMAGE_PATTERN = re.compile(r'[\w-]+(/[\w-]+)*\.(jpe?g|png|webp|gif|svg)')
EMAIL_PATTERN = re.compile(r'[^@\s]+@[^@\s]+\.[^@\s]+')
GOOGLE_ID_PATTERN = re.compile(r'[\w-]{10,}')
# Pulls the ID out of a pasted link like https://docs.google.com/spreadsheets/d/<id>/edit or .../folders/<id>
GOOGLE_URL_ID_PATTERN = re.compile(r'/(?:spreadsheets/d|folders)/([\w-]+)')

# Field types:
#   text      one line                         markdown  multi-line, rendered as Markdown
#   url       http(s) link                     email     email address
#   image     upload (Vercel Blob)             checkbox  on/off
#   tags      comma separated list of words    list      repeating group of `fields` (cards on the page)
#   google_id Google Sheet / Drive folder ID, or a link to one
#   calendar  Google Calendar ID


@dataclass(frozen=True)
class Field:
	key: str
	label: str
	type: str = 'text'
	help: str = ''
	required: bool = False
	max_length: int = 200
	# Only for type="list"
	fields: tuple = ()
	item_label: str = 'item'
	max_items: int = 30

	@property
	def empty(self):
		return {'checkbox': False, 'tags': [], 'list': []}.get(self.type, '')


@dataclass(frozen=True)
class Section:
	key: str
	title: str
	fields: tuple
	# Public page the section shows up on, for the "View page" link
	endpoint: str = ''
	description: str = ''


MARKDOWN_HELP = 'Markdown: **bold**, *italics*, [link text](https://example.com), and a blank line starts a new paragraph.'

SECTIONS = (
	Section('home', 'Home', endpoint='views.index', fields=(
		Field('site_name', 'Site name', required=True, max_length=60,
		      help='Shown in the navbar, footer, home page, and browser tabs.'),
		Field('tagline', 'Tagline', required=True, max_length=300,
		      help='Under the site name on the home page. Search engines also show it under the link.'),
		Field('hero_image', 'Home page photo', 'image', required=True),
		Field('about_heading', 'About heading', required=True, max_length=80),
		Field('about', 'About text', 'markdown', required=True, max_length=5000, help=MARKDOWN_HELP),
		Field('sponsors_heading', 'Sponsors heading', required=True, max_length=80,
		      help='Sponsor logos come from Google Drive: see the Dashboard tab.'),
		Field('sponsors_intro', 'Sponsors text', 'markdown', max_length=500),
	)),
	Section('photos', 'Photos', endpoint='views.photos',
	        description='Event photos come from Google Drive: see the Dashboard tab.', fields=(
		Field('heading', 'Heading', required=True, max_length=80),
		Field('intro', 'Intro', 'markdown', max_length=500),
		Field('empty_message', 'Message when there are no photos', max_length=200),
	)),
	Section('signup', 'Signup', endpoint='views.signup', fields=(
		Field('heading', 'Heading', required=True, max_length=80),
		Field('intro', 'Intro', 'markdown', max_length=1000),
		Field('tournaments', 'Tournaments', 'list', item_label='tournament', max_items=12, fields=(
			Field('title', 'Title', required=True, max_length=80),
			Field('featured', 'Featured (wider card, shown first on phones)', 'checkbox'),
			Field('image', 'Photo', 'image', help='Optional. Without one, the card shows the J-Ball logo.'),
			Field('description', 'Description', 'markdown', required=True, max_length=2000),
			Field('note', 'Small note above the button', max_length=200),
			Field('button_label', 'Button text', required=True, max_length=40),
			Field('button_url', 'Button link', 'url', max_length=500,
			      help='Leave empty to show a greyed-out button (e.g. "Not open until December").'),
		)),
		Field('empty_message', 'Message when there are no tournaments', max_length=200),
	)),
	Section('merch', 'Merch', endpoint='views.merch', fields=(
		Field('heading', 'Heading', required=True, max_length=80),
		Field('intro', 'Intro', 'markdown', max_length=1000),
		Field('items', 'Items', 'list', item_label='item', max_items=30, fields=(
			Field('name', 'Name', required=True, max_length=80,
			      help='Must be unique. Order emails use it to say which item was ordered.'),
			Field('price', 'Price', required=True, max_length=40, help='Shown as typed, e.g. "$20".'),
			Field('image', 'Photo', 'image', help='Optional. Without one, the card shows the J-Ball logo.'),
			Field('description', 'Description', 'markdown', max_length=1000),
			Field('sizes', 'Sizes', 'tags',
			      help='Comma separated, e.g. "S, M, L, XL". Leave empty for one-size items.'),
		)),
		Field('empty_message', 'Message when there are no items', max_length=200),
		Field('order_heading', 'Order form heading', required=True, max_length=80),
		Field('order_intro', 'Order form text', 'markdown', max_length=500),
		Field('success_message', 'Message after an order is sent', required=True, max_length=200),
	)),
	Section('contact', 'Contact', endpoint='views.contact',
	        description='The contact section is on both the Contact page and the bottom of the home page.', fields=(
		Field('heading', 'Heading', required=True, max_length=80),
		Field('intro', 'Intro', 'markdown', max_length=500),
		Field('email', 'Public email', 'email', required=True,
		      help='Shown on the site. Form messages go to the address on the Settings tab.'),
		Field('instagram', 'Instagram username', required=True, max_length=60, help='Without the @.'),
		Field('remind_code', 'Remind class code', required=True, max_length=40, help='e.g. @jballbas'),
		Field('remind_number', 'Remind text number', required=True, max_length=20),
		Field('success_message', 'Message after a contact form is sent', required=True, max_length=200),
	)),
	Section('settings', 'Settings', description=(
		'Where the site gets its data. Changing these affects the live site right away, so double check them.'
	), fields=(
		Field('calendar_id', 'Google Calendar ID', 'calendar', required=True,
		      help='Google Calendar → the calendar\'s settings → "Integrate calendar" → Calendar ID. '
		           'The calendar has to be public.'),
		Field('standings_sheet', 'Standings Google Sheet', 'google_id', required=True,
		      help='Paste the sheet\'s link. It has to be shared with the service account below. '
		           'The standings come from its first tab, with the column names in row 1 and a "GB" column.'),
		Field('event_photos_folder', 'Event photos Drive folder', 'google_id', required=True,
		      help='Paste the folder\'s link. It has to be shared with the service account below.'),
		Field('sponsors_folder', 'Sponsors Drive folder', 'google_id', required=True,
		      help='Paste the folder\'s link. It has to be shared with the service account below.'),
		Field('mail_recipient', 'Send form messages to', 'email', required=True,
		      help='Contact messages arrive as +contact and merch orders as +merch on this address, '
		           'for Gmail filters.'),
	)),
)

SECTIONS_BY_KEY = {section.key: section for section in SECTIONS}


class ValidationError(Exception):
	"""Raised with {field path: message}, e.g. {"tournaments.1.title": "Required."}"""

	def __init__(self, errors):
		super().__init__(errors)
		self.errors = errors


def _clean_value(field, value, path, errors):
	if field.type == 'list':
		if not isinstance(value, list):
			value = []
		if len(value) > field.max_items:
			errors[path] = f'At most {field.max_items} {field.item_label}s.'
		return [_clean_fields(field.fields, item if isinstance(item, dict) else {}, f'{path}.{index}.', errors)
		        for index, item in enumerate(value[:field.max_items])]

	if field.type == 'checkbox':
		return bool(value)

	if field.type == 'tags':
		if isinstance(value, str):
			value = value.split(',')
		tags = [str(tag).strip() for tag in value if str(tag).strip()] if isinstance(value, list) else []
		if len(tags) > 30 or any(len(tag) > 30 for tag in tags):
			errors[path] = 'At most 30, each under 30 characters.'
		if len(set(tags)) != len(tags):
			errors[path] = 'Each one should only be listed once.'
		return tags

	value = str(value).strip() if value is not None else ''
	if field.type != 'markdown':
		# Line breaks only make sense in Markdown fields (and could sneak extra headers into emails)
		value = ' '.join(value.split())

	if not value:
		if field.required:
			errors[path] = 'Required.'
		return value
	if len(value) > field.max_length:
		errors[path] = f'Keep this under {field.max_length} characters (it\'s {len(value)}).'

	if field.type == 'url' and not re.fullmatch(r'https?://\S+', value):
		errors[path] = 'Should be a full link starting with https://'
	elif field.type == 'email' and not EMAIL_PATTERN.fullmatch(value):
		errors[path] = 'Should be an email address.'
	elif field.type == 'calendar' and not EMAIL_PATTERN.fullmatch(value):
		errors[path] = 'Should look like ...@group.calendar.google.com (or a Gmail address for a main calendar).'
	elif field.type == 'google_id':
		match = GOOGLE_URL_ID_PATTERN.search(value)
		if match:
			value = match.group(1)
		if not GOOGLE_ID_PATTERN.fullmatch(value):
			errors[path] = 'Paste the link to the sheet or folder.'
	elif field.type == 'image' and not _is_valid_image(value):
		errors[path] = 'Upload the image again.'
	return value


def _is_valid_image(value):
	return bool(BLOB_URL_PATTERN.fullmatch(value) or STATIC_IMAGE_PATTERN.fullmatch(value))


def _clean_fields(fields, data, prefix, errors):
	return {field.key: _clean_value(field, data.get(field.key, field.empty), prefix + field.key, errors)
	        for field in fields}


def clean_section(section, data):
	"""Returns the section's data with exactly its schema's fields, tidied up (trimmed, IDs pulled out of
	links). Raises ValidationError if anything is invalid."""
	errors = {}
	cleaned = _clean_fields(section.fields, data if isinstance(data, dict) else {}, '', errors)

	if section.key == 'merch':
		names = [item['name'].casefold() for item in cleaned['items']]
		for index, name in enumerate(names):
			if name and names.index(name) != index:
				errors[f'items.{index}.name'] = 'Another item already has this name.'

	if errors:
		raise ValidationError(errors)
	return cleaned


def fill_missing(section, data):
	"""Like clean_section, but never fails: for stored and default content, which was valid when saved.
	Adds fields the schema gained since then, and drops ones it lost."""
	try:
		return clean_section(section, data)
	except ValidationError:
		errors = {}
		return _clean_fields(section.fields, data if isinstance(data, dict) else {}, '', errors)
