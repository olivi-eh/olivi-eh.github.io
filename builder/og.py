"""Generates the 1200x630 share images (og:image): one per blog post and draft, and a default for every other page."""

import hashlib
import os
import shutil
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from builder.config import ROOT_DIR, STATIC_DIR, author, domain
from builder.config import byline as byline_sentences
from builder.log import BuildError

WIDTH, HEIGHT = 1200, 630
FONT_PATH: Path = ROOT_DIR / 'builder' / 'fonts' / 'GoogleSansCode.ttf'
PROFILE_PATH: Path = STATIC_DIR / 'assets' / 'profile.jpg'
# Images are cached by their content, so rebuilds only redraw the ones whose text changed
CACHE_DIR: Path = ROOT_DIR / '.cache' / 'og'
SITE = domain.removeprefix('https://').rstrip('/')

# Catppuccin Latte colours, as in static/style.css
BACKGROUND = '#e6e9ef'  # Mantle
TEXT = '#4c4f69'  # Text
BORDER = '#ccd0da'  # Surface 0

# Flat background with no card, so the image still reads well when cropped or shrunk to a thumbnail
PADDING = 80  # Between the image edge and the content
TEXT_WIDTH = WIDTH - 2 * PADDING
LABEL_SIZE = 32
# Every title uses the first size; the smaller ones are only for titles too long to fit at it
TITLE_SIZES = (64, 56, 48)
TITLE_MAX_LINES = 3
TITLE_LINE_HEIGHT = 1.2
DESCRIPTION_SIZE = 34
DESCRIPTION_LINE_HEIGHT = 1.4
DESCRIPTION_MAX_LINES = 3
TITLE_DESCRIPTION_GAP = 12
AVATAR_SIZE = 104
AVATAR_OUTLINE = 2
NAME_SIZE = 38
DETAILS_SIZE = 30

# Top and bottom sit a little closer to the edge than the sides, to leave more room for text
LABEL_TOP = PADDING - 16
CONTENT_TOP = LABEL_TOP + LABEL_SIZE + 28
AVATAR_TOP = HEIGHT - PADDING + 16 - AVATAR_SIZE
CONTENT_BOTTOM = AVATAR_TOP - 28

# The default image: site label, name, and byline in the left two thirds, avatar centred in the right third
DEFAULT_IMAGE = 'og/default.png'
DEFAULT_COLUMN_RIGHT = WIDTH * 2 // 3
DEFAULT_TEXT_WIDTH = DEFAULT_COLUMN_RIGHT - PADDING - 40  # Leaves a gap before the avatar's column
DEFAULT_AVATAR_SIZE = 300
DEFAULT_NAME_SIZE = 64
DEFAULT_NAME_LINE_HEIGHT = 1.1
DEFAULT_BYLINE_SIZE = 34
DEFAULT_BYLINE_LINE_HEIGHT = 1.4
DEFAULT_LABEL_GAP = 28
DEFAULT_NAME_GAP = 28


def font(size: int, weight: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(FONT_PATH), size)
    f.set_variation_by_axes([weight])
    return f


