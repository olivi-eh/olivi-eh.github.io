import re
from typing import Any
from urllib.parse import urlparse, urlsplit, urlunsplit
from xml.etree import ElementTree as ET

import markdown
from markdown.extensions import Extension
from markdown.inlinepatterns import InlineProcessor
from markdown.treeprocessors import Treeprocessor
from PIL import Image

from builder.config import ROOT_DIR, domain, social_profile_urls
from builder.log import BuildError

# Everything 'extra' bundles except 'footnotes', which SectionFootnotesExtension replaces
EXTRA_EXTENSIONS: list[str] = ['fenced_code', 'attr_list', 'def_list', 'tables', 'abbr', 'md_in_html']

# Matches a footnote definition at the start of a line: [^1], [^1]:, ^1, ^1^, <sup>1</sup>, ...
FOOTNOTE_DEFINITION_RE = re.compile(r'^(?:\[\^(\*|\d+)\]:?|\^(\*|\d+)\^?|<sup>(\*|\d+)</sup>:?)\s*(.*)')
# Matches an inline footnote reference: [^1], [^*]
FOOTNOTE_REFERENCE_RE = re.compile(r'\[\^(\*|\d+)\]')


def get_internal_hosts(site_domain: str = domain) -> frozenset[str]:
    parsed = urlparse(site_domain)
    host = (parsed.hostname or '').lower()
    base_host = host[4:] if host.startswith('www.') else host

    if not base_host:
        return frozenset()

    return frozenset({base_host, f'www.{base_host}'})


class AutoExternalLinksTreeprocessor(Treeprocessor):
    def __init__(self, md: markdown.Markdown | None = None, site_domain: str = domain) -> None:
        super().__init__(md)
        self.internal_hosts = get_internal_hosts(site_domain)

    def run(self, root: ET.Element) -> ET.Element | None:
        for element in root.iter('a'):
            href = element.get('href', '')
            url = urlsplit(href)
            is_external = (
                url.scheme in ('http', 'https')
                and (url.hostname or '').lower() not in self.internal_hosts
            )
            is_pdf = url.path.endswith('.pdf')
            rel = element.get('rel', '').split()
            if is_external or is_pdf:
                element.set('target', '_blank')
                rel.append('noopener')
            if href in social_profile_urls:
                rel.append('me')
            if rel:
                element.set('rel', ' '.join(dict.fromkeys(rel)))

            # /about -> /about/: pages live in directories, so GitHub Pages would otherwise redirect
            last_segment = url.path.rsplit('/', 1)[-1]
            is_internal_page = href.startswith('/') and not href.startswith('//') and '.' not in last_segment
            if is_internal_page and last_segment:
                element.set('href', urlunsplit(url._replace(path=url.path + '/')))
        return None


