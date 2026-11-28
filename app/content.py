"""Site content: the defaults in content.yaml, overridden by whatever admins have saved in MongoDB.

MongoDB holds one document with only the sections an admin has saved, so sections nobody has touched keep
following content.yaml. Every save, restore, and reset is also recorded in a history collection, which the
admin page uses to undo changes. Stage and production share this content (they share the database).
"""
import copy
import datetime
import logging
import os
import time
from pathlib import Path

import yaml
from bson import ObjectId
from bson.errors import InvalidId
from flask import current_app

from app.content_schema import SECTIONS, SECTIONS_BY_KEY, clean_section, fill_missing
from app.database import _db

DEFAULTS_FILE = Path(__file__).parent / 'content.yaml'
CONTENT_ID = 'site'
HISTORY_LIMIT = 200
# How long a server instance reuses content it has read. Vercel runs several instances, and each one has its
# own copy, so after a save the other instances can show the old content for up to this long.
CACHE_SECONDS = 10

# Settings left empty in content.yaml come from these environment variables
SETTINGS_ENV_FALLBACKS = {
	'event_photos_folder': 'EVENT_PHOTOS_FOLDER_ID',
	'sponsors_folder': 'SPONSORS_FOLDER_ID',
	'mail_recipient': 'MAIL_RECIPIENT',
}

logger = logging.getLogger(__name__)

_defaults_cache = None
_stored_cache = {'time': 0.0, 'sections': None}


def _content_collection():
	return _db().site_content


def _history_collection():
	return _db().site_content_history


def defaults():
	"""content.yaml, filled out to match the schema. Re-read on every call while developing."""
	global _defaults_cache
	if _defaults_cache is None or current_app.debug:
		with open(DEFAULTS_FILE) as fp:
			raw = yaml.safe_load(fp) or {}
		settings = raw.setdefault('settings', {})
		for key, env_name in SETTINGS_ENV_FALLBACKS.items():
			settings[key] = settings.get(key) or os.environ.get(env_name, '')
		_defaults_cache = {section.key: fill_missing(section, raw.get(section.key)) for section in SECTIONS}
	return _defaults_cache


def _stored_sections(fresh=False):
	"""The sections admins have saved, as {section key: data}"""
	if not fresh and _stored_cache['sections'] is not None and time.monotonic() - _stored_cache['time'] < CACHE_SECONDS:
		return _stored_cache['sections']

	try:
		document = _content_collection().find_one({'_id': CONTENT_ID}) or {}
		sections = document.get('sections', {})
	except Exception as error:
		if fresh:
			# The admin page must not show (and then save over) defaults when it can't reach the real content
			raise
		# Keep the site up on the last content we saw (or the defaults) if MongoDB is unreachable or isn't
		# configured, like in local development without credentials
		logger.warning('Using %s site content, MongoDB failed: %r',
		               'cached' if _stored_cache['sections'] is not None else 'default', error)
		sections = _stored_cache['sections'] or {}

	_stored_cache.update(time=time.monotonic(), sections=sections)
	return sections


def get_content(fresh=False):
	"""All site content as {section key: {field: value}}. fresh=True skips the cache and raises if MongoDB
	can't be read."""
	stored = _stored_sections(fresh)
	# A copy, so a caller changing it can't change the cached content for later requests
	return copy.deepcopy({
		section.key: fill_missing(section, stored[section.key]) if section.key in stored else defaults()[section.key]
		for section in SECTIONS
	})


def get_settings():
	return get_content()['settings']


def customized_sections():
	"""Keys of the sections that have saved changes (the rest are on their defaults)"""
	return set(_stored_sections(fresh=True))


def _record(section_key, action, data, admin_email):
	history = _history_collection()
	history.insert_one({
		'section': section_key,
		'action': action,
		'data': data,
		'saved_by': admin_email,
		'saved_at': datetime.datetime.now(datetime.UTC),
	})
	# Keep the newest HISTORY_LIMIT entries
	old = history.find({}, {'_id': 1}).sort('saved_at', -1).skip(HISTORY_LIMIT)
	old_ids = [entry['_id'] for entry in old]
	if old_ids:
		history.delete_many({'_id': {'$in': old_ids}})


def _forget_cache():
	_stored_cache['sections'] = None


def save_section(section_key, data, admin_email, action='save'):
	"""Validates and saves one section, returning the cleaned data. Raises ValidationError."""
	section = SECTIONS_BY_KEY[section_key]
	cleaned = clean_section(section, data)
	_content_collection().update_one(
		{'_id': CONTENT_ID}, {'$set': {f'sections.{section_key}': cleaned}}, upsert=True)
	_record(section_key, action, cleaned, admin_email)
	_forget_cache()
	return cleaned


def reset_section(section_key, admin_email):
	"""Removes a section's saved changes, so it goes back to content.yaml"""
	_content_collection().update_one({'_id': CONTENT_ID}, {'$unset': {f'sections.{section_key}': ''}})
	_record(section_key, 'reset', None, admin_email)
	_forget_cache()


def get_history(limit=50):
	entries = list(_history_collection().find().sort('saved_at', -1).limit(limit))
	seen_sections = set()
	for entry in entries:
		# Each section's newest entry is what it looks like now, so there's nothing to restore
		entry['is_current'] = entry['section'] not in seen_sections
		seen_sections.add(entry['section'])
		entry['id'] = str(entry.pop('_id'))
		# MongoDB gives back naive UTC datetimes
		entry['saved_at'] = entry['saved_at'].replace(tzinfo=datetime.UTC)
		section = SECTIONS_BY_KEY.get(entry['section'])
		entry['section_title'] = section.title if section else entry['section']
	return entries


def restore_version(entry_id, admin_email):
	"""Puts a section back the way a history entry left it. Returns the section key, or None if the entry
	doesn't exist."""
	try:
		entry = _history_collection().find_one({'_id': ObjectId(entry_id)})
	except InvalidId:
		return None
	if not entry or entry['section'] not in SECTIONS_BY_KEY:
		return None

	if entry['data'] is None:
		reset_section(entry['section'], admin_email)
	else:
		# Run it through today's schema, in case fields were added or removed since it was saved
		section = SECTIONS_BY_KEY[entry['section']]
		save_section(entry['section'], fill_missing(section, entry['data']), admin_email, action='restore')
	return entry['section']
