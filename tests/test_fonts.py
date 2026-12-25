from pathlib import Path

import pytest

from builder.fonts import build_font_awesome, collect_fa_usage
from builder.log import BuildError, BuildLog


def test_collect_fa_usage_ignores_comments_and_captures_html_js_css() -> None:
    html = (
        '<!-- <i class="fa-duotone fa-light fa-hat-santa"></i> -->'
        '<i class="fa-duotone fa-light fa-face-smile-hearts color-red fa-secondary-yellow"></i>'
        '<i class="fa-regular fa-house"></i>'
        '<i class="fa-brands fa-github"></i>'
    )
    js = "icon.className = dark ? 'fa-regular fa-sun-bright' : 'fa-regular fa-moon';"
    css = 'main a[target="_blank"]:after { content: "\\f08e"; font-family: "Font Awesome 7 Pro"; }'

    usage = collect_fa_usage([html], [css], [js])

    assert usage.icons_by_style['duotone-light'] == {'fa-face-smile-hearts'}
    assert usage.icons_by_style['regular'] == {'fa-house', 'fa-sun-bright', 'fa-moon'}
    assert usage.icons_by_style['brands'] == {'fa-github'}
    assert usage.extra_codepoints['regular'] == {0xF08E}


def test_build_font_awesome_missing_vendor_behavior(tmp_path: Path) -> None:
    missing_dir = tmp_path / 'no-fa-pro'
    out_static = tmp_path / 'out-static'
    log = BuildLog(verbose=False)

    with pytest.raises(BuildError, match='Font Awesome Pro checkout not found'):
        build_font_awesome(out_static, [], [], [], allow_missing=False, log=log, fa_dir=missing_dir)

    css_url, count, size = build_font_awesome(
        out_static, [], [], [], allow_missing=True, log=log, fa_dir=missing_dir
    )
    assert css_url.startswith('/static/fonts/fa.min.css?v=')
    assert count == 0
    assert size > 0
    assert (out_static / 'fonts' / 'fa.min.css').is_file()
    assert len(log.warnings) == 1
