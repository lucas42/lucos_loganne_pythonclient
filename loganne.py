import os, sys, requests
from datetime import datetime

try:
	SYSTEM = os.environ["SYSTEM"]
except KeyError:
	sys.exit("\033[91mSYSTEM environment variable not set\033[0m")
try:
	LOGANNE_ENDPOINT = os.environ["LOGANNE_ENDPOINT"]
except KeyError:
	sys.exit("\033[91mLOGANNE_ENDPOINT environment variable not set - needs to be the URL of a running lucos_loganne instance\033[0m")

# Surrounding whitespace isn't valid in a header, and requests would include the value in its error
KEY = os.environ.get("KEY_LUCOS_LOGANNE", "").strip()
if not KEY:
	sys.exit("\033[91mKEY_LUCOS_LOGANNE environment variable not set - needs to be a key for lucos_loganne, as provided by lucos_creds\033[0m")

session = requests.Session()
session.headers.update({
	"User-Agent": SYSTEM,
	"Content-Type": "application/json",
	"Authorization": "Bearer {}".format(KEY),
})

VALID_LEVELS = {"detail", "routine", "notable", "headline"}
TIMEOUT_SECONDS = 5

def _log_error(message):
	print("\033[91m [{}] ** {}\033[0m".format(datetime.now().isoformat(), message), flush=True)

def updateLoganne(type: str, humanReadable: str, level: str, url: str = None, **extra_data):
	if level not in VALID_LEVELS:
		raise ValueError(f"Invalid level '{level}'. Must be one of: {', '.join(sorted(VALID_LEVELS))}")
	payload = {
		"type": type,
		"source": SYSTEM,
		"humanReadable": humanReadable,
		"level": level,
	}
	if url:
		payload["url"] = url
	payload.update(extra_data)
	try:
		loganne_response = session.post(LOGANNE_ENDPOINT, json=payload, timeout=TIMEOUT_SECONDS)
		loganne_response.raise_for_status()
	except requests.HTTPError:
		_log_error("Loganne rejected {} event with status {}".format(type, loganne_response.status_code))
	except requests.exceptions.InvalidHeader:
		# The error text would include the key
		_log_error("Error calling Loganne for {} event: KEY_LUCOS_LOGANNE can't be sent in a header".format(type))
	except Exception as error:
		_log_error("Error calling Loganne for {} event: {}".format(type, error))