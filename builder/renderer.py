import base64
import hashlib
import re
import shutil
import tomllib
from datetime import date
from pathlib import Path
from typing import Any, cast

import jinja2
import markdown
from PIL import Image

from builder.checks import check_internal_links, check_unreferenced_static
from builder.config import (
    DATA_DIR,
    NOTES_DIR,
    OUT_DIR,
    STATIC_DIR,
    STATIC_ROOT_DIR,
    TEMPLATES_DIR,
    author,
    byline,
    default_description,
    default_title,
    domain,
    language,
    og_locale,
    site_name,
    social_profiles,
)
from builder.extensions import get_markdown_instance
from builder.feeds import generate_atom, generate_rss, generate_sitemap
from builder.fonts import build_font_awesome, build_google_sans_code, short_hash
from builder.log import BuildError, BuildLog, bold, dim
from builder.og import generate_share_images, share_image_alt, share_image_path
from builder.structured_data import graph_for, to_json

KNOWN_META_KEYS: frozenset[str] = frozenset({
    'title',
    'description',
    'tags',
    'published',
    'modified',
    'template',
    'related',
})

# Values left over from notes/wip/!template.md, which mean a post isn't ready
PLACEHOLDERS: frozenset[str] = frozenset({'TITLE', 'DESCRIPTION', 'TAG', 'OTHER TAG'})
PLACEHOLDER_DATE: date = date(2025, 1, 1)
TAG_SLUG_RE = re.compile(r'^[a-z0-9-]+$')

# Reading speed used to estimate a post's length; code blocks and tables aren't counted
WORDS_PER_MINUTE = 250
UNCOUNTED_RE = re.compile(r'<(pre|table)\b.*?</\1>', re.S)
TAG_RE = re.compile(r'<[^>]+>')
WORD_RE = re.compile(r"\w+(?:['’]\w+)*")

# Search engines cut meta descriptions at around this many characters
MAX_DESCRIPTION_LENGTH = 160

# Pages served from a fixed file instead of a pretty /slug/ URL
SPECIAL_PATHS: dict[str, str] = {'index': '', '404': '404.html'}

# Matches a {cards: section limit=N more=/url/} shortcode on its own line
CARDS_RE = re.compile(r'<p>\{cards:\s*(\w+)((?:\s+\w+=\S+?)*)\s*\}</p>')
CARD_REQUIRED_KEYS: frozenset[str] = frozenset({'role', 'org', 'dates', 'logo', 'logo_height', 'highlights'})

# Matches a Font Awesome <i> tag that screen readers would otherwise announce
ICON_RE = re.compile(r'<i (?![^>]*\baria-hidden=)([^>]*\bclass="[^"]*\bfa-[^"]*"[^>]*)>')

# Pages that list posts, so they change whenever a post is published
POST_LIST_TEMPLATES: frozenset[str] = frozenset({'index', 'blog-index'})

# Inline anti-FOUC script applied before first paint; hashed automatically for the meta CSP
THEME_INIT_SCRIPT = (
    "try{const s=localStorage.getItem('color-scheme');"
    "if(s==='light'||s==='dark')document.documentElement.dataset.colorScheme=s}catch{}"
)
FA_CSS_PLACEHOLDER = '__FA_CSS_URL__'

Page = dict[str, Any]
ResumeData = dict[str, list[dict[str, Any]]]


def build_csp(inline_script: str = THEME_INIT_SCRIPT) -> str:
    digest = base64.b64encode(hashlib.sha256(inline_script.encode('utf-8')).digest()).decode('ascii')
    return (
        "default-src 'self'; "
        f"script-src 'self' 'sha256-{digest}'; "
        "style-src 'self'; "
        "img-src 'self'; "
        "font-src 'self'; "
        "object-src 'none'; "
        "base-uri 'self'; "
        "form-action 'self'"
    )


