from builder.extensions import get_markdown_instance


def render(md_text: str) -> str:
    md = get_markdown_instance(site_domain='https://olivi-eh.dev/')
    return md.convert(md_text)


def test_external_and_pdf_links_get_target_blank_and_noopener() -> None:
    html = render('[Example](https://example.com) and [Resume](/static/assets/resume.pdf)')
    assert 'href="https://example.com"' in html
    assert 'target="_blank"' in html
    assert 'rel="noopener"' in html
    assert 'href="/static/assets/resume.pdf"' in html


def test_social_profile_links_get_rel_me() -> None:
    html = render('[GitHub](https://github.com/olivi-eh)')
    assert 'rel="noopener me"' in html


def test_internal_links_get_trailing_slash_without_target_blank() -> None:
    html = render('[About](/about) and [Home](https://olivi-eh.dev/blog/) and [Img](/static/foo.webp)')
    assert 'href="/about/"' in html
    assert 'href="/static/foo.webp"' in html
    assert 'target="_blank"' not in html


def test_section_footnotes_and_inline_code_preservation() -> None:
    md_text = 'Hello[^1] and `[^1]` in code.\n\n[^1]: Footnote body.'
    html = render(md_text)
    assert 'Hello<sup>1</sup>' in html
    assert '<code>[^1]</code>' in html
    assert '<p class="text-small"><sup>1</sup>Footnote body.</p>' in html


def test_shortcodes_and_figure_caption() -> None:
    html = render('{small: tiny text}')
    assert '<span class="text-small">tiny text</span>' in html

    fig_html = render('![Alt](https://example.com/pic.png)\n{caption: A caption}')
    assert '<figure>' in fig_html
    assert '<figcaption>A caption</figcaption>' in fig_html


def test_tables_are_wrapped_for_horizontal_scrolling() -> None:
    html = render('| A | B |\n| - | - |\n| 1 | 2 |')
    assert '<div class="table-wrapper">' in html
    assert '<table>' in html
