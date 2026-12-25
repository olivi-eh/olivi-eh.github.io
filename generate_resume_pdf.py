"""Generate static/assets/OlivierBourgeois-Resume.pdf from data/resume.toml.

Usage: uv run generate_resume_pdf.py [--output PATH]

Renders templates/resume-pdf.html with Jinja2 and prints it to PDF via headless Chrome/Chromium.
"""

import argparse
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

import jinja2

from builder.config import DATA_DIR, STATIC_DIR, TEMPLATES_DIR, author, language

DEFAULT_OUTPUT: Path = STATIC_DIR / 'assets' / 'OlivierBourgeois-Resume.pdf'

CHROME_CANDIDATES: tuple[str, ...] = (
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    'google-chrome',
    'chromium',
    'chromium-browser',
)


def find_chrome() -> str:
    for candidate in CHROME_CANDIDATES:
        if Path(candidate).is_file():
            return candidate
        found = shutil.which(candidate)
        if found:
            return found
    raise FileNotFoundError('Could not find Google Chrome or Chromium for headless PDF rendering.')


def render_resume_html() -> str:
    with (DATA_DIR / 'resume.toml').open('rb') as f:
        raw = tomllib.load(f)

    pdf_meta = raw.get('pdf', {})
    emp_limit = int(pdf_meta.get('employment_limit', 2))
    proj_limit = int(pdf_meta.get('projects_limit', 2))

    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=True,
    )
    template = env.get_template('resume-pdf.html')
    return template.render(
        author=author,
        language=language,
        pdf=pdf_meta,
        employment=raw.get('employment', [])[:emp_limit],
        projects=raw.get('projects', [])[:proj_limit],
        education=raw.get('education', []),
    )


def generate_pdf(output_path: Path = DEFAULT_OUTPUT) -> Path:
    chrome = find_chrome()
    html = render_resume_html()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        html_path = Path(tmp) / 'resume.html'
        html_path.write_text(html, encoding='utf-8')
        subprocess.run(
            [
                chrome,
                '--headless=new',
                '--disable-gpu',
                '--no-pdf-header-footer',
                f'--print-to-pdf={output_path.resolve()}',
                html_path.resolve().as_uri(),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
    return output_path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Generate the PDF resume from data/resume.toml.')
    parser.add_argument(
        '--output',
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f'Output PDF path (default: {DEFAULT_OUTPUT.relative_to(STATIC_DIR.parent)}).',
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    try:
        out = generate_pdf(args.output)
    except (FileNotFoundError, subprocess.CalledProcessError) as e:
        print(f'Error generating resume PDF: {e}', file=sys.stderr)
        sys.exit(1)
    print(f'Generated {out} ({out.stat().st_size // 1024} KB)')


if __name__ == '__main__':
    main()