def parse_date(value: str | None, source: str | None = None, field: str | None = None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as e:
        where = f' in {source}' if source else ''
        label = f' ({field})' if field else ''
        raise BuildError(f'Invalid date{label}{where}: {value!r} (expected YYYY-MM-DD)') from e


def format_date(d: date | None) -> str | None:
    return f'{d:%B} {d.day}, {d.year}' if d else None


def hide_icons(html: str) -> str:
    """Hides Font Awesome icons from screen readers; they're decorative, and their glyphs read as junk."""
    return ICON_RE.sub(r'<i \1 aria-hidden="true">', html)


def count_words(html: str) -> int:
    return len(WORD_RE.findall(TAG_RE.sub(' ', UNCOUNTED_RE.sub(' ', html))))


def check_post_ready(post: Page) -> str | None:
    """Returns why a post in notes/blog/ isn't ready to publish, or None if it is."""
    if not post['title_raw']:
        return 'it has no title (missing front matter?)'
    leftovers = sorted(PLACEHOLDERS & {post['title_raw'], post['description'], *post['tags']})
    if leftovers:
        return f'it still has template placeholders: {", ".join(leftovers)}'
    invalid_tags = [tag for tag in post['tags'] if not TAG_SLUG_RE.match(tag)]
    if invalid_tags:
        return f'it has invalid tag(s) (expected lowercase slug ^[a-z0-9-]+$): {", ".join(invalid_tags)}'
    sentinel_dates = [
        field for field in ('published', 'modified') if post.get(field) == PLACEHOLDER_DATE
    ]
    if sentinel_dates:
        return f'it still has the template date {PLACEHOLDER_DATE.isoformat()} in: {", ".join(sentinel_dates)}'
    return None


def read_note(input_path: Path, md: markdown.Markdown, log: BuildLog) -> Page:
    md.reset()
    html = md.convert(input_path.read_text(encoding='utf-8'))
    raw_meta: dict[str, list[str]] = getattr(md, 'Meta', {})

    unknown_keys = raw_meta.keys() - KNOWN_META_KEYS
    if unknown_keys:
        log.warn(f'Unknown front matter in {input_path.name}: {", ".join(sorted(unknown_keys))}')

    meta = {key: values[0] for key, values in raw_meta.items() if values}
    slug = input_path.stem
    path = SPECIAL_PATHS.get(slug, f'{slug}/')
    published = parse_date(meta.get('published'), input_path.name, 'published')
    modified = parse_date(meta.get('modified'), input_path.name, 'modified')
    word_count = count_words(html)

    if 'description' not in meta and slug != 'index':
        log.warn(f'No description in {input_path.name}; the site description is used instead')
    elif len(meta.get('description', '')) > MAX_DESCRIPTION_LENGTH:
        log.warn(
            f'Description in {input_path.name} is over {MAX_DESCRIPTION_LENGTH} characters, '
            'so search results will cut it off'
        )

    return {
        'md_html': html,
        'slug': slug,
        'path': path,
        'template': meta.get('template', 'default'),
        'title': f'{meta["title"]} - {author}' if meta.get('title') else default_title,
        'title_raw': meta.get('title', ''),
        'description': meta.get('description', default_description),
        'tags': raw_meta.get('tags', []),
        'modified': modified,
        'modified_formatted': format_date(modified),
        'published': published,
        'published_formatted': format_date(published),
        'url': domain + path,
        'url_absolute': '/' + path,
        'word_count': word_count,
        'length': max(1, round(word_count / WORDS_PER_MINUTE)),
        'related': raw_meta.get('related', []),
    }


def _logo_width(filename: str, target_height: int) -> int:
    path = STATIC_DIR / 'assets' / filename
    if not path.is_file():
        raise BuildError(f'Logo not found: /static/assets/{filename}')
    with Image.open(path) as image:
        return round(image.width * target_height / image.height)


def load_resume_data() -> ResumeData:
    path = DATA_DIR / 'resume.toml'
    try:
        with path.open('rb') as f:
            raw = tomllib.load(f)
    except tomllib.TOMLDecodeError as e:
        raise BuildError(f'Invalid {path.name}: {e}') from e

    data: ResumeData = {}
    for section, entries in raw.items():
        if not isinstance(entries, list):
            continue
        for i, entry in enumerate(entries):
            missing = CARD_REQUIRED_KEYS - entry.keys()
            if missing:
                raise BuildError(f'{path.name}: {section}[{i}] is missing {", ".join(sorted(missing))}')
            entry['logo_width'] = _logo_width(entry['logo'], entry['logo_height'])
            if entry.get('logo_dark'):
                entry['logo_dark_width'] = _logo_width(entry['logo_dark'], entry['logo_height'])
        data[section] = entries
    return data


def expand_cards(page: Page, j2env: jinja2.Environment, resume_data: ResumeData) -> None:
    cards = cast(Any, j2env.get_template('_cards.html').module).cards

    def replace(m: re.Match[str]) -> str:
        section = m.group(1)
        if section not in resume_data:
            raise BuildError(f'Unknown cards section in {page["slug"]}: {section}')
        options = dict(option.split('=', 1) for option in m.group(2).split())
        unknown = options.keys() - {'limit', 'more'}
        if unknown:
            raise BuildError(f'Unknown cards option in {page["slug"]}: {", ".join(sorted(unknown))}')
        entries = resume_data[section]
        if 'limit' in options:
            try:
                limit = int(options['limit'])
                if limit < 0:
                    raise ValueError
            except ValueError as e:
                raise BuildError(f'Invalid cards limit in {page["slug"]}: {options["limit"]!r}') from e
            entries = entries[:limit]
        return str(cards(section, entries, more=options.get('more')))

    html = CARDS_RE.sub(replace, page['md_html'])
    if '{cards:' in html:
        raise BuildError(f'Malformed cards shortcode in {page["slug"]}: it must be on a line of its own')
    page['md_html'] = html


def link_adjacent_posts(published_posts: list[Page]) -> None:
    # Posts are sorted newest first
    for i, post in enumerate(published_posts):
        newer = published_posts[i - 1] if i > 0 else None
        older = published_posts[i + 1] if i + 1 < len(published_posts) else None
        post['newer'] = {'title_raw': newer['title_raw'], 'url_absolute': newer['url_absolute']} if newer else None
        post['older'] = {'title_raw': older['title_raw'], 'url_absolute': older['url_absolute']} if older else None


def link_related_posts(posts: list[Page], published_posts: list[Page]) -> None:
    by_slug = {post['slug']: post for post in published_posts}
    for post in posts:
        unknown = [slug for slug in post['related'] if slug not in by_slug]
        if unknown:
            raise BuildError(f'Unknown related post in {post["slug"]}.md: {", ".join(unknown)}')
        post['related_posts'] = [
            {'title_raw': by_slug[slug]['title_raw'], 'url_absolute': by_slug[slug]['url_absolute']}
            for slug in post['related']
        ]


def read_drafts(md: markdown.Markdown, log: BuildLog) -> list[Page]:
    """Reads the drafts in notes/wip/, which only dev builds render, at /wip/<slug>/."""
    drafts: list[Page] = []
    for input_path in sorted((NOTES_DIR / 'wip').glob('*.md')):
        # Skips !template.md
        if input_path.name.startswith('!'):
            continue
        draft = read_note(input_path, md, log)
        slug = f'wip/{input_path.stem}'
        path = f'{slug}/'
        draft.update({
            'slug': slug,
            'path': path,
            'url': domain + path,
            'url_absolute': '/' + path,
            'template': 'blog',
            'draft': True,
        })
        if not draft['title_raw']:
            draft['title_raw'] = input_path.stem
            draft['title'] = f'{input_path.stem} - {author}'
        drafts.append(draft)
    return sorted(drafts, key=lambda p: p['published'] or date.min, reverse=True)


def make_drafts_page(drafts: list[Page]) -> Page:
    path = 'wip/'
    return {
        'md_html': '',
        'slug': 'wip',
        'path': path,
        'template': 'wip-index',
        'title': f'Drafts - {author}',
        'title_raw': 'Drafts',
        'description': 'Drafts in notes/wip/, rendered by the dev server only.',
        'tags': [],
        'drafts': drafts,
        'draft': True,
        'modified': None,
        'modified_formatted': None,
        'published': None,
        'published_formatted': None,
        'url': domain + path,
        'url_absolute': '/' + path,
        'word_count': 0,
        'length': None,
        'related': [],
    }


def make_tag_pages(published_posts: list[Page]) -> list[Page]:
    tags = sorted({tag for post in published_posts for tag in post['tags']})
    pages: list[Page] = []
    for tag in tags:
        tagged = [post for post in published_posts if tag in post['tags']]
        modified = max(post['modified'] or post['published'] for post in tagged)
        path = f'tags/{tag}/'
        pages.append({
            'md_html': '',
            'slug': f'tags/{tag}',
            'path': path,
            'template': 'tag',
            'title': f'Posts tagged #{tag} - {author}',
            'title_raw': f'Posts tagged #{tag}',
            'description': f'Blog posts tagged #{tag}.',
            'tags': [],
            'tag': tag,
            'tagged_posts': tagged,
            'modified': modified,
            'modified_formatted': format_date(modified),
            'published': None,
            'published_formatted': None,
            'url': domain + path,
            'url_absolute': '/' + path,
            'word_count': 0,
            'length': None,
            'related': [],
        })
    return pages


def _prepare_static(staging_dir: Path, dev: bool) -> str:
    staging_static = staging_dir / 'static'
    if dev:
        # Symlink each child of static/ so rebuilds stay fast while generated fonts/ stay inside staging
        staging_static.mkdir(parents=True, exist_ok=True)
        for child in sorted(STATIC_DIR.iterdir()):
            if child.name == '.DS_Store' or child.name.endswith('~'):
                continue
            (staging_static / child.name).symlink_to(child, target_is_directory=child.is_dir())
        detail = 'linked'
    else:
        images_dir = (STATIC_DIR / 'images').resolve()

        def ignore_static(directory: str, names: list[str]) -> set[str]:
            ignored = {name for name in names if name == '.DS_Store' or name.endswith('~')}
            if Path(directory).resolve() == images_dir and 'wip' in names:
                ignored.add('wip')
            return ignored

        shutil.copytree(STATIC_DIR, staging_static, ignore=ignore_static)
        files = [f for f in staging_static.rglob('*') if f.is_file()]
        detail = f'{len(files)} files, {sum(f.stat().st_size for f in files) / 1e6:.1f} MB'

    root_files = [
        f for f in STATIC_ROOT_DIR.iterdir()
        if f.is_file() and f.name != '.DS_Store' and not f.name.endswith('~')
    ]
    for filepath in root_files:
        shutil.copy2(filepath, staging_dir / filepath.name)
    return f'{detail} + {len(root_files)} root files'


def _make_asset_url(staging_dir: Path) -> Any:
    cache: dict[str, str] = {}

    def asset_url(path: str) -> str:
        if path in cache:
            return cache[path]
        target = staging_dir / path.lstrip('/')
        if not target.is_file():
            raise BuildError(f'Static asset not found for cache-busting: {path}')
        digest = short_hash(target.read_bytes())
        result = f'{path}?v={digest}'
        cache[path] = result
        return result

    return asset_url


def render_notes(
    md: markdown.Markdown,
    j2env: jinja2.Environment,
    log: BuildLog,
    dev: bool,
) -> tuple[list[Page], list[Page], list[Page], list[tuple[Page, str]]]:
    blog_pages = [read_note(p, md, log) for p in sorted((NOTES_DIR / 'blog').rglob('*.md'))]

    # Every file in notes/blog/ gets deployed, so a draft there fails the production build
    not_ready = [f'{post["slug"]}.md: {reason}' for post in blog_pages if (reason := check_post_ready(post))]
    if not_ready:
        message = 'Unfinished posts in notes/blog/ (move drafts to notes/wip/):\n' + '\n'.join(not_ready)
        if not dev:
            raise BuildError(message)
        log.warn(message)
    meta_pages = [read_note(p, md, log) for p in sorted((NOTES_DIR / 'meta').rglob('*.md'))]
    posts = sorted(blog_pages, key=lambda p: p['published'] or date.min, reverse=True)
    published_posts = [p for p in posts if p['published']]
    # Drafts stay out of posts, so they never show up in post lists, tag pages, or feeds
    drafts = read_drafts(md, log) if dev else []
    link_adjacent_posts(published_posts)
    link_related_posts(posts + drafts, published_posts)

    for post in blog_pages + drafts:
        if '<h1' in post['md_html']:
            log.warn(f'{post["slug"]}.md has a # heading; the post title is the h1, so start sections at ##')

    resume_data = load_resume_data()
    for page in meta_pages:
        expand_cards(page, j2env, resume_data)

    # The home page and blog index list posts, so publishing one changes them; the sitemap and footer show that date
    if published_posts:
        newest = published_posts[0]['published']
        for page in meta_pages:
            if page['template'] in POST_LIST_TEMPLATES and (page['modified'] is None or page['modified'] < newest):
                page['modified'] = newest
                page['modified_formatted'] = format_date(newest)

    pages = posts + meta_pages + make_tag_pages(published_posts)
    if dev:
        pages += drafts + [make_drafts_page(drafts)]
    for page in pages:
        page['og_image'] = share_image_path(page)
        page['og_image_alt'] = share_image_alt(page)
    for page in pages:
        nodes = None if page.get('draft') else graph_for(page, resume_data)
        page['structured_data'] = to_json(nodes) if nodes else None

    seen: set[str] = set()
    for page in pages:
        if page['slug'] in seen:
            raise BuildError(f'Duplicate page slug: {page["slug"]}')
        seen.add(page['slug'])

    rendered: list[tuple[Page, str]] = []
    for page in pages:
        template = j2env.get_template(f'{page["template"]}.html')
        html = template.render(page, page=page, posts=posts, drafts=drafts)
        rendered.append((page, html))

    return pages, posts, drafts, rendered


def build(dev: bool = False, verbose: bool = True, allow_missing_fa: bool = False) -> None:
    log = BuildLog(verbose)
    if verbose:
        site = domain.removeprefix('https://').rstrip('/')
        print(f'{bold(site)} {dim("dev build" if dev else "production build")}', flush=True)

    # Build into a staging directory, then swap it in so out/ is never half-built
    staging_dir = OUT_DIR.with_name(OUT_DIR.name + '.tmp')
    old_dir = OUT_DIR.with_name(OUT_DIR.name + '.old')
    for d in (staging_dir, old_dir):
        if d.exists():
            shutil.rmtree(d)
    staging_dir.mkdir(parents=True)

    md = get_markdown_instance()
    j2env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=True,
    )

    try:
        with log.step('Static assets') as step:
            step.detail = _prepare_static(staging_dir, dev)

        with log.step('Text fonts') as step:
            preload_url, font_count, font_bytes = build_google_sans_code(staging_dir / 'static')
            step.detail = f'{font_count} WOFF2, {font_bytes / 1024:.1f} KB'

        cast(dict[str, Any], j2env.globals).update(
            site_name=site_name,
            default_title=default_title,
            author=author,
            byline=byline,
            domain=domain,
            language=language,
            og_locale=og_locale,
            social_profiles=social_profiles,
            dev=dev,
            csp=build_csp(THEME_INIT_SCRIPT),
            theme_init_script=THEME_INIT_SCRIPT,
            google_sans_code_preload_url=preload_url,
            fa_css_placeholder=FA_CSS_PLACEHOLDER,
            asset_url=_make_asset_url(staging_dir),
        )

        with log.step('Pages') as step:
            pages, posts, drafts, rendered = render_notes(md, j2env, log, dev)
            published_posts = [p for p in posts if p['published']]
            step.detail = f'{len(pages)} pages, {len(published_posts)} posts'
            if dev:
                step.detail += f', {len(drafts)} drafts'

        with log.step('Icon fonts') as step:
            css_texts = [(STATIC_DIR / 'style.css').read_text(encoding='utf-8')]
            js_dir = STATIC_DIR / 'js'
            js_texts = [p.read_text(encoding='utf-8') for p in sorted(js_dir.glob('*.js'))] if js_dir.is_dir() else []
            fa_css_url, icon_count, fa_bytes = build_font_awesome(
                staging_dir / 'static',
                (html for _, html in rendered),
                css_texts,
                js_texts,
                allow_missing=dev or allow_missing_fa,
                log=log,
            )
            for page, html in rendered:
                output_path = staging_dir / page['path']
                if page['path'] == '' or page['path'].endswith('/'):
                    output_path = output_path / 'index.html'
                output_path.parent.mkdir(parents=True, exist_ok=True)
                final_html = hide_icons(html.replace(FA_CSS_PLACEHOLDER, fa_css_url))
                output_path.write_text(final_html, encoding='utf-8')
            step.detail = f'{icon_count} icons, {fa_bytes / 1024:.1f} KB'

        with log.step('Share images') as step:
            images, drawn = generate_share_images(pages, staging_dir)
            step.detail = f'{images} images, {drawn} redrawn'

        with log.step('Feeds') as step:
            # Tag pages are blocked in robots.txt, the 404 page isn't a real page, and drafts are dev-only
            sitemap_pages = [p for p in pages if p['slug'] != '404' and p['template'] != 'tag' and not p.get('draft')]
            generate_sitemap(sitemap_pages, staging_dir)
            generate_rss(published_posts, staging_dir)
            generate_atom(published_posts, staging_dir)
            step.detail = 'sitemap, RSS, Atom'

        with log.step('Checks') as step:
            links_ok = check_internal_links(staging_dir)
            if dev:
                step.detail = f'{links_ok} links OK'
            else:
                static_ok = check_unreferenced_static(staging_dir)
                step.detail = f'{links_ok} links, {static_ok} static files OK'
    except Exception:
        shutil.rmtree(staging_dir)
        raise

    if OUT_DIR.exists():
        OUT_DIR.rename(old_dir)
    staging_dir.rename(OUT_DIR)
    if old_dir.exists():
        # rmtree removes any static/ symlinks without following them
        shutil.rmtree(old_dir)

    log.done(f'Built {len(pages)} pages' + ('' if dev else f' {dim("→")} {OUT_DIR.relative_to(OUT_DIR.parent)}/'))
