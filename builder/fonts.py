"""Subsets self-hosted Google Sans Code and Font Awesome Pro WOFF2/CSS assets at build time."""

import hashlib
import os
import re
import shutil
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

from builder.config import FA_PRO_DIR, ROOT_DIR
from builder.log import BuildError, BuildLog

CACHE_DIR: Path = ROOT_DIR / '.cache' / 'fonts'
BUILDER_FONTS_DIR: Path = ROOT_DIR / 'builder' / 'fonts'
GOOGLE_SANS_CODE_ROMAN: Path = BUILDER_FONTS_DIR / 'GoogleSansCode.ttf'
GOOGLE_SANS_CODE_ITALIC: Path = BUILDER_FONTS_DIR / 'GoogleSansCode-Italic.ttf'

# Basic Latin, Latin-1 Supplement, Latin Extended-A/B, IPA Extensions, General Punctuation, and Arrows
GOOGLE_SANS_CODE_RANGES: tuple[tuple[int, int], ...] = (
    (0x0020, 0x007E),
    (0x00A0, 0x00FF),
    (0x0100, 0x017F),
    (0x0180, 0x024F),
    (0x0250, 0x02AF),
    (0x2000, 0x206F),
    (0x2190, 0x21FF),
)

HTML_COMMENT_RE = re.compile(r'<!--.*?-->', re.S)
HTML_CLASS_RE = re.compile(r'\bclass=["\']([^"\']*\bfa-[^"\']*)["\']')
JS_FA_STRING_RE = re.compile(r'["\']((?:[^"\']*\s)?fa-[a-z0-9-]+(?:\s+fa-[a-z0-9-]+)*)["\']')
CSS_RULE_RE = re.compile(r'([^{}]+)\{([^{}]+)\}')
CSS_CONTENT_HEX_RE = re.compile(r'content\s*:\s*["\']\\([0-9a-fA-F]{3,6})["\']')
FA_DEF_RE = re.compile(r'([^{}]+)\{--fa:"\\([0-9a-fA-F]+)"\}')
LICENSE_BANNER_RE = re.compile(r'/\*!.*?\*/', re.S)

FA_STYLE_AND_MODIFIER_CLASSES: frozenset[str] = frozenset({
    'fa',
    'fa-brands',
    'fa-classic',
    'fa-duotone',
    'fa-light',
    'fa-regular',
    'fa-solid',
    'fa-thin',
    'fa-sharp',
    'fa-sharp-duotone',
    'fa-fw',
    'fa-width-auto',
    'fa-width-fixed',
    'fa-swap-opacity',
    'fa-ul',
    'fa-li',
    'fa-border',
    'fa-pull-left',
    'fa-pull-right',
    'fa-pull-start',
    'fa-pull-end',
    'fa-2xs',
    'fa-xs',
    'fa-sm',
    'fa-lg',
    'fa-xl',
    'fa-2xl',
    *(f'fa-{n}x' for n in range(1, 11)),
})


@dataclass(frozen=True)
class FontAwesomeStyle:
    key: str
    family: str
    weight: int
    woff2_name: str
    css_source: str
    layout_features: tuple[str, ...] = ()


FA_STYLES: dict[str, FontAwesomeStyle] = {
    'duotone-light': FontAwesomeStyle(
        key='duotone-light',
        family='Font Awesome 7 Duotone',
        weight=300,
        woff2_name='fa-duotone-light-300.woff2',
        css_source='fontawesome.min.css',
        # Font Awesome 7 Duotone renders secondary (:after) layers via OpenType stylistic set ss01
        layout_features=('ss01',),
    ),
    'regular': FontAwesomeStyle(
        key='regular',
        family='Font Awesome 7 Pro',
        weight=400,
        woff2_name='fa-regular-400.woff2',
        css_source='fontawesome.min.css',
    ),
    'brands': FontAwesomeStyle(
        key='brands',
        family='Font Awesome 7 Brands',
        weight=400,
        woff2_name='fa-brands-400.woff2',
        css_source='brands.min.css',
    ),
}


