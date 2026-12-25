"""Convert JPEG/PNG images to resized WebP and update references in notes/ and data/resume.toml.

Usage: uv run optimize_images.py [--max-width N] [--max-height N] [--lossless] <file or directory>...

Images are resized proportionally without upscaling and stripped of metadata
(including GPS location). The original file is deleted once converted.
"""

import argparse
import re
import sys
from pathlib import Path

from PIL import Image, ImageOps

from builder.config import DATA_DIR, NOTES_DIR, ROOT_DIR, STATIC_DIR

DEFAULT_MAX_WIDTH = 1600
QUALITY: dict[str, int] = {'.jpg': 80, '.jpeg': 80, '.png': 90}


def optimize(
    path: Path,
    *,
    max_width: int = DEFAULT_MAX_WIDTH,
    max_height: int | None = None,
    lossless: bool = False,
) -> tuple[int, int]:
    output_path = path.with_suffix('.webp')
    with Image.open(path) as opened:
        image = ImageOps.exif_transpose(opened)
        scale = 1.0
        if max_width > 0 and image.width > max_width:
            scale = min(scale, max_width / image.width)
        if max_height is not None and max_height > 0 and image.height > max_height:
            scale = min(scale, max_height / image.height)
        if scale < 1.0:
            new_size_px = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
            image = image.resize(new_size_px, Image.Resampling.LANCZOS)
        if image.mode not in ('RGB', 'RGBA'):
            has_alpha = 'A' in image.getbands() or 'transparency' in image.info
            image = image.convert('RGBA' if has_alpha else 'RGB')
        if lossless:
            image.save(output_path, 'WEBP', lossless=True, method=6)
        else:
            image.save(output_path, 'WEBP', quality=QUALITY[path.suffix.lower()], method=6)

    old_size, new_size = path.stat().st_size, output_path.stat().st_size
    path.unlink()
    return old_size, new_size


def update_references(old: Path, new: Path) -> None:
    old_url = '/' + old.relative_to(ROOT_DIR).as_posix()
    new_url = '/' + new.relative_to(ROOT_DIR).as_posix()
    for note in NOTES_DIR.rglob('*.md'):
        text = note.read_text(encoding='utf-8')
        if old_url in text:
            note.write_text(text.replace(old_url, new_url), encoding='utf-8')

    assets_dir = (STATIC_DIR / 'assets').resolve()
    resume_toml = DATA_DIR / 'resume.toml'
    if old.resolve().parent == assets_dir and resume_toml.is_file():
        text = resume_toml.read_text(encoding='utf-8')
        updated = re.sub(
            rf'(logo(?:_dark)?\s*=\s*"){re.escape(old.name)}"',
            rf'\g<1>{new.name}"',
            text,
        )
        if updated != text:
            resume_toml.write_text(updated, encoding='utf-8')


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description='Convert JPEG/PNG images to resized WebP and update references in notes/ and data/resume.toml.',
    )
    parser.add_argument(
        'paths',
        nargs='*',
        help='Image file(s) or directory(ies) to optimize.',
    )
    parser.add_argument(
        '--max-width',
        type=int,
        default=DEFAULT_MAX_WIDTH,
        help=f'Maximum image width in pixels (0 to disable; default: {DEFAULT_MAX_WIDTH}).',
    )
    parser.add_argument(
        '--max-height',
        type=int,
        default=None,
        help='Maximum image height in pixels (default: no height limit).',
    )
    parser.add_argument(
        '--lossless',
        action='store_true',
        help='Encode WebP losslessly (ideal for flat logos and graphics).',
    )
    args = parser.parse_args(argv)
    if not args.paths:
        parser.print_usage(sys.stderr)
        sys.exit(2)
    return args


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    paths: list[Path] = []
    for arg in args.paths:
        p = Path(arg).resolve()
        paths += sorted(p.rglob('*')) if p.is_dir() else [p]

    total_old = total_new = 0
    for path in paths:
        if path.suffix.lower() not in QUALITY:
            continue
        if not path.is_relative_to(ROOT_DIR):
            print(f'Skipping {path}: outside repository root', file=sys.stderr)
            continue
        old_size, new_size = optimize(
            path,
            max_width=args.max_width,
            max_height=args.max_height,
            lossless=args.lossless,
        )
        update_references(path, path.with_suffix('.webp'))
        total_old += old_size
        total_new += new_size
        print(f'{path.relative_to(ROOT_DIR)}: {old_size // 1024} KB -> {new_size // 1024} KB')

    if total_old:
        print(f'Total: {total_old // 1024} KB -> {total_new // 1024} KB')


if __name__ == '__main__':
    main()
