import hashlib
import json
import logging
import os
import sys

import confy
import decouple

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
confy.read_environment_file(BASE_DIR+"/.env")
os.environ.setdefault("BASE_DIR", BASE_DIR)

from ledger.settings_base import *

ROOT_URLCONF = 'disturbance.urls'
SITE_ID = 1
DEPT_DOMAINS = env('DEPT_DOMAINS', ['dpaw.wa.gov.au', 'dbca.wa.gov.au'])
SUPERVISOR_STOP_CMD = env('SUPERVISOR_STOP_CMD')
SYSTEM_MAINTENANCE_WARNING = env('SYSTEM_MAINTENANCE_WARNING', 24) # hours
DISABLE_EMAIL = env('DISABLE_EMAIL', False)
EMAIL_DELIVERY = env("EMAIL_DELIVERY", "off")
MEDIA_APP_DIR = env('MEDIA_APP_DIR', 'das')
MEDIA_APIARY_DIR = env('MEDIA_APIARY_DIR', 'apiary')
SPATIAL_DATA_DIR = env('SPATIAL_DATA_DIR', 'spatial_data')
ANNUAL_RENTAL_FEE_GST_EXEMPT = True
FILE_UPLOAD_MAX_MEMORY_SIZE = env('FILE_UPLOAD_MAX_MEMORY_SIZE', 15728640)
APIARY_MIGRATED_LICENCES_APPROVER = env('APIARY_MIGRATED_LICENCES_APPROVER', 'jacinta.overman@dbca.wa.gov.au')
SHOW_ROOT_API = env('SHOW_ROOT_API', False)

SQS_POLLING_MAX_RETRIES = env('SQS_POLLING_MAX_RETRIES', 3)

SQS_APIKEY = env('SQS_APIKEY', '')
SQS_BASEURL = env('SQS_APIURL', '')
#SQS_APIURL = SQS_BASEURL + SQS_APIKEY if SQS_BASEURL.endswith('/') else SQS_BASEURL + os.sep + SQS_APIKEY # adds the APIKEY TOKEN
#SQS_APIURL = SQS_BASEURL if SQS_BASEURL.endswith('/') else SQS_BASEURL + os.sep
SQS_APIURL = SQS_BASEURL

LEDGER_USER = env('LEDGER_USER', '')
LEDGER_PASS = env('LEDGER_PASS', '')

SQS_USER = env('SQS_USER', LEDGER_USER)
SQS_PASS = env('SQS_PASS', LEDGER_PASS)

# KMI_USER = env('KMI_USER', LEDGER_USER)
# KMI_PASSWORD = env('KMI_PASSWORD', LEDGER_PASS)

KB_USER = env('KB_USER', LEDGER_USER)
KB_PASSWORD = env('KB_PASSWORD', LEDGER_PASS)

# KMI_SERVER_URL = env('KMI_SERVER_URL', 'https://kb.dbca.wa.gov.au')
# KMI_API_SERVER_URL = env('KMI_API_SERVER_URL', 'https://kb-api.dbca.wa.gov.au/')
# KB_SERVER_URL = env('KB_SERVER_URL', 'https://gis-kaartdijin-boodja-geoserver-api-dev.dbca.wa.gov.au/')
KB_SERVER_URL = env('KB_SERVER_URL', 'https://kb.dbca.wa.gov.au/')
# KB_API_URL=env("KMI_URL", 'https://kaartdijin-boodja.dbca.wa.gov.au/')

KB_LAYER_URL = env('KB_LAYER_URL', 'https://kaartdijin-boodja.dbca.wa.gov.au/api/catalogue/entries/{{layer_name}}/layer/')
SHOW_DAS_MAP = env('SHOW_DAS_MAP', True)
SHOW_ROOT_API = env('SHOW_ROOT_API', False)
MAX_LAYERS_PER_SQQ = env('MAX_LAYERS_PER_SQQ', 15)

GDAL_LIBRARY_PATH = os.environ.get(
    "GDAL_LIBRARY_PATH",
)
GEOS_LIBRARY_PATH = os.environ.get(
    "GEOS_LIBRARY_PATH",
)
OGR2OGR = os.environ.get(
    "OGR2OGR",
)

