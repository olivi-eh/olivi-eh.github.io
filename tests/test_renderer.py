import base64
import hashlib
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import pytest

from builder.log import BuildError
from builder.renderer import THEME_INIT_SCRIPT, build_csp, check_post_ready, parse_date


def _make_post(**overrides: Any) -> dict[str, Any]:
    post: dict[str, Any] = {
        'title_raw': 'A real post',
        'description': 'A real description.',
        'tags': ['meta', 'web-dev'],
        'published': date(2026, 6, 15),
        'modified': date(2026, 6, 15),
    }
    post.update(overrides)
    return post


def test_check_post_ready_accepts_valid_post() -> None:
    assert check_post_ready(_make_post()) is None


def test_check_post_ready_rejects_missing_title() -> None:
    reason = check_post_ready(_make_post(title_raw=''))
    assert reason is not None
    assert 'no title' in reason


@pytest.mark.parametrize(
    'overrides',
    [
        {'title_raw': 'TITLE'},
        {'description': 'DESCRIPTION'},
        {'tags': ['TAG']},
        {'tags': ['OTHER TAG']},
    ],
)
def test_check_post_ready_rejects_template_placeholders(overrides: dict[str, Any]) -> None:
    reason = check_post_ready(_make_post(**overrides))
    assert reason is not None
    assert 'template placeholders' in reason


@pytest.mark.parametrize('bad_tag', ['Other Tag', 'UPPER', 'snake_case', 'a/b', 'hello!'])
def test_check_post_ready_rejects_invalid_tag_slugs(bad_tag: str) -> None:
    reason = check_post_ready(_make_post(tags=['meta', bad_tag]))
    assert reason is not None
    assert 'invalid tag' in reason


@pytest.mark.parametrize('field', ['published', 'modified'])
def test_check_post_ready_rejects_sentinel_template_date(field: str) -> None:
    reason = check_post_ready(_make_post(**{field: date(2025, 1, 1)}))
    assert reason is not None
    assert '2025-01-01' in reason


def test_parse_date_rejects_invalid_iso_string() -> None:
    with pytest.raises(BuildError, match='Invalid date'):
        parse_date('2026-13-99', 'post.md', 'published')


def test_build_csp_hashes_inline_script() -> None:
    csp = build_csp(THEME_INIT_SCRIPT)
    expected = base64.b64encode(hashlib.sha256(THEME_INIT_SCRIPT.encode('utf-8')).digest()).decode('ascii')
    assert f"'sha256-{expected}'" in csp
    assert "style-src 'self'" in csp


class _HeadInspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.csp: str = ''
        self.in_inline_script = False
        self.current_script: list[str] = []
        self.inline_scripts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        if tag == 'meta' and (attr_map.get('http-equiv') or '').lower() == 'content-security-policy':
            self.csp = attr_map.get('content') or ''
        elif tag == 'script' and 'src' not in attr_map and attr_map.get('type') != 'application/ld+json':
            self.in_inline_script = True
            self.current_script = []

    def handle_data(self, data: str) -> None:
        if self.in_inline_script:
            self.current_script.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == 'script' and self.in_inline_script:
            self.inline_scripts.append(''.join(self.current_script))
            self.in_inline_script = False


def test_built_site_csp_charset_and_zero_third_party_hosts() -> None:
    out_dir = Path(__file__).parent.parent / 'out'
    if not out_dir.is_dir():
        pytest.skip('out/ has not been built yet')

    html_files = sorted(out_dir.rglob('*.html'))
    assert html_files
    for page in html_files:
        text = page.read_text(encoding='utf-8')
        assert text.find('<meta charset="utf-8">') < 128, f'{page} charset too late'
        for forbidden in ('googletagmanager.com', 'google-analytics.com', 'fonts.googleapis.com', 'fonts.gstatic.com'):
            assert forbidden not in text, f'{page} still references {forbidden}'

        inspector = _HeadInspector()
        inspector.feed(text)
        assert inspector.csp, f'{page} missing meta CSP'
        assert len(inspector.inline_scripts) == 1, f'{page} unexpected inline script count'
        digest = base64.b64encode(hashlib.sha256(inspector.inline_scripts[0].encode('utf-8')).digest()).decode('ascii')
        assert f"'sha256-{digest}'" in inspector.csp, f'{page} CSP hash mismatch'
