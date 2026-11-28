"""Image uploads from the admin page, stored in Vercel Blob.

On Vercel the Blob store's credentials come from the project (the store is connected to it). Locally, set
BLOB_READ_WRITE_TOKEN in .env to test uploads; uploads from local development go to the same store.
Replaced images aren't deleted, since older versions in the history may still use them.
"""
import uuid

from vercel.blob.sync import put_blob

# Vercel won't accept request bodies over 4.5 MB, so the admin page shrinks photos before uploading them
MAX_IMAGE_BYTES = 4 * 1024 * 1024

# The first bytes of each allowed format. Checked instead of trusting the browser's file type.
IMAGE_SIGNATURES = {
	b'\xff\xd8\xff': ('jpg', 'image/jpeg'),
	b'\x89PNG\r\n\x1a\n': ('png', 'image/png'),
	b'GIF87a': ('gif', 'image/gif'),
	b'GIF89a': ('gif', 'image/gif'),
}


class UploadError(Exception):
	"""A problem with the uploaded file, with a message that's safe to show the admin"""


def _image_type(data):
	for signature, image_type in IMAGE_SIGNATURES.items():
		if data.startswith(signature):
			return image_type
	if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
		return 'webp', 'image/webp'
	return None


def upload_image(data):
	"""Stores the image and returns its public URL"""
	if len(data) > MAX_IMAGE_BYTES:
		raise UploadError('That image is too big. Try a smaller one (under 4 MB).')
	image_type = _image_type(data)
	if image_type is None:
		raise UploadError('Only JPEG, PNG, WebP, and GIF images can be uploaded.')

	extension, content_type = image_type
	result = put_blob(
		f'site-images/{uuid.uuid4().hex}.{extension}',
		data,
		access='public',
		content_type=content_type,
		# Each upload gets a new name, so the file at a URL never changes and browsers can cache it for good
		cache_control_max_age=60 * 60 * 24 * 365,
	)
	return result.url
