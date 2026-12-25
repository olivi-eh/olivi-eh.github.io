from pathlib import Path

import pytest

from builder.checks import check_internal_links, check_unreferenced_static
from builder.log import BuildError


def test_check_internal_links_strips_query_strings_and_catches_broken(tmp_path: Path) -> None:
    (tmp_path / 'static').mkdir()
    (tmp_path / 'static' / 'style.css').write_text('body{}', encoding='utf-8')
    (tmp_path / 'about').mkdir()
    (tmp_path / 'about' / 'index.html').write_text('<a href="/">Home</a>', encoding='utf-8')
    (tmp_path / 'index.html').write_text(
        '<link rel="stylesheet" href="/static/style.css?v=1234abcd"><a href="/about/">About</a>',
        encoding='utf-8',
    )

    assert check_internal_links(tmp_path) == 3

    (tmp_path / 'index.html').write_text('<a href="/missing/">Nope</a>', encoding='utf-8')
    with pytest.raises(BuildError, match='broken internal link'):
        check_internal_links(tmp_path)


def test_check_unreferenced_static_scans_html_css_and_flags_orphans(tmp_path: Path) -> None:
    (tmp_path / 'static' / 'assets').mkdir(parents=True)
    (tmp_path / 'static' / 'fonts' / 'webfonts').mkdir(parents=True)
    (tmp_path / 'static' / 'assets' / 'profile.jpg').write_bytes(b'jpg')
    (tmp_path / 'static' / 'assets' / 'bg.png').write_bytes(b'png')
    (tmp_path / 'static' / 'fonts' / 'webfonts' / 'font.woff2').write_bytes(b'woff2')
    (tmp_path / 'static' / 'fonts' / 'fonts.css').write_text(
        '@font-face{src:url(webfonts/font.woff2?v=deadbeef)}',
        encoding='utf-8',
    )
    (tmp_path / 'static' / 'style.css').write_text(
        'body{background:url("/static/assets/bg.png?v=1")}',
        encoding='utf-8',
    )
    (tmp_path / 'index.html').write_text(
        '<link href="/static/style.css?v=abc"><link href="/static/fonts/fonts.css?v=def">',
        encoding='utf-8',
    )

    assert check_unreferenced_static(tmp_path) == 5

    (tmp_path / 'static' / 'assets' / 'unused.png').write_bytes(b'orphan')
    with pytest.raises(BuildError, match='unused.png'):
        check_unreferenced_static(tmp_path)
