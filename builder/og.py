"""Generates the 1200x630 share image (og:image) for every page."""

from dataclasses import dataclass
from functools import cache
import hashlib
import os
from pathlib import Path
import shutil

from PIL import Image, ImageDraw, ImageFont

from builder.config import ROOT_DIR, STATIC_DIR, author, domain

WIDTH, HEIGHT = 1200, 630
FONT_PATH = ROOT_DIR / 'builder' / 'fonts' / 'GoogleSansCode.ttf'
PROFILE_PATH = STATIC_DIR / 'assets' / 'profile.jpg'
# Images are cached by their content, so rebuilds only redraw the ones whose text changed
CACHE_DIR = ROOT_DIR / '.cache' / 'og'
SITE = domain.removeprefix('https://').rstrip('/')

# Light theme colours from static/style.css
BACKGROUND = '#f6f8fc'
CARD = '#ffffff'
BORDER = '#d1d7e4'
TEXT = '#282829'
MUTED = '#515359'
ACCENT = '#4c8df6'

MARGIN = 40  # Between the image edge and the card
PADDING = 70  # Inside the card
TEXT_WIDTH = WIDTH - 2 * (MARGIN + PADDING)
# Every title uses the first size; the smaller ones are only for titles too long to fit at it
TITLE_SIZES = (48, 42, 36)
TITLE_MAX_LINES = 3
TITLE_LINE_HEIGHT = 1.2
DESCRIPTION_SIZE = 30
DESCRIPTION_LINE_HEIGHT = 1.4
DESCRIPTION_MAX_LINES = 3
TITLE_DESCRIPTION_GAP = 16
AVATAR_SIZE = 76

LABEL_TOP = MARGIN + 50
CONTENT_TOP = LABEL_TOP + 56
AVATAR_TOP = HEIGHT - MARGIN - PADDING + 10 - AVATAR_SIZE
CONTENT_BOTTOM = AVATAR_TOP - 30


def font(size, weight):
    f = ImageFont.truetype(str(FONT_PATH), size)
    f.set_variation_by_axes([weight])
    return f


def wrap(text, f, max_width):
    """Splits text into lines no wider than max_width, breaking between words."""
    lines = []
    line = ''
    for word in text.split():
        candidate = f'{line} {word}'.strip()
        if f.getlength(candidate) <= max_width or not line:
            line = candidate
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def truncate(lines, max_lines, f, max_width):
    if len(lines) <= max_lines:
        return lines
    words = lines[max_lines - 1].split()
    while len(words) > 1 and f.getlength(' '.join(words) + '…') > max_width:
        words.pop()
    return lines[:max_lines - 1] + [' '.join(words).rstrip('.,;:') + '…']


def fit_content(title, description):
    """Picks the longest description, then the largest title size, that fit above the footer."""
    description_font = font(DESCRIPTION_SIZE, 400)
    description_lines = wrap(description, description_font, TEXT_WIDTH)
    description_line_height = round(DESCRIPTION_SIZE * DESCRIPTION_LINE_HEIGHT)
    available = CONTENT_BOTTOM - CONTENT_TOP

    for max_lines in range(DESCRIPTION_MAX_LINES, 0, -1):
        shown = min(len(description_lines), max_lines)
        for size in TITLE_SIZES:
            title_font = font(size, 700)
            title_lines = wrap(title, title_font, TEXT_WIDTH)
            if len(title_lines) > TITLE_MAX_LINES:
                continue
            title_height = len(title_lines) * round(size * TITLE_LINE_HEIGHT)
            if title_height + TITLE_DESCRIPTION_GAP + shown * description_line_height <= available:
                return (
                    title_font, title_lines,
                    description_font, truncate(description_lines, max_lines, description_font, TEXT_WIDTH),
                )

    # Nothing fit: use the smallest title, truncated, and one line of description
    title_font = font(TITLE_SIZES[-1], 700)
    title_lines = truncate(wrap(title, title_font, TEXT_WIDTH), TITLE_MAX_LINES, title_font, TEXT_WIDTH)
    return title_font, title_lines, description_font, truncate(description_lines, 1, description_font, TEXT_WIDTH)