INSTALLED_APPS += [
    'csp',
    'reversion_compare',
    'disturbance',
    'disturbance.components.main',
    'disturbance.components.organisations',
    'disturbance.components.users',
    'disturbance.components.proposals',
    'disturbance.components.approvals',
    'disturbance.components.compliances',
    #'disturbance.components.das_payments',
    'disturbance.components.history',
    'ledger',
    'taggit',
    'rest_framework',
    'rest_framework_datatables',
    'rest_framework_gis',
    'reset_migrations',
    # 'ckeditor',
    # "django_ckeditor_5",
    # 'corsheaders',
    'smart_selects',
    'crispy_forms',
    'appmonitor_client',
    # 'django_summernote',
    "django_vite",
    'webtemplate_dbca',
    'tinymce',
]

TINYMCE_DEFAULT_CONFIG = {
    "theme": "silver",
    'height': 500,
    'min_height': 500,
    'max_height': 500,
    "menubar": True,
    "browser_spellcheck": True,
    "language": "en_US",
    "license_key": "gpl",
    "plugins": "advlist,autolink,lists,link,image,charmap,preview,anchor,"
    "searchreplace,visualblocks,insertdatetime,media,table,"
    "help,wordcount,emoticons,codesample,nonbreaking,quickbars,autoresize",
    "toolbar_mode": "sliding",
    "toolbar": "undo redo | blocks | fontfamily fontsize | "
    "bold italic underline strikethrough | forecolor backcolor | "
    "alignleft aligncenter alignright alignjustify | "
    "bullist numlist outdent indent | link image media table | "
    "blockquote charmap emoticons codesample nonbreaking | "
    "removeformat | preview | help",
}

ADD_REVERSION_ADMIN=True

# maximum number of days allowed for a booking
WSGI_APPLICATION = 'disturbance.wsgi.application'

'''REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_CLASSES': (
        'disturbance.perms.OfficerPermission',
    ),
}'''

#REST_FRAMEWORK = {
#    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.LimitOffsetPagination',
#    #'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
#        'PAGE_SIZE': 5
#}

REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_RENDERER_CLASSES': (
        'rest_framework.renderers.JSONRenderer',
        #'rest_framework.renderers.BrowsableAPIRenderer',
        'rest_framework_datatables.renderers.DatatablesRenderer',
    ),
    "EXCEPTION_HANDLER": "disturbance.exceptions.custom_exception_handler",
    #'DEFAULT_FILTER_BACKENDS': (
    #    'rest_framework_datatables.filters.DatatablesFilterBackend',
    #),
    #'DEFAULT_PAGINATION_CLASS': 'rest_framework_datatables.pagination.DatatablesPageNumberPagination',
    #'PAGE_SIZE': 20,
    #'DEFAULT_SCHEMA_CLASS': 'rest_framework.schemas.coreapi.AutoSchema'
}

USE_DJANGO_JQUERY= True
# JQUERY_URL = True
TEMPLATE_TITLE = "Disturbance Approval System"
TEMPLATE_HEADER_LOGO = "/static/disturbance/img/logo-park-stay-trunc.gif"
TEMPLATE_GROUP = "parkswildlife"

#CRISPY_TEMPLATE_PACK = 'uni_form'
CRISPY_TEMPLATE_PACK = 'bootstrap3'

MIDDLEWARE = ['csp.middleware.CSPMiddleware'] + MIDDLEWARE + [
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'disturbance.middleware.DomainDetectMiddleware',
    # 'disturbance.middleware.MemoryTrackingMiddleware',
    # 'corsheaders.middleware.CorsMiddleware',
]

# Restrict high-risk features without blocking existing scripts and map integrations.
CONTENT_SECURITY_POLICY = {
    'DIRECTIVES': {
        # django-csp otherwise adds default-src 'self', blocking legacy resources.
        'default-src': None,
        'object-src': ["'none'"],
        'base-uri': ["'self'"],
        'frame-ancestors': ["'none'"],
    },
}

# Evaluate resource restrictions before enforcing them across legacy templates.
CONTENT_SECURITY_POLICY_REPORT_ONLY = {
    'DIRECTIVES': {
        'default-src': ["'self'"],
        'script-src': ["'self'"],
        'style-src': ["'self'", "'unsafe-inline'"],
        'img-src': ["'self'", 'data:', 'https:'],
        'font-src': ["'self'", 'data:'],
        'connect-src': ["'self'"],
        'object-src': ["'none'"],
        'base-uri': ["'self'"],
        'frame-ancestors': ["'none'"],
        'form-action': ["'self'"],
        'upgrade-insecure-requests': True,
    },
}

