from dataclasses import dataclass
from pathlib import Path
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class SocialProfile:
    name: str
    url: str
    icon: str
    header: bool = False


# Paths relative to repository root
ROOT_DIR: Path = Path(__file__).parent.parent.resolve()
OUT_DIR: Path = ROOT_DIR / 'out'
DATA_DIR: Path = ROOT_DIR / 'data'
STATIC_DIR: Path = ROOT_DIR / 'static'
STATIC_ROOT_DIR: Path = ROOT_DIR / 'static-root'
NOTES_DIR: Path = ROOT_DIR / 'notes'
TEMPLATES_DIR: Path = ROOT_DIR / 'templates'
FA_PRO_DIR: Path = ROOT_DIR / 'vendor' / 'fa-pro'

# Site Metadata Configuration
site_name: str = 'Olivier Bourgeois'
default_title: str = 'Olivier Bourgeois: Kubernetes, DevEx, and curiosity'
default_description: str = (
    'Olivier Bourgeois is a Canadian developer advocate working on Kubernetes, secure AI agents, '
    'and open source. Writing on tech, travel, urbanism, and curious living.'
)
author: str = 'Olivier Bourgeois'
# Shown under the name in the site header, one line per sentence (only the first up to tablets),
# and on the default share image as one paragraph
byline: tuple[str, ...] = (
    'Engineering secure cloud platforms and polished developer experiences.',
    'Tech, travel, urbanism, and curious living.',
)
domain: str = 'https://olivi-eh.dev/'
language: str = 'en-CA'
og_locale: str = language.replace('-', '_')

# Timezone used to turn front matter dates into feed timestamps
timezone: ZoneInfo = ZoneInfo('America/Toronto')

# Profiles that are me: listed as sameAs in structured data, links to them get rel="me",
# and header=True entries appear in the site navigation bar
social_profiles: tuple[SocialProfile, ...] = (
    SocialProfile('GitHub', 'https://github.com/olivi-eh', 'fa-brands fa-github', header=True),
    SocialProfile('LinkedIn', 'https://www.linkedin.com/in/olivi-eh/', 'fa-brands fa-linkedin', header=True),
    SocialProfile('Bluesky', 'https://bsky.app/profile/olivi-eh.dev', 'fa-brands fa-bluesky', header=True),
    SocialProfile('Instagram', 'https://www.instagram.com/olivi_eh/', 'fa-brands fa-instagram'),
    SocialProfile('Medium', 'https://medium.com/@olivi-eh', 'fa-brands fa-medium'),
    SocialProfile('DEV', 'https://dev.to/olivi-eh', 'fa-brands fa-dev'),
)
social_profile_urls: list[str] = [profile.url for profile in social_profiles]