@dataclass(frozen=True)
class FontAwesomeUsage:
    icons_by_style: dict[str, set[str]]
    extra_codepoints: dict[str, set[int]]

    @property
    def total_combos(self) -> int:
        return sum(len(v) for v in self.icons_by_style.values()) + sum(len(v) for v in self.extra_codepoints.values())


def short_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:8]


def _file_fingerprint(path: Path) -> str:
    stat = path.stat()
    return f'{path.name}:{stat.st_mtime_ns}:{stat.st_size}'


def _subset_to_woff2_cached(
    source_path: Path,
    unicodes: Iterable[int],
    *,
    layout_features: tuple[str, ...] = (),
    cache_tag: str,
) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    sorted_cps = sorted(set(unicodes))
    key_input = f'{cache_tag}|{_file_fingerprint(source_path)}|{layout_features}|{sorted_cps}'
    digest = hashlib.sha256(key_input.encode('utf-8')).hexdigest()[:16]
    cached = CACHE_DIR / f'{cache_tag}-{digest}.woff2'
    if cached.exists():
        return cached

    options = Options()
    options.flavor = 'woff2'
    options.layout_features = list(layout_features)
    options.desubroutinize = False

    font = TTFont(str(source_path))
    try:
        subsetter = Subsetter(options=options)
        subsetter.populate(unicodes=sorted_cps)
        subsetter.subset(font)
        partial = cached.with_suffix(f'.{os.getpid()}.tmp')
        font.save(str(partial))
        partial.replace(cached)
    finally:
        font.close()

    return cached


def _expand_ranges(ranges: tuple[tuple[int, int], ...]) -> list[int]:
    return [cp for start, end in ranges for cp in range(start, end + 1)]


def build_google_sans_code(out_static_dir: Path) -> tuple[str, int, int]:
    """Subsets Roman and Italic Google Sans Code variable TTFs into out/static/fonts/."""
    for font_path in (GOOGLE_SANS_CODE_ROMAN, GOOGLE_SANS_CODE_ITALIC):
        if not font_path.is_file():
            raise BuildError(f'Missing font source: {font_path.relative_to(ROOT_DIR)}')

    unicodes = _expand_ranges(GOOGLE_SANS_CODE_RANGES)
    fonts_dir = out_static_dir / 'fonts'
    webfonts_dir = fonts_dir / 'webfonts'
    webfonts_dir.mkdir(parents=True, exist_ok=True)

    specs = (
        ('google-sans-code', 'normal', GOOGLE_SANS_CODE_ROMAN),
        ('google-sans-code-italic', 'italic', GOOGLE_SANS_CODE_ITALIC),
    )

    css_rules: list[str] = []
    total_bytes = 0
    preload_url = ''
    for slug, style, source in specs:
        cached = _subset_to_woff2_cached(
            source,
            unicodes,
            layout_features=('*',),
            cache_tag=slug,
        )
        target = webfonts_dir / f'{slug}.woff2'
        shutil.copyfile(cached, target)
        raw = target.read_bytes()
        total_bytes += len(raw)
        version = short_hash(raw)
        if style == 'normal':
            preload_url = f'/static/fonts/webfonts/{slug}.woff2?v={version}'
        css_rules.append(
            f'@font-face{{font-family:"Google Sans Code";font-style:{style};font-weight:300 800;'
            f'font-display:swap;src:url(webfonts/{slug}.woff2?v={version}) format("woff2")}}'
        )

    css_bytes = ('\n'.join(css_rules) + '\n').encode('utf-8')
    (fonts_dir / 'google-sans-code.css').write_bytes(css_bytes)
    total_bytes += len(css_bytes)
    return preload_url, len(specs), total_bytes


def _classify_fa_tokens(tokens: list[str]) -> tuple[str | None, list[str]]:
    if 'fa-duotone' in tokens:
        style = 'duotone-light'
    elif 'fa-brands' in tokens:
        style = 'brands'
    elif 'fa-regular' in tokens:
        style = 'regular'
    else:
        return None, []

    icons = [
        token
        for token in tokens
        if token.startswith('fa-')
        and token not in FA_STYLE_AND_MODIFIER_CLASSES
        and not token.startswith('fa-secondary-')
    ]
    return style, icons