# CORS_ORIGIN_ALLOW_ALL = True
TEMPLATES[0]['DIRS'].append(os.path.join(BASE_DIR, 'disturbance', 'templates'))
TEMPLATES[0]['DIRS'].append(os.path.join(BASE_DIR, 'disturbance','components','organisations', 'templates'))
TEMPLATES[0]['DIRS'].append(os.path.join(BASE_DIR, 'disturbance','components','emails', 'templates'))
TEMPLATES[0]['OPTIONS']['context_processors'].append('disturbance.context_processors.apiary_url')
if 'css_url' in BOOTSTRAP3:
    del BOOTSTRAP3['css_url']
#BOOTSTRAP3 = {
#    'jquery_url': '//static.dpaw.wa.gov.au/static/libs/jquery/2.2.1/jquery.min.js',
#    'base_url': '//static.dpaw.wa.gov.au/static/libs/twitter-bootstrap/3.3.6/',
#    'css_url': None,
#    'theme_url': None,
#    'javascript_url': None,
#    'javascript_in_head': False,
#    'include_jquery': False,
#    'required_css_class': 'required-form-field',
#    'set_placeholder': False,
#}
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.filebased.FileBasedCache',
        'LOCATION': os.path.join(BASE_DIR, 'disturbance', 'cache'),
        "OPTIONS": {"MAX_ENTRIES": 10000},
    }
}
SQS_LAYERS_CACHE_TIMEOUT = env('SQS_LAYERS_CACHE_TIMEOUT', 60*5) # 5 mins
SQS_LAYER_EXISTS_CACHE_TIMEOUT = env('SQS_LAYER_EXISTS_CACHE_TIMEOUT', 60*5) # 5 mins
SQS_RESPONSE_CACHE_TIMEOUT = env('SQS_RESPONSE_CACHE_TIMEOUT', 60*60) # 60 mins
LAYERS_USED_CACHE_TIMEOUT = env('LAYERS_USED_CACHE_TIMEOUT', 60*15) # 15 mins
REQUEST_TIMEOUT = env('REQUEST_TIMEOUT', 60*5) # 5mins

STATIC_ROOT=os.path.join(BASE_DIR, 'staticfiles_ds')
STATICFILES_DIRS.append(os.path.join(os.path.join(BASE_DIR, 'disturbance', 'static')))
STATICFILES_DIRS.append(os.path.join(os.path.join(BASE_DIR, 'disturbance', 'static', 'disturbance_vue')))
# DEV_STATIC = env('DEV_STATIC',False)
# DEV_STATIC_URL = env('DEV_STATIC_URL')
# if DEV_STATIC and not DEV_STATIC_URL:
#     raise ImproperlyConfigured('If running in DEV_STATIC, DEV_STATIC_URL has to be set')
DATA_UPLOAD_MAX_NUMBER_FIELDS = None
STATIC_URL = '/static/'


# Department details
SYSTEM_NAME = env('SYSTEM_NAME', 'Disturbance Approval System')
APIARY_SYSTEM_NAME = env('APIARY_SYSTEM_NAME', 'Apiary System')
SYSTEM_NAME_SHORT = env('SYSTEM_NAME_SHORT', 'DAS')
SITE_PREFIX = env('SITE_PREFIX')
SITE_PREFIX_APIARY = env('SITE_PREFIX_APIARY')
SITE_DOMAIN = env('SITE_DOMAIN')

# These are used for converting between internal and external urls
# This is useful when generating urls for emails when the current request user
# is external and the link needs to be internal or vis versa
# To get email links to work locally, set SITE_SUBDOMAIN_INTERNAL_SUFFIX=None in .env
SITE_RANCHER_CLUSTER = env("SITE_RANCHER_CLUSTER", None)
SITE_SUBDOMAIN_INTERNAL_SUFFIX = env("SITE_SUBDOMAIN_INTERNAL_SUFFIX", "-internal")
if SITE_RANCHER_CLUSTER:
    SITE_SUBDOMAIN_INTERNAL_SUFFIX += "-" + SITE_RANCHER_CLUSTER