def circular_avatar(size):
    with Image.open(PROFILE_PATH) as image:
        avatar = image.convert('RGB').resize((size, size), Image.Resampling.LANCZOS)
    mask = Image.new('L', (size * 4, size * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size * 4, size * 4), fill=255)
    avatar.putalpha(mask.resize((size, size), Image.Resampling.LANCZOS))
    return avatar


@dataclass(frozen=True)
class ShareCard:
    label: str
    title: str
    description: str
    details: str | None = None  # Shown under the author's name


def share_card(page):
    if page['template'] == 'blog' and page['published']:
        return ShareCard(
            label=f'{SITE}/blog',
            title=page['title_raw'],
            description=page['description'],
            details=f'{page["published_formatted"]}  ·  {page["length"]} min read',
        )
    path = page['path'].removesuffix('.html').rstrip('/')
    return ShareCard(
        label=f'{SITE}/{path}' if path else SITE,
        title=page['title_raw'] or author,
        description=page['description'],
    )


def draw_card(card):
    image = Image.new('RGB', (WIDTH, HEIGHT), BACKGROUND)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(
        (MARGIN, MARGIN, WIDTH - MARGIN, HEIGHT - MARGIN),
        radius=32, fill=CARD, outline=BORDER, width=2,
    )

    left = MARGIN + PADDING
    draw.text((left, LABEL_TOP), card.label, font=font(26, 500), fill=MUTED)

    title_font, title_lines, description_font, description_lines = fit_content(card.title, card.description)
    y = CONTENT_TOP
    for line in title_lines:
        draw.text((left, y), line, font=title_font, fill=ACCENT)
        y += round(title_font.size * TITLE_LINE_HEIGHT)
    y += TITLE_DESCRIPTION_GAP
    for line in description_lines:
        draw.text((left, y), line, font=description_font, fill=TEXT)
        y += round(DESCRIPTION_SIZE * DESCRIPTION_LINE_HEIGHT)

    # Footer: avatar, name, and optional details, pinned to the bottom of the card
    avatar = circular_avatar(AVATAR_SIZE)
    image.paste(avatar, (left, AVATAR_TOP), avatar)
    text_left = left + AVATAR_SIZE + 24
    name_font = font(30, 700)
    if card.details:
        draw.text((text_left, AVATAR_TOP + 4), author, font=name_font, fill=TEXT)
        draw.text((text_left, AVATAR_TOP + 44), card.details, font=font(24, 400), fill=MUTED)
    else:
        draw.text((text_left, AVATAR_TOP + AVATAR_SIZE // 2), author, font=name_font, fill=TEXT, anchor='lm')
    return image


@cache
def renderer_version():
    """Changes whenever this file, the font, or the profile photo does, which invalidates the cache."""
    digest = hashlib.sha256()
    for path in (Path(__file__), FONT_PATH, PROFILE_PATH):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def generate_share_images(pages, out_dir):
    """Writes each page's card to out_dir / page['og_image']. Returns how many had to be drawn."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    used = set()
    drawn = 0
    for page in pages:
        card = share_card(page)
        key = hashlib.sha256(f'{renderer_version()}{card!r}'.encode()).hexdigest()
        cached = CACHE_DIR / f'{key}.png'
        used.add(cached.name)
        if not cached.exists():
            # Write then rename, so another build running at the same time never copies a partial file
            partial = cached.with_suffix(f'.{os.getpid()}.tmp')
            draw_card(card).save(partial, format='PNG', optimize=True)
            partial.replace(cached)
            drawn += 1
        output_path = out_dir / page['og_image']
        output_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(cached, output_path)

    for stale in CACHE_DIR.glob('*.png'):
        if stale.name not in used:
            stale.unlink()
    return drawn