def wrap(text: str, f: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    """Splits text into lines no wider than max_width, breaking between words."""
    lines: list[str] = []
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


def truncate(lines: list[str], max_lines: int, f: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    if len(lines) <= max_lines:
        return lines
    words = lines[max_lines - 1].split()
    while len(words) > 1 and f.getlength(' '.join(words) + '…') > max_width:
        words.pop()
    return [*lines[: max_lines - 1], ' '.join(words).rstrip('.,;:') + '…']


def fit_content(
    title: str,
    description: str,
) -> tuple[ImageFont.FreeTypeFont, list[str], ImageFont.FreeTypeFont, list[str]]:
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
                    title_font,
                    title_lines,
                    description_font,
                    truncate(description_lines, max_lines, description_font, TEXT_WIDTH),
                )

    # Nothing fit: use the smallest title, truncated, and one line of description
    title_font = font(TITLE_SIZES[-1], 700)
    title_lines = truncate(wrap(title, title_font, TEXT_WIDTH), TITLE_MAX_LINES, title_font, TEXT_WIDTH)
    return title_font, title_lines, description_font, truncate(description_lines, 1, description_font, TEXT_WIDTH)


def circular_avatar(size: int) -> Image.Image:
    """Crops the profile photo to a circle with a thin outline, drawn at 4x and scaled down to smooth the edges."""
    scale = 4
    big = size * scale
    with Image.open(PROFILE_PATH) as image:
        avatar = image.convert('RGB').resize((big, big), Image.Resampling.LANCZOS)
    ImageDraw.Draw(avatar).ellipse((0, 0, big - 1, big - 1), outline=BORDER, width=AVATAR_OUTLINE * scale)
    mask = Image.new('L', (big, big), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, big - 1, big - 1), fill=255)
    avatar.putalpha(mask)
    return avatar.resize((size, size), Image.Resampling.LANCZOS)


@dataclass(frozen=True)
class PostCard:
    label: str
    title: str
    description: str
    details: str | None = None  # Shown under the author's name


@dataclass(frozen=True)
class DefaultCard:
    name: str = author
    byline: str = ' '.join(byline_sentences)
    label: str = SITE


Card = PostCard | DefaultCard


def has_own_image(page: dict[str, Any]) -> bool:
    """Blog posts and drafts get an image of their own; every other page shares the default."""
    return page['template'] == 'blog'


def share_image_path(page: dict[str, Any]) -> str:
    return f'og/{page["slug"]}.png' if has_own_image(page) else DEFAULT_IMAGE


def share_image_alt(page: dict[str, Any]) -> str:
    if not has_own_image(page):
        return f'{author}: {DefaultCard.byline}'
    # Post cards show the title and description, so the alt text gives both
    title = page['title_raw']
    separator = ' ' if title.endswith(('.', '!', '?')) else '. '
    return f'{title}{separator}{page["description"]}'


def share_card(page: dict[str, Any]) -> Card:
    if not has_own_image(page):
        return DefaultCard()
    details = None
    if page['published']:
        details = f'{page["published_formatted"]}  ·  {page["length"]} min read'
    return PostCard(
        label=f'{SITE}/blog',
        title=page['title_raw'],
        description=page['description'],
        details=details,
    )