def collect_fa_usage(
    html_texts: Iterable[str],
    css_texts: Iterable[str],
    js_texts: Iterable[str],
) -> FontAwesomeUsage:
    """Scans rendered HTML (ignoring comments), CSS, and JS for active Font Awesome icons."""
    icons_by_style: dict[str, set[str]] = {key: set() for key in FA_STYLES}
    extra_codepoints: dict[str, set[int]] = {key: set() for key in FA_STYLES}

    for html in html_texts:
        cleaned = HTML_COMMENT_RE.sub('', html)
        for m in HTML_CLASS_RE.finditer(cleaned):
            style, icons = _classify_fa_tokens(m.group(1).split())
            if style:
                icons_by_style[style].update(icons)

    for js in js_texts:
        for m in JS_FA_STRING_RE.finditer(js):
            style, icons = _classify_fa_tokens(m.group(1).split())
            if style:
                icons_by_style[style].update(icons)

    for css in css_texts:
        for m in CSS_RULE_RE.finditer(css):
            body = m.group(2)
            if 'Font Awesome' not in body:
                continue
            if 'Font Awesome 7 Duotone' in body:
                style = 'duotone-light'
            elif 'Font Awesome 7 Brands' in body:
                style = 'brands'
            else:
                style = 'regular'
            for hex_match in CSS_CONTENT_HEX_RE.finditer(body):
                extra_codepoints[style].add(int(hex_match.group(1), 16))

    return FontAwesomeUsage(icons_by_style=icons_by_style, extra_codepoints=extra_codepoints)


def parse_fa_codepoints(css_path: Path) -> dict[str, int]:
    """Extracts `.fa-<name>{--fa:"\\xxxx"}` icon codepoints from a Font Awesome CSS file."""
    css = css_path.read_text(encoding='utf-8')
    mapping: dict[str, int] = {}
    for m in FA_DEF_RE.finditer(css):
        selectors = m.group(1).split(',')
        codepoint = int(m.group(2), 16)
        for sel in selectors:
            name = sel.strip()
            if name.startswith('.fa-'):
                mapping[name[1:]] = codepoint
    return mapping


def _fa_base_css(banner: str, font_faces: list[str], icon_rules: list[str]) -> str:
    parts = [
        banner,
        ':host,:root{--fa-family-classic:"Font Awesome 7 Pro";--fa-family-duotone:"Font Awesome 7 Duotone";'
        '--fa-family-brands:"Font Awesome 7 Brands";--fa-style-family-classic:var(--fa-family-classic);'
        '--fa-style-family-duotone:var(--fa-family-duotone)}',
        *font_faces,
        '.fa-brands,.fa-duotone,.fa-light,.fa-regular{'
        '--_fa-family:var(--fa-family,var(--fa-style-family,"Font Awesome 7 Pro"));'
        '-webkit-font-smoothing:antialiased;-moz-osx-font-smoothing:grayscale;'
        'display:var(--fa-display,inline-block);font-family:var(--_fa-family);'
        'font-feature-settings:normal;font-style:normal;font-synthesis:none;font-variant:normal;'
        'font-weight:var(--fa-style,900);line-height:1;text-align:center;text-rendering:auto;'
        'width:var(--fa-width,1.25em)}',
        ':is(.fa-regular,.fa-light,.fa-brands,.fa-duotone):before{content:var(--fa)/""}',
        '@supports not (content:""/""){:is(.fa-regular,.fa-light,.fa-brands,.fa-duotone):before{content:var(--fa)}}',
        '.fa-duotone:after{content:var(--fa);font-feature-settings:"ss01"}',
        '.fa-regular{--fa-family:var(--fa-family-classic);--fa-style:400}',
        '.fa-brands{--fa-family:var(--fa-family-brands);--fa-style:400}',
        '.fa-duotone{--fa-family:var(--fa-family-duotone);position:relative;letter-spacing:normal}',
        '.fa-light{--fa-style:300}',
        '.fa-duotone:before{position:absolute;color:var(--fa-primary-color,currentColor);'
        'opacity:var(--fa-primary-opacity,1)}',
        '.fa-duotone:after{color:var(--fa-secondary-color,currentColor);opacity:var(--fa-secondary-opacity,.4)}',
        *icon_rules,
    ]
    return '\n'.join(parts) + '\n'


