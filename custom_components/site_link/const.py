"""Constants for Remote Site Monitor."""

from homeassistant.const import Platform

DOMAIN = "site_link"
NAME = "Remote Site Monitor"
PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.CAMERA,
    Platform.LIGHT,
    Platform.SENSOR,
    Platform.SWITCH,
]

CONF_ROLE = "role"
CONF_PEER_KEY = "peer_key"
CONF_SHARE = "share"
CONF_CONTROL = "control"
CONF_APPROVER = "approver"
CONF_SAVE_DATA = "save_data"
CONF_SAVE_DATA_ENTITY = "save_data_entity"
CONF_SAVE_DATA_STATE = "save_data_state"
CONF_RESTART = "restart"
CONF_UPDATES = "updates"
CONF_UPDATES_CODE = "updates_code"
ROLE_MAIN = "main"
ROLE_REMOTE = "remote"

DEFAULT_ICON = "mdi:cabin-a-frame"

PROTOCOL_VERSION = 1
PATH_PAIR = "/api/site_link/pair"
PATH_CONNECT = "/api/site_link/connect"
PATH_PACKAGE = "/api/site_link/package"

PACKAGE_FORMAT = "remote-site-monitor"
PACKAGE_DAYS, MAX_PACKAGE_DAYS = 7, 30
GUIDE_FILE = "connection.md"  # instructions that go with a pairing file
DOWNLOAD_TIME = 7200  # seconds the download link works: 2 hours

PAIRING_WINDOW = 300  # seconds the pairing endpoint stays open
MAX_CODE_ATTEMPTS = 5
MAX_PAIR_SESSIONS = 5
MAX_HANDSHAKES = 10  # unauthenticated connections handled at once
HANDSHAKE_TIMEOUT = 10
PENDING_GRACE = 60  # a site that was just paired but has no entry yet

PING_INTERVAL = 30
PONG_TIMEOUT = 15
MAX_PAUSE_HOURS = 168
SERVER_TIMEOUT = 75  # main site: silence before a site counts as offline
STARTUP_GRACE = 90  # "unknown" rather than "offline" right after a start
BACKOFF_MIN = 2
BACKOFF_MAX = 300
SEEN_SAVE = 900  # how often "last seen" is saved while connected
MAX_CLOCK_DIFFERENCE = 20  # seconds, before codes may be refused
STABLE_AFTER = 60  # a connection this old resets the backoff

MAX_MESSAGE = 65535

SHARE_DOMAINS = ("binary_sensor", "camera", "light", "sensor", "switch")
LOCAL_DOMAINS = ("camera",)  # can only be added at the remote site itself
CONTROL_DOMAINS = ("light", "switch")  # plugs are switches
MAX_SHARED = 200
SNAPSHOT_CHUNK = 25
MAX_COMMANDS = 10  # running at once
COMMAND_TIMEOUT = 10
COMMAND_MAX_AGE = 15

PICTURE_WIDTH, PICTURE_QUALITY, PICTURE_PAUSE = 1280, 75, 5
SAVING_WIDTH, SAVING_QUALITY, SAVING_PAUSE = 640, 55, 30  # for mobile data
PICTURE_AGE, SAVING_AGE = 300, 3600  # before other cards cause a new picture
PICTURE_TIMEOUT = 45
PICTURE_CHUNK = 40_000  # bytes, before base64
MAX_PICTURE = 2_000_000

MANAGE_WINDOW = 600  # seconds to choose after entering a code
MANAGE_TIMEOUT = 20
MAX_CATALOG = 5000
CATALOG_CHUNK = 75