def draw_post_card(card: PostCard) -> Image.Image:
    image = Image.new('RGB', (WIDTH, HEIGHT), BACKGROUND)
    draw = ImageDraw.Draw(image)

    left = PADDING
    draw.text((left, LABEL_TOP), card.label, font=font(LABEL_SIZE, 300), fill=TEXT)

    title_font, title_lines, description_font, description_lines = fit_content(card.title, card.description)
    y = CONTENT_TOP
    for line in title_lines:
        draw.text((left, y), line, font=title_font, fill=TEXT)
        y += round(title_font.size * TITLE_LINE_HEIGHT)
    y += TITLE_DESCRIPTION_GAP
    for line in description_lines:
        draw.text((left, y), line, font=description_font, fill=TEXT)
        y += round(DESCRIPTION_SIZE * DESCRIPTION_LINE_HEIGHT)

    # Footer: avatar, name, and optional details, pinned to the bottom of the image
    avatar = circular_avatar(AVATAR_SIZE)
    image.paste(avatar, (left, AVATAR_TOP), avatar)
    text_left = left + AVATAR_SIZE + 28
    name_font = font(NAME_SIZE, 700)
    if card.details:
        middle = AVATAR_TOP + AVATAR_SIZE // 2
        draw.text((text_left, middle - 6), author, font=name_font, fill=TEXT, anchor='ls')
        draw.text((text_left, middle + 8), card.details, font=font(DETAILS_SIZE, 300), fill=TEXT, anchor='lt')
    else:
        draw.text((text_left, AVATAR_TOP + AVATAR_SIZE // 2), author, font=name_font, fill=TEXT, anchor='lm')
    return image


def draw_default_card(card: DefaultCard) -> Image.Image:
    image = Image.new('RGB', (WIDTH, HEIGHT), BACKGROUND)
    draw = ImageDraw.Draw(image)

    label_font = font(LABEL_SIZE, 300)
    name_font = font(DEFAULT_NAME_SIZE, 700)
    byline_font = font(DEFAULT_BYLINE_SIZE, 400)
    name_lines = wrap(card.name, name_font, DEFAULT_TEXT_WIDTH)
    byline_lines = wrap(card.byline, byline_font, DEFAULT_TEXT_WIDTH)
    name_line_height = round(DEFAULT_NAME_SIZE * DEFAULT_NAME_LINE_HEIGHT)
    byline_line_height = round(DEFAULT_BYLINE_SIZE * DEFAULT_BYLINE_LINE_HEIGHT)
    total = (
        LABEL_SIZE
        + DEFAULT_LABEL_GAP
        + len(name_lines) * name_line_height
        + DEFAULT_NAME_GAP
        + len(byline_lines) * byline_line_height
    )

    # Centres the text block vertically in the left column
    y = (HEIGHT - total) // 2
    draw.text((PADDING, y), card.label, font=label_font, fill=TEXT)
    y += LABEL_SIZE + DEFAULT_LABEL_GAP
    for line in name_lines:
        draw.text((PADDING, y), line, font=name_font, fill=TEXT)
        y += name_line_height
    y += DEFAULT_NAME_GAP
    for line in byline_lines:
        draw.text((PADDING, y), line, font=byline_font, fill=TEXT)
        y += byline_line_height

    # Centres the avatar in the right column, between the two thirds mark and the right padding
    avatar = circular_avatar(DEFAULT_AVATAR_SIZE)
    centre_x = (DEFAULT_COLUMN_RIGHT + WIDTH - PADDING) // 2
    image.paste(avatar, (centre_x - DEFAULT_AVATAR_SIZE // 2, (HEIGHT - DEFAULT_AVATAR_SIZE) // 2), avatar)
    return image


def draw_card(card: Card) -> Image.Image:
    return draw_default_card(card) if isinstance(card, DefaultCard) else draw_post_card(card)


@cache
def _hash_renderer_inputs(stats: tuple[tuple[int, int], ...]) -> str:
    digest = hashlib.sha256()
    for path in (Path(__file__), FONT_PATH, PROFILE_PATH):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def renderer_version() -> str:
    """Changes whenever this file, the font, or the profile photo does, which invalidates the cache."""
    stats = tuple((p.stat().st_mtime_ns, p.stat().st_size) for p in (Path(__file__), FONT_PATH, PROFILE_PATH))
    return _hash_renderer_inputs(stats)


def generate_share_images(pages: list[dict[str, Any]], out_dir: Path) -> tuple[int, int]:
    """Writes each page's card to out_dir / page['og_image']. Returns total images and how many were redrawn."""
    cards: dict[str, Card] = {}
    for page in pages:
        card = share_card(page)
        existing = cards.setdefault(page['og_image'], card)
        if existing != card:
            raise BuildError(
                f'Two different share images would be written to {page["og_image"]}; rename {page["slug"]}'
            )

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    used: set[str] = set()
    drawn = 0
    for image_path, card in cards.items():
        key = hashlib.sha256(f'{renderer_version()}{card!r}'.encode()).hexdigest()
        cached = CACHE_DIR / f'{key}.png'
        used.add(cached.name)
        if not cached.exists():
            # Write then rename, so another build running at the same time never copies a partial file
            partial = cached.with_suffix(f'.{os.getpid()}.tmp')
            draw_card(card).save(partial, format='PNG', optimize=True)
            partial.replace(cached)
            drawn += 1
        output_path = out_dir / image_path
        output_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(cached, output_path)

    for stale in CACHE_DIR.glob('*.png'):
        if stale.name not in used:
            stale.unlink()
    return len(cards), drawn