def build_font_awesome(
    out_static_dir: Path,
    html_texts: Iterable[str],
    css_texts: Iterable[str],
    js_texts: Iterable[str],
    *,
    allow_missing: bool,
    log: BuildLog,
    fa_dir: Path = FA_PRO_DIR,
) -> tuple[str, int, int]:
    """Subsets active Font Awesome Pro icons from vendor/fa-pro/ into out/static/fonts/."""
    fonts_dir = out_static_dir / 'fonts'
    webfonts_dir = fonts_dir / 'webfonts'
    fonts_dir.mkdir(parents=True, exist_ok=True)
    fa_css_path = fonts_dir / 'fa.min.css'

    css_dir = fa_dir / 'css'
    src_webfonts_dir = fa_dir / 'webfonts'
    if not css_dir.is_dir() or not src_webfonts_dir.is_dir():
        display_dir = fa_dir.relative_to(ROOT_DIR) if fa_dir.is_relative_to(ROOT_DIR) else fa_dir
        msg = (
            f'Font Awesome Pro checkout not found at {display_dir}/. '
            'Clone the private repo: git clone https://github.com/olivi-eh/fa-pro.git vendor/fa-pro'
        )
        if not allow_missing:
            raise BuildError(msg)
        log.warn(f'{msg} (continuing with empty icon stylesheet)')
        stub = b'/* Font Awesome Pro unavailable in this environment */\n'
        fa_css_path.write_bytes(stub)
        return f'/static/fonts/fa.min.css?v={short_hash(stub)}', 0, len(stub)

    usage = collect_fa_usage(html_texts, css_texts, js_texts)
    codepoint_tables: dict[str, dict[str, int]] = {
        'fontawesome.min.css': parse_fa_codepoints(css_dir / 'fontawesome.min.css'),
        'brands.min.css': parse_fa_codepoints(css_dir / 'brands.min.css'),
    }

    webfonts_dir.mkdir(parents=True, exist_ok=True)
    font_faces: list[str] = []
    icon_codepoints: dict[str, int] = {}
    total_bytes = 0

    for style_key, spec in FA_STYLES.items():
        icons = sorted(usage.icons_by_style[style_key])
        codepoints = set(usage.extra_codepoints[style_key])
        table = codepoint_tables[spec.css_source]
        missing = [icon for icon in icons if icon not in table]
        if missing:
            raise BuildError(f'Unknown Font Awesome icon(s) in {style_key}: {", ".join(missing)}')
        for icon in icons:
            cp = table[icon]
            codepoints.add(cp)
            icon_codepoints[icon] = cp

        if not codepoints:
            continue

        src_woff2 = src_webfonts_dir / spec.woff2_name
        if not src_woff2.is_file():
            raise BuildError(f'Missing Font Awesome font file: {src_woff2}')

        cached = _subset_to_woff2_cached(
            src_woff2,
            codepoints,
            layout_features=spec.layout_features,
            cache_tag=f'fa-{style_key}',
        )
        dst_woff2 = webfonts_dir / spec.woff2_name
        shutil.copyfile(cached, dst_woff2)
        raw = dst_woff2.read_bytes()
        total_bytes += len(raw)
        version = short_hash(raw)
        font_faces.append(
            f'@font-face{{font-family:"{spec.family}";font-style:normal;font-weight:{spec.weight};'
            f'font-display:block;src:url(webfonts/{spec.woff2_name}?v={version}) format("woff2")}}'
        )

    regular_css = (css_dir / 'regular.min.css').read_text(encoding='utf-8')
    banner_match = LICENSE_BANNER_RE.search(regular_css)
    banner = banner_match.group(0) if banner_match else '/*! Font Awesome Pro (subset) */'

    icon_rules = [f'.{icon}{{--fa:"\\{cp:x}"}}' for icon, cp in sorted(icon_codepoints.items())]
    css_bytes = _fa_base_css(banner, font_faces, icon_rules).encode('utf-8')
    fa_css_path.write_bytes(css_bytes)
    total_bytes += len(css_bytes)
    return f'/static/fonts/fa.min.css?v={short_hash(css_bytes)}', usage.total_combos, total_bytes