SUPPORT_EMAIL = env('SUPPORT_EMAIL', SYSTEM_NAME_SHORT.lower() + '@' + SITE_DOMAIN).lower()
PRIVACY_POLICY_URL = env('PRIVACY_POLICY_URL', 'https://www.dbca.wa.gov.au/media/6324/download')
EXTERNAL_DAS_INFO_URL = env('EXTERNAL_DAS_INFO_URL', 'https://www.dbca.wa.gov.au/licences-and-permits/online-disturbance-approval-system')
INTERNAL_DAS_INFO_URL = env('INTERNAL_DAS_INFO_URL', 'https://dpaw.sharepoint.com/Divisions/pws/cem/SitePages/Disturbance-Approval-System-%28DAS%29.aspx')
APIARY_SUPPORT_EMAIL = env('APIARY_SUPPORT_EMAIL', SUPPORT_EMAIL).lower()
DEP_URL = env('DEP_URL','www.' + SITE_DOMAIN)
DEP_PHONE = env('DEP_PHONE','(08) 9219 9000')
DEP_PHONE_SUPPORT = env('DEP_PHONE_SUPPORT','(08) 9219 9000')
DEP_FAX = env('DEP_FAX','(08) 9423 8242')
DEP_POSTAL = env('DEP_POSTAL','Locked Bag 104, Bentley Delivery Centre, Western Australia 6983')
DEP_NAME = env('DEP_NAME','Department of Biodiversity, Conservation and Attractions')
DEP_NAME_SHORT = env('DEP_NAME_SHORT','DBCA')
SITE_URL = env('SITE_URL', 'https://' + '.'.join([SITE_PREFIX, SITE_DOMAIN]).strip('.'))
PUBLIC_URL=env('PUBLIC_URL', SITE_URL)
EMAIL_FROM = env('EMAIL_FROM', 'no-reply@' + SITE_DOMAIN).lower()
DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL', 'no-reply@' + SITE_DOMAIN).lower()
ADMIN_GROUP = env('ADMIN_GROUP', 'Disturbance Admin')
APIARY_ADMIN_GROUP = 'Apiary Admin'
DAS_APIARY_ADMIN_GROUP = 'DAS-Apiary Admin'
APIARY_PAYMENTS_OFFICERS_GROUP = 'Apiary Payments Officers'
APPROVED_DAS_EXTERNAL_USERS_GROUP = env('APPROVED_DAS_EXTERNAL_USERS_GROUP', 'Disturbance Approved External Users')
APPROVED_APIARY_EXTERNAL_USERS_GROUP = env('APPROVED_APIARY_EXTERNAL_USERS_GROUP', 'Apiary Approved External Users')
CRON_EMAIL = env('CRON_EMAIL', 'cron@' + SITE_DOMAIN).lower()
TENURE_SECTION = env('TENURE_SECTION', None)
ASSESSMENT_REMINDER_DAYS = env('ASSESSMENT_REMINDER_DAYS', 15)
MAX_QUEUE_TIME = env('MAX_QUEUE_TIME', 24) # hours
MAX_TASK_HISTORY = env('MAX_TASK_HISTORY', 60) # Days
LOG_REQUEST_STATS = env('LOG_REQUEST_STATS', False)
QS_PAGINATOR_SIZE = env('QS_PAGINATOR_SIZE', 400)

CLEAR_AFTER_DAYS_FILE_EXPORT = env('CLEAR_AFTER_DAYS_FILE_EXPORT', 7) # Days
GEO_EXPORT_FOLDER = env('GEO_EXPORT_FOLDER', 'geo_exports') # Days
if not os.path.exists('private-media' + os.sep + GEO_EXPORT_FOLDER):
    os.makedirs('private-media' + os.sep + GEO_EXPORT_FOLDER)

CRS = env('CRS', 'epsg:4326')
CRS_CARTESIAN = env('CRS_CARTESIAN', 'epsg:3043')
#GEOM_PRECISION = env('GEOM_PRECISION', 5)

OSCAR_BASKET_COOKIE_OPEN = 'das_basket'
PAYMENT_SYSTEM_ID = env('PAYMENT_SYSTEM_ID', 'S517')
PS_PAYMENT_SYSTEM_ID = PAYMENT_SYSTEM_ID
PAYMENT_SYSTEM_PREFIX = env('PAYMENT_SYSTEM_PREFIX', PAYMENT_SYSTEM_ID.replace('S','0')) # '0517'
os.environ['LEDGER_PRODUCT_CUSTOM_FIELDS'] = "('ledger_description','quantity','price_incl_tax','price_excl_tax','oracle_code')"
APIARY_URL = env('APIARY_URL', [])
CRON_NOTIFICATION_EMAIL = env('CRON_NOTIFICATION_EMAIL', NOTIFICATION_EMAIL).lower()
VERSION_NO="1.0.1"