class AutoExternalLinksExtension(Extension):
    def __init__(self, site_domain: str = domain, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.site_domain = site_domain

    def extendMarkdown(self, md: markdown.Markdown) -> None:
        md.treeprocessors.register(
            AutoExternalLinksTreeprocessor(md, site_domain=self.site_domain),
            'auto_external_links',
            15,
        )


class SectionFootnotesTreeprocessor(Treeprocessor):
    def run(self, root: ET.Element) -> ET.Element | None:
        parent_map = {c: p for p in root.iter() for c in p}
        for p in list(root.iter('p')):
            if not p.text:
                continue
            lines = p.text.split('\n')
            if any(FOOTNOTE_DEFINITION_RE.match(line) for line in lines):
                parent = parent_map.get(p, root)
                idx = list(parent).index(p)
                parent.remove(p)
                for i, line in enumerate(lines):
                    new_p = ET.Element('p')
                    m = FOOTNOTE_DEFINITION_RE.match(line)
                    if m:
                        new_p.attrib['class'] = 'text-small'
                        sup = ET.SubElement(new_p, 'sup')
                        sup.text = m.group(1) or m.group(2) or m.group(3)
                        sup.tail = m.group(4)
                    else:
                        new_p.text = line
                    parent.insert(idx + i, new_p)
        return None


class FootnoteReferenceInlineProcessor(InlineProcessor):
    def handleMatch(self, m: re.Match[str], data: str) -> tuple[ET.Element, int, int]:
        sup = ET.Element('sup')
        sup.text = m.group(1)
        return sup, m.start(0), m.end(0)


class SectionFootnotesExtension(Extension):
    def extendMarkdown(self, md: markdown.Markdown) -> None:
        md.treeprocessors.register(
            SectionFootnotesTreeprocessor(md), 'section_footnotes', 25
        )
        # Priority 175 is below backtick (190), so inline code like `[^1]` stays untouched
        md.inlinePatterns.register(
            FootnoteReferenceInlineProcessor(FOOTNOTE_REFERENCE_RE.pattern, md),
            'footnote_references',
            175,
        )


class ImagesTreeprocessor(Treeprocessor):
    def run(self, root: ET.Element) -> ET.Element | None:
        for img in root.iter('img'):
            img.set('loading', 'lazy')
            img.set('decoding', 'async')

            src = img.get('src', '')
            if not src.startswith('/static/'):
                continue
            path = ROOT_DIR / src.lstrip('/')
            if not path.is_file():
                raise BuildError(f'Image not found: {src}')
            with Image.open(path) as image:
                img.set('width', str(image.width))
                img.set('height', str(image.height))
        return None


class ImagesExtension(Extension):
    def extendMarkdown(self, md: markdown.Markdown) -> None:
        md.treeprocessors.register(ImagesTreeprocessor(md), 'images', 10)


class FiguresTreeprocessor(Treeprocessor):
    """Turns a paragraph holding only an image and its {caption: ...} into a <figure> with a <figcaption>."""

    def run(self, root: ET.Element) -> ET.Element | None:
        for p in root.iter('p'):
            children = list(p)
            if len(children) != 2 or (p.text or '').strip():
                continue
            img, caption = children
            if img.tag != 'img' or caption.tag != 'span' or caption.get('class') != 'img-caption':
                continue
            if (img.tail or '').strip() or (caption.tail or '').strip():
                continue
            p.tag = 'figure'
            caption.tag = 'figcaption'
            del caption.attrib['class']
        return None


class FiguresExtension(Extension):
    def extendMarkdown(self, md: markdown.Markdown) -> None:
        # After inline patterns (20), so the caption shortcode has become a span
        md.treeprocessors.register(FiguresTreeprocessor(md), 'figures', 8)


class TableWrapperTreeprocessor(Treeprocessor):
    """Wraps each table in a div that scrolls sideways when the table is wider than the screen."""

    def run(self, root: ET.Element) -> ET.Element | None:
        parent_map = {child: parent for parent in root.iter() for child in parent}
        for table in list(root.iter('table')):
            parent = parent_map[table]
            idx = list(parent).index(table)
            wrapper = ET.Element('div', {'class': 'table-wrapper'})
            wrapper.tail, table.tail = table.tail, None
            parent.remove(table)
            wrapper.append(table)
            parent.insert(idx, wrapper)
        return None


class TableWrapperExtension(Extension):
    def extendMarkdown(self, md: markdown.Markdown) -> None:
        md.treeprocessors.register(TableWrapperTreeprocessor(md), 'table_wrapper', 5)


class ShortcodesInlineProcessor(InlineProcessor):
    CLASS_MAP: dict[str, str] = {'small': 'text-small', 'caption': 'img-caption'}

    def handleMatch(self, m: re.Match[str], data: str) -> tuple[ET.Element, int, int]:
        tag_type = m.group(1)
        text = m.group(2)
        class_name = self.CLASS_MAP.get(tag_type, tag_type)
        span = ET.Element('span')
        span.attrib['class'] = class_name
        span.text = text
        return span, m.start(0), m.end(0)


class ShortcodesExtension(Extension):
    def extendMarkdown(self, md: markdown.Markdown) -> None:
        pattern = r'\{(small|caption):\s*(.*?)\}'
        md.inlinePatterns.register(
            ShortcodesInlineProcessor(pattern, md), 'shortcodes', 175
        )


def get_markdown_instance(site_domain: str = domain) -> markdown.Markdown:
    return markdown.Markdown(
        extensions=[
            'meta',
            *EXTRA_EXTENSIONS,
            'smarty',
            'admonition',
            AutoExternalLinksExtension(site_domain=site_domain),
            SectionFootnotesExtension(),
            ImagesExtension(),
            FiguresExtension(),
            TableWrapperExtension(),
            ShortcodesExtension(),
        ]
    )
