from pathlib import Path
from zoneinfo import ZoneInfo

# Paths relative to repository root
ROOT_DIR = Path(__file__).parent.parent.resolve()
OUT_DIR = ROOT_DIR / 'out'
DATA_DIR = ROOT_DIR / 'data'
STATIC_DIR = ROOT_DIR / 'static'
STATIC_ROOT_DIR = ROOT_DIR / 'static-root'
NOTES_DIR = ROOT_DIR / 'notes'
TEMPLATES_DIR = ROOT_DIR / 'templates'

# Site Metadata Configuration
site_name = 'Olivier Bourgeois'
default_title = 'Olivier Bourgeois: Kubernetes, DevEx, and curiosity'
default_description = 'Olivier Bourgeois is a Canadian developer advocate working on Kubernetes, secure AI agents, and open source. Writing on tech, travel, urbanism, and curious living.'
author = 'Olivier Bourgeois'
# Shown under the name in the site header, one line per sentence (only the first up to tablets), and on the default share image as one paragraph
byline = (
    'Engineering secure cloud platforms and polished developer experiences.',
    'Tech, travel, urbanism, and curious living.',
)
domain = 'https://olivi-eh.dev/'
language = 'en-ca'

# Timezone used to turn front matter dates into feed timestamps
timezone = ZoneInfo('America/Toronto')

# Profiles that are me: listed as sameAs in structured data, and links to them get rel="me"
social_profiles = [
    'https://github.com/olivi-eh',
    'https://www.linkedin.com/in/olivi-eh/',
    'https://bsky.app/profile/olivi-eh.dev',
    'https://www.instagram.com/olivi_eh/',
    'https://medium.com/@olivi-eh',
    'https://dev.to/olivi-eh',
]