BASE_URL='https://' + SITE_PREFIX + '.' + SITE_DOMAIN

CRON_CLASSES = [
    'appmonitor_client.cron.CronJobAppMonitorClient',
]


# CKEDITOR_CONFIGS = {
#     'default': {
#         'toolbar': 'full',
#         'height': 300,
#         #'width': 300,
#         'width': '100%',
#     },
#     'awesome_ckeditor': {
#         'toolbar': 'Basic',
#     },
# }

# CKEDITOR_5_CONFIGS = {
#     "default": {
#         "toolbar": [
#             "heading", "|",
#             "bold", "italic", "underline", "strikethrough", "code", "subscript", "superscript", "|",
#             "link", "imageUpload", "blockQuote", "insertTable", "mediaEmbed", "codeBlock", "|",
#             "bulletedList", "numberedList", "todoList", "outdent", "indent", "|",
#             "undo", "redo", "alignment", "horizontalLine", "pageBreak", "specialCharacters", "removeFormat", "|",
#             "fontSize", "fontFamily", "fontColor", "fontBackgroundColor", "|",
#             "highlight", "htmlEmbed", "sourceEditing", "findAndReplace", "selectAll", "|",
#             "exportPdf", "exportWord", "textPartLanguage", "style", "mention", "restrictedEditingException"
#         ],
#         "height": 300,
#         "width": "50%",
#     },
#     "awesome_ckeditor": {
#         "toolbar": ["bold", "italic"],
#     },
# }

BUILD_TAG = env('BUILD_TAG', hashlib.md5(os.urandom(32)).hexdigest())  # URL of the Dev app.js served by webpack & express
# DEV_APP_BUILD_URL = env('DEV_APP_BUILD_URL')  # URL of the Dev app.js served by webpack & express
GEOCODING_ADDRESS_SEARCH_TOKEN = env('GEOCODING_ADDRESS_SEARCH_TOKEN', 'ACCESS_TOKEN_NOT_FOUND')
RESTRICTED_RADIUS = 3000  # unit: [m]
DBCA_ABN = '38 052 249 024'
if env('CONSOLE_EMAIL_BACKEND', False):
   EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'


SITE_STATUS_DRAFT = 'draft'
SITE_STATUS_PENDING = 'pending'
SITE_STATUS_APPROVED = 'approved'  # This status 'approved' is assigned to the ApiarySiteOnProposal object once it's approved.  'current' is assigned to the ApiarySiteOnApproval object after that.
SITE_STATUS_DENIED = 'denied'
SITE_STATUS_CURRENT = 'current'
SITE_STATUS_NOT_TO_BE_REISSUED = 'not_to_be_reissued'
SITE_STATUS_SUSPENDED = 'suspended'
SITE_STATUS_TRANSFERRED = 'transferred'  # This status 'transferred' is assigned to the old relationship (ApiarySiteOnApproval object)
SITE_STATUS_VACANT = 'vacant'
SITE_STATUS_DISCARDED = 'discarded'

BASE_EMAIL_TEXT = ''
BASE_EMAIL_HTML = ''

# This is either 'das'/'apiary'
# default: 'das'
# This value is determined at the middleware, DomainDetectMiddleware by where the request comes from
DOMAIN_DETECTED = 'das'
HTTP_HOST_FOR_TEST = 'localhost:8071'

# Additional logging for commercialoperator
LOGGING['loggers']['disturbance'] = {
            'handlers': [],
            'level': 'DEBUG',
            'propagate': True,
        }
# Add a formatter
LOGGING['formatters']['verbose2'] = {
    "format": "%(levelname)s %(asctime)s %(name)s [Line:%(lineno)s][%(funcName)s] %(message)s"
}

# Add a handler
LOGGING['handlers']['file_apiary'] = {
    'level': 'INFO',
    'class': 'logging.handlers.RotatingFileHandler',
    'filename': os.path.join(BASE_DIR, 'logs', 'apiary.log'),
    'formatter': 'verbose2',
    'maxBytes': 5242880
}

