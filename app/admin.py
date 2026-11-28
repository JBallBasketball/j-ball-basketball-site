"""The admin page (/admin/) and the API calls only admins can make (/api/admin/...)."""
from flask import Blueprint, current_app, render_template, request

import app.database as database
from app import content as site_content
from app.auth import admin_required, current_admin
from app.content_schema import SECTIONS, SECTIONS_BY_KEY, ValidationError, clean_section
from app.formatting import render_markdown
from app.uploads import UploadError, upload_image

admin = Blueprint('admin', __name__)

DRIVE_FOLDER_URL = 'https://drive.google.com/drive/folders/'

# Settings that point at a Google resource, and how to check the service account can open it
ACCESS_CHECKS = {
	'standings_sheet': (database.check_sheet_access, "Couldn't open this sheet."),
	'event_photos_folder': (database.check_folder_access, "Couldn't open this folder."),
	'sponsors_folder': (database.check_folder_access, "Couldn't open this folder."),
}


@admin.route('/admin/', methods=['GET'])
@admin_required
def dashboard():
	try:
		# Read straight from MongoDB: editing cached (or default) content could save over newer changes
		content = site_content.get_content(fresh=True)
		customized = site_content.customized_sections()
		history = site_content.get_history()
	except Exception:
		current_app.logger.exception("Couldn't load site content for the admin page")
		return render_template('admin.html', admin_email=current_admin(), load_failed=True)

	settings = content['settings']
	return render_template(
		'admin.html',
		admin_email=current_admin(),
		sections=SECTIONS,
		editable=content,
		customized=customized,
		history=history,
		service_account_email=database.service_account_email(),
		event_photos_folder_url=DRIVE_FOLDER_URL + settings['event_photos_folder'],
		sponsors_folder_url=DRIVE_FOLDER_URL + settings['sponsors_folder'],
	)


def _check_settings_access(new_settings):
	"""Checks the service account can open any sheet or folder that changed, so a typo or a missing share
	shows up now instead of as a broken page later"""
	old_settings = site_content.get_content(fresh=True)['settings']
	errors = {}
	for key, (check, message) in ACCESS_CHECKS.items():
		if new_settings.get(key) == old_settings[key]:
			continue
		try:
			check(new_settings[key])
		except Exception as error:
			current_app.logger.warning('Access check failed for %s: %r', key, error)
			email = database.service_account_email()
			errors[key] = f'{message} Check the link, and that it\'s shared with {email}.' if email else message
	if errors:
		raise ValidationError(errors)


def _json_body():
	# Requiring JSON also means a plain cross-site form can't post here
	return request.get_json(silent=True) or {}


@admin.route('/api/admin/content/<section_key>/', methods=['POST'])
@admin_required
def save_section(section_key):
	if section_key not in SECTIONS_BY_KEY:
		return {'success': False, 'error': 'Unknown section'}, 404
	data = _json_body().get('data')
	try:
		if section_key == 'settings':
			# Cleaned first, so links have been turned into IDs before checking them
			_check_settings_access(clean_section(SECTIONS_BY_KEY['settings'], data))
		saved = site_content.save_section(section_key, data, current_admin())
	except ValidationError as error:
		return {'success': False, 'error': 'Some fields need fixing.', 'errors': error.errors}, 400
	return {'success': True, 'data': saved}, 200


@admin.route('/api/admin/content/<section_key>/reset/', methods=['POST'])
@admin_required
def reset_section(section_key):
	if section_key not in SECTIONS_BY_KEY:
		return {'success': False, 'error': 'Unknown section'}, 404
	site_content.reset_section(section_key, current_admin())
	return {'success': True}, 200


@admin.route('/api/admin/history/<entry_id>/restore/', methods=['POST'])
@admin_required
def restore_version(entry_id):
	try:
		section_key = site_content.restore_version(entry_id, current_admin())
	except ValidationError:
		return {'success': False,
		        'error': "That version can't be restored as is (one of its images may be gone)."}, 400
	if section_key is None:
		return {'success': False, 'error': 'That version no longer exists.'}, 404
	return {'success': True, 'section': section_key}, 200


@admin.route('/api/admin/upload-image/', methods=['POST'])
@admin_required
def upload():
	file = request.files.get('image')
	if file is None:
		return {'success': False, 'error': 'No image was sent.'}, 400
	try:
		url = upload_image(file.read())
	except UploadError as error:
		return {'success': False, 'error': str(error)}, 400
	except Exception:
		current_app.logger.exception('Image upload failed')
		return {'success': False, 'error': 'The upload failed. Please try again.'}, 500
	return {'success': True, 'url': url}, 200


@admin.route('/api/admin/preview-markdown/', methods=['POST'])
@admin_required
def preview_markdown():
	return {'html': str(render_markdown(str(_json_body().get('text', ''))[:10000]))}, 200


@admin.route('/api/admin/update-events/', methods=['POST'])
@admin_required
def update_events():
	database.update_events(site_content.get_content(fresh=True)['settings']['event_photos_folder'])
	return {'success': True}, 200


@admin.route('/api/admin/update-sponsors/', methods=['POST'])
@admin_required
def update_sponsors():
	database.update_sponsors(site_content.get_content(fresh=True)['settings']['sponsors_folder'])
	return {'success': True}, 200
