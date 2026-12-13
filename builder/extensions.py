import re
from urllib.parse import urlparse, urlsplit, urlunsplit
from xml.etree import ElementTree as ET

import markdown
from markdown.extensions import Extension
from markdown.inlinepatterns import InlineProcessor
from markdown.treeprocessors import Treeprocessor
from PIL import Image

from builder.config import ROOT_DIR, domain, social_profiles
from builder.log import BuildError

# Everything 'extra' bundles except 'footnotes', which SectionFootnotesExtension replaces
EXTRA_EXTENSIONS = ['fenced_code', 'attr_list', 'def_list', 'tables', 'abbr', 'md_in_html']

# Matches a footnote definition at the start of a line: [^1], [^1]:, ^1, ^1^, <sup>1</sup>, ...
FOOTNOTE_DEFINITION_RE = re.compile(r'^(?:\[\^(\*|\d+)\]:?|\^(\*|\d+)\^?|<sup>(\*|\d+)</sup>:?)\s*(.*)')
# Matches an inline footnote reference: [^1], [^*]
FOOTNOTE_REFERENCE_RE = re.compile(r'\[\^(\*|\d+)\]')


def get_internal_prefixes(site_domain: str = domain) -> tuple[str, ...]:
    parsed = urlparse(site_domain)
    host = parsed.hostname or ''
    base_host = host[4:] if host.startswith('www.') else host

    if not base_host:
        return ()

    prefixes = []
    for scheme in ('http', 'https'):
        prefixes.append(f'{scheme}://{base_host}')
        prefixes.append(f'{scheme}://www.{base_host}')
    return tuple(prefixes)


class AutoExternalLinksTreeprocessor(Treeprocessor):
    def __init__(self, md=None, site_domain: str = domain):
        super().__init__(md)
        self.internal_prefixes = get_internal_prefixes(site_domain)

    def run(self, root):
        for element in root.iter('a'):
            href = element.get('href', '')
            is_external = (
                href.startswith(('http://', 'https://'))
                and not href.startswith(self.internal_prefixes)
            )
            is_pdf = href.endswith('.pdf')
            rel = element.get('rel', '').split()
            if is_external or is_pdf:
                element.set('target', '_blank')
                rel.append('noopener')
            if href in social_profiles:
                rel.append('me')
            if rel:
                element.set('rel', ' '.join(dict.fromkeys(rel)))

            # /about -> /about/: pages live in directories, so GitHub Pages would otherwise redirect
            url = urlsplit(href)
            last_segment = url.path.rsplit('/', 1)[-1]
            is_internal_page = href.startswith('/') and not href.startswith('//') and '.' not in last_segment
            if is_internal_page and last_segment:
                element.set('href', urlunsplit(url._replace(path=url.path + '/')))


class AutoExternalLinksExtension(Extension):
    def __init__(self, site_domain: str = domain, **kwargs):
        super().__init__(**kwargs)
        self.site_domain = site_domain

    def extendMarkdown(self, md):
        md.treeprocessors.register(
            AutoExternalLinksTreeprocessor(md, site_domain=self.site_domain),
            'auto_external_links',
            15,
        )


class SectionFootnotesTreeprocessor(Treeprocessor):
    def run(self, root):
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

        for elem in root.iter():
            if elem.tag in ('script', 'style'):
                continue
            if elem.tag == 'p' and elem.attrib.get('class') == 'text-small':
                continue
            if elem.text:
                elem.text = FOOTNOTE_REFERENCE_RE.sub(r'<sup>\1</sup>', elem.text)
            if elem.tail:
                elem.tail = FOOTNOTE_REFERENCE_RE.sub(r'<sup>\1</sup>', elem.tail)


class SectionFootnotesExtension(Extension):
    def extendMarkdown(self, md):
        md.treeprocessors.register(
            SectionFootnotesTreeprocessor(md), 'section_footnotes', 25
        )


class ImagesTreeprocessor(Treeprocessor):
    def run(self, root):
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


class ImagesExtension(Extension):
    def extendMarkdown(self, md):
        md.treeprocessors.register(ImagesTreeprocessor(md), 'images', 10)


class FiguresTreeprocessor(Treeprocessor):
    """Turns a paragraph holding only an image and its {caption: ...} into a <figure> with a <figcaption>."""

    def run(self, root):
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


class FiguresExtension(Extension):
    def extendMarkdown(self, md):
        # After inline patterns (20), so the caption shortcode has become a span
        md.treeprocessors.register(FiguresTreeprocessor(md), 'figures', 8)


class TableWrapperTreeprocessor(Treeprocessor):
    """Wraps each table in a div that scrolls sideways when the table is wider than the screen."""

    def run(self, root):
        parent_map = {child: parent for parent in root.iter() for child in parent}
        for table in list(root.iter('table')):
            parent = parent_map[table]
            idx = list(parent).index(table)
            wrapper = ET.Element('div', {'class': 'table-wrapper'})
            wrapper.tail, table.tail = table.tail, None
            parent.remove(table)
            wrapper.append(table)
            parent.insert(idx, wrapper)


class TableWrapperExtension(Extension):
    def extendMarkdown(self, md):
        md.treeprocessors.register(TableWrapperTreeprocessor(md), 'table_wrapper', 5)


class ShortcodesInlineProcessor(InlineProcessor):
    CLASS_MAP = {'small': 'text-small', 'caption': 'img-caption'}

    def handleMatch(self, m, data):
        tag_type = m.group(1)
        text = m.group(2)
        class_name = self.CLASS_MAP.get(tag_type, tag_type)
        span = ET.Element('span')
        span.attrib['class'] = class_name
        span.text = text
        return span, m.start(0), m.end(0)


class ShortcodesExtension(Extension):
    def extendMarkdown(self, md):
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
