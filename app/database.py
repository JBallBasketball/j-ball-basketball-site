import datetime
import json
import os
from functools import cache

import gspread
import pyotp
import requests as req
from bson import CodecOptions
from google.oauth2 import service_account as google_service_account
from googleapiclient.discovery import build
from gspread.utils import ValueRenderOption
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi

SCOPES = ['https://www.googleapis.com/auth/drive.readonly']
STANDINGS_SHEET_KEY = "1Fz02ntmQ7oQdZPYXKBAR0wgjYWlAsw8qtnrAuO5A7Dk"


# Connections are created on first use so the site can still render pages
# when credentials aren't configured (e.g. local development).

@cache
def _service_account_key():
	return json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_KEY"])


@cache
def _drive_service():
	creds = google_service_account.Credentials.from_service_account_info(_service_account_key(), scopes=SCOPES)
	return build('drive', 'v3', credentials=creds)


@cache
def _standings_sheet():
	return gspread.service_account_from_dict(_service_account_key()).open_by_key(STANDINGS_SHEET_KEY).sheet1


@cache
def _db():
	mongodb_password = os.environ["MONGODB_PASSWORD"]
	uri = f"mongodb+srv://jballbasketball:{mongodb_password}@jball.xrazc.mongodb.net/?retryWrites=true&w=majority&appName=JBall"
	client = MongoClient(uri, server_api=ServerApi('1'))
	return client.jball


def _valid_temp_creds():
	return _db().get_collection("validTempCreds", codec_options=CodecOptions(tz_aware=True))


def add_temp_cred(ip):
	auth_code = pyotp.random_base32()

	ip_geolocation_data = req.get(f"https://api.iplocation.net/?ip={ip}").json()

	_valid_temp_creds().insert_one({
		"ip": ip,
		"auth_code": auth_code,
		"timestamp": datetime.datetime.now(tz=datetime.timezone.utc),
		"location_code": ip_geolocation_data["country_code2"]
	})

	return auth_code


def validate_temp_cred(ip, auth_code):
	credential_timestamps = sorted(
		[datetime.datetime.now(tz=datetime.timezone.utc) - temp_cred["timestamp"]
		 for temp_cred in
		 _valid_temp_creds().find({
			 "ip": ip,
			 "auth_code": auth_code
		 })]
	)

	creds_valid = credential_timestamps and credential_timestamps[0] < datetime.timedelta(hours=1)
	return creds_valid


def get_standings_headers():
	return _standings_sheet().row_values(1)


def get_standings_sheet_data():
	standings_sheet = _standings_sheet()
	standings = standings_sheet.get_all_records()
	standings_formulas = standings_sheet.get_all_records(
		value_render_option=ValueRenderOption.formula,
		numericise_ignore=[5]
	)
	for i in range(len(standings)):
		standings[i]["GB"] = standings_formulas[i]["GB"]

	return standings


def get_all_events():
	event_data = list(_db().events.find())
	for event in event_data:
		event["_id"] = str(event["_id"])
	event_data.sort(key=lambda x: x["date"], reverse=True)
	return event_data


def get_sponsors():
	sponsor_data = list(_db().sponsors.find())
	for sponsor in sponsor_data:
		sponsor["_id"] = str(sponsor["_id"])
	sponsor_data.sort(key=lambda x: x["_id"], reverse=True)
	return sponsor_data


def update_events():
	service = _drive_service()
	updated_events = []

	query = f"'{os.environ["EVENT_PHOTOS_FOLDER_ID"]}' in parents"
	results = service.files().list(q=query, fields="files(id, name, mimeType)").execute()
	event_folders = list(filter(lambda folder_data: folder_data["mimeType"] == "application/vnd.google-apps.folder",
	                            results.get('files', [])))
	for event_folder in event_folders:
		query = f"'{event_folder["id"]}' in parents"
		file_results = service.files().list(q=query, fields="files(id, name, mimeType)").execute()
		images = sorted(
			filter(lambda file_data: file_data["mimeType"].startswith("image/"), file_results.get('files', [])),
			key=lambda file_data: file_data["name"])
		image_links = [f"https://lh3.googleusercontent.com/d/{x["id"]}" for x in images]

		event_title, event_desc, event_date = event_folder["name"].split(" - ")

		updated_events.append({
			"title": event_title,
			"date": event_date,
			"desc": event_desc,
			"cover": image_links[0],
			"photos": image_links,
		})

	events_db = _db().events
	events_db.delete_many({})

	if len(updated_events) > 0:
		events_db.insert_many(updated_events)


def update_sponsors():
	query = f"'{os.environ["SPONSORS_FOLDER_ID"]}' in parents"

	results = _drive_service().files().list(q=query, fields="files(id, name, mimeType)").execute()
	sponsor_photos = list(filter(lambda file_data: file_data["mimeType"].startswith("image/"),
	                             results.get('files', [])))

	updated_sponsors = []
	for sp in sponsor_photos:
		updated_sponsors.append({
			"src": f"https://lh3.googleusercontent.com/d/{sp["id"]}",
			"alt": sp["name"]
		})

	sponsors_db = _db().sponsors
	sponsors_db.delete_many({})

	if len(updated_sponsors) > 0:
		sponsors_db.insert_many(updated_sponsors)
