"""Constants for Remote Site Monitor."""

from homeassistant.const import Platform

DOMAIN = "site_link"
NAME = "Remote Site Monitor"
PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.LIGHT,
    Platform.SENSOR,
    Platform.SWITCH,
]

CONF_ROLE = "role"
CONF_PEER_KEY = "peer_key"
CONF_SHARE = "share"
CONF_CONTROL = "control"
CONF_APPROVER = "approver"
ROLE_MAIN = "main"
ROLE_REMOTE = "remote"

DEFAULT_ICON = "mdi:cabin-a-frame"

PROTOCOL_VERSION = 1
PATH_PAIR = "/api/site_link/pair"
PATH_CONNECT = "/api/site_link/connect"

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

SHARE_DOMAINS = ("binary_sensor", "light", "sensor", "switch")
CONTROL_DOMAINS = ("light", "switch")  # plugs are switches
MAX_SHARED = 200
SNAPSHOT_CHUNK = 25
MAX_COMMANDS = 10  # running at once
COMMAND_TIMEOUT = 10
COMMAND_MAX_AGE = 15

MANAGE_WINDOW = 600  # seconds to choose after entering a code
MANAGE_TIMEOUT = 20
MAX_CATALOG = 5000
CATALOG_CHUNK = 75
