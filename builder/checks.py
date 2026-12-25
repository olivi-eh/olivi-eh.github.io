import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

from builder.config import STATIC_DIR
from builder.log import BuildError
from builder.og import PROFILE_PATH

CSS_URL_RE = re.compile(r'url\(\s*["\']?([^"\')]+)["\']?\s*\)')


class LinkCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            if name in ('href', 'src') and value and value.startswith('/') and not value.startswith('//'):
                self.links.append(value)


def check_internal_links(out_dir: Path) -> int:
    broken: list[str] = []
    checked = 0
    for page in sorted(out_dir.rglob('*.html')):
        collector = LinkCollector()
        collector.feed(page.read_text(encoding='utf-8'))
        checked += len(collector.links)
        for link in collector.links:
            target = out_dir / unquote(urlparse(link).path).lstrip('/')
            if target.is_dir():
                target = target / 'index.html'
            if not target.exists():
                broken.append(f'{page.relative_to(out_dir)}: {link}')

    if broken:
        raise BuildError(f'{len(broken)} broken internal link(s):\n' + '\n'.join(broken))
    return checked


def check_unreferenced_static(out_dir: Path) -> int:
    """Fails production builds if any file under out/static/ is unreferenced by HTML, CSS, or Python generators."""
    out_resolved = out_dir.resolve()
    static_root = out_resolved / 'static'
    if not static_root.is_dir():
        return 0

    referenced: set[str] = set()

    # 1. HTML href and src attributes
    for page in sorted(out_resolved.rglob('*.html')):
        collector = LinkCollector()
        collector.feed(page.read_text(encoding='utf-8'))
        for link in collector.links:
            clean = unquote(urlparse(link).path).lstrip('/')
            if clean.startswith('static/'):
                referenced.add(clean)

    # 2. CSS url(...) references (both root-relative and stylesheet-relative)
    for css_file in sorted(out_resolved.rglob('*.css')):
        css_text = css_file.read_text(encoding='utf-8')
        for m in CSS_URL_RE.finditer(css_text):
            raw_url = m.group(1).strip()
            parsed = urlparse(raw_url)
            if parsed.scheme or parsed.netloc:
                continue
            url_path = unquote(parsed.path)
            if not url_path:
                continue
            if url_path.startswith('/'):
                clean = url_path.lstrip('/')
                if clean.startswith('static/'):
                    referenced.add(clean)
            else:
                resolved = (css_file.parent / url_path).resolve()
                if resolved.is_relative_to(out_resolved):
                    rel = resolved.relative_to(out_resolved).as_posix()
                    if rel.startswith('static/'):
                        referenced.add(rel)

    # 3. Assets referenced directly by Python code (builder/og.py and builder/structured_data.py)
    for py_asset in (PROFILE_PATH,):
        if py_asset.is_relative_to(STATIC_DIR):
            referenced.add('static/' + py_asset.relative_to(STATIC_DIR).as_posix())

    actual = sorted(
        f.relative_to(out_resolved).as_posix()
        for f in static_root.rglob('*')
        if f.is_file()
    )
    unreferenced = [path for path in actual if path not in referenced]
    if unreferenced:
        raise BuildError(f'{len(unreferenced)} unreferenced file(s) in static/:\n' + '\n'.join(unreferenced))
    return len(actual)