# Add a handler
LOGGING['handlers']['request_stats'] = {
    'level': 'INFO',
    'class': 'logging.handlers.RotatingFileHandler',
    'filename': os.path.join(BASE_DIR, 'logs', 'requests.log'),
    'formatter': 'verbose',
    'maxBytes': 5242880
}
# Add a handler
LOGGING['handlers']['console']['formatter'] = 'verbose2'
LOGGING['handlers']['file']['formatter'] = 'verbose2'

# define logger
LOGGING['loggers']['apiary'] = {
    'handlers': ['file_apiary'],
    'level': 'INFO'
}
LOGGING['loggers']['request_stats'] = {
    'handlers': ['request_stats'],
    'level': 'INFO'
}
# LOGGING['loggers']['']['propagate'] = False

#import json
#print(json.dumps(LOGGING, indent=4))

# KMI_SERVER_URL = env('KMI_SERVER_URL', 'https://kb.dbca.wa.gov.au')
# DEV_APP_BUILD_URL = env('DEV_APP_BUILD_URL')  # URL of the Dev app.js served by webpack & express
ENABLE_DJANGO_LOGIN = env('ENABLE_DJANGO_LOGIN', False)
DEFAULT_AUTO_FIELD = "django.db.models.AutoField"

CSRF_TRUSTED_ORIGINS_STRING = decouple.config("CSRF_TRUSTED_ORIGINS", default='[]')
CSRF_TRUSTED_ORIGINS = json.loads(str(CSRF_TRUSTED_ORIGINS_STRING))
CSRF_COOKIE_SECURE  = env('CSRF_COOKIE_SECURE', True)
FILE_UPLOAD_PERMISSIONS = None
NUMBER_OF_QUEUE_JOBS = env('NUMBER_OF_QUEUE_JOBS', 3)
MAX_NUM_ROWS_MODEL_EXPORT = env('MAX_NUM_ROWS_MODEL_EXPORT', 100000)

RUNNING_DEVSERVER = len(sys.argv) > 1 and sys.argv[1] == "runserver"

# Make sure this returns true when in local development
# so you can use the vite dev server with hot module reloading
DJANGO_VITE_DEV_MODE = RUNNING_DEVSERVER and EMAIL_INSTANCE == "DEV" and DEBUG is True

STATIC_URL_PREFIX = "/static/disturbance_vue/" if DJANGO_VITE_DEV_MODE else "disturbance_vue/"

DJANGO_VITE = {
  "default": {
    "dev_mode": DJANGO_VITE_DEV_MODE,
    "manifest_path": os.path.join(
        BASE_DIR, "disturbance", "static", "disturbance_vue", "manifest.json"
    ),
    "dev_server_host": "localhost", # Default host for vite (can change if needed)
    "dev_server_port": 5173, # Default port for vite (can change if needed)
    "static_url_prefix": STATIC_URL_PREFIX,
  }
}

VUE3_ENTRY_SCRIPT = env(
  "VUE3_ENTRY_SCRIPT",
  default="src/main.js", # This path will be auto prefixed with the       static_url_prefix from DJANGO_VITE above
) # Path of the vue3 entry point script served by vite

# Use git commit hash for purging cache in browser for deployment changes
GIT_COMMIT_HASH = os.popen(
    f"cd {BASE_DIR}; git log -1 --format=%H"
).read()
GIT_COMMIT_DATE = os.popen(
    f"cd {BASE_DIR}; git log -1 --format=%cd"
).read()
if len(GIT_COMMIT_HASH) == 0:
    GIT_COMMIT_HASH = os.popen("cat /app/git_hash").read()
    if len(GIT_COMMIT_HASH) == 0:
        logger.error("No git hash available to tag urls for pinned caching")
APPLICATION_VERSION = env("APPLICATION_VERSION", "1.0.0") + "-" + GIT_COMMIT_HASH[:7]
SESSION_ENGINE = 'django.contrib.sessions.backends.file'
SESSION_FILE_PATH = decouple.config('SESSION_FILE_PATH', default='/app/session_store/')
SESSION_COOKIE_SECURE = env('SESSION_COOKIE_SECURE', True)
SESSION_COOKIE_HTTPONLY = env('SESSION_COOKIE_HTTPONLY', True)
SESSION_SAVE_EVERY_REQUEST = env("SESSION_SAVE_EVERY_REQUEST", True)
SESSION_COOKIE_AGE = env("SESSION_COOKIE_AGE", 7200)