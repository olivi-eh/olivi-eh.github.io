# Contributing to this repository

Thank you for your interest in contributing to my personal website and blog! Since this is a personal project, contributions are generally limited to bug fixes for the static site generator, layout improvements, and typo corrections in my posts.

## How to contribute

### 1. Reporting issues
If you find a broken link, a layout bug, or a rendering issue, please open an issue on the GitHub repository detailing:
- The URL where the bug occurred.
- A description of the issue (and screenshot if applicable).
- Steps to reproduce it.

### 2. Submitting typo fixes or improvements
If you've spotted a typo or want to submit a layout bug fix:
1. Fork this repository.
2. Create a new branch (e.g., `git checkout -b fix/typo-on-about-page`).
3. Make your changes.
4. Open a Pull Request detailing the changes made.

---

## Development guide

### Prerequisites
Make sure you have [uv](https://github.com/astral-sh/uv) installed.

### Setup & local testing
1. Clone your fork and navigate to the directory:
   ```sh
   git clone https://github.com/your-username/olivi-eh.github.io.git
   cd olivi-eh.github.io
   ```
2. *(Maintainer only)* Clone the private Font Awesome Pro assets repo into `vendor/fa-pro/`:
   ```sh
   git clone https://github.com/olivi-eh/fa-pro.git vendor/fa-pro
   ```
   Without `vendor/fa-pro/`, the dev server (`./dev.sh`) and `uv run build.py --allow-missing-fa` still succeed with a warning and an empty icon stylesheet so you can work on layout, content, and generator code normally.
3. Start the local development server:
   ```sh
   ./dev.sh
   ```
4. Open your browser and navigate to [http://localhost:8082](http://localhost:8082). The server automatically rebuilds the site whenever files change under `notes/`, `data/`, `templates/`, `static/`, or `static-root/` (refresh your browser to see updates).

### Checks and tests
Before opening a pull request, run the linter, type checker, test suite, and production build:

```sh
uv run --locked ruff check
uv run --locked ty check
uv run --locked pytest
uv run --locked build.py --allow-missing-fa
```

### Formatting and style
- Keep Markdown files clean and follow the front-matter templates.
- Write clear commit messages.
