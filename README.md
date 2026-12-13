![GitHub branch check runs](https://img.shields.io/github/check-runs/olivi-eh/olivi-eh.github.io/main)
![GitHub License](https://img.shields.io/github/license/olivi-eh/olivi-eh.github.io)

# Personal website

Source for my personal website and blog, hosted at [olivi-eh.dev](https://olivi-eh.dev/). It's built by a small custom static site generator that renders Markdown notes through Jinja2 templates.

- **Markdown content:** pages and posts are plain Markdown files with front matter.
- **Pretty URLs:** every page is served from its own directory (`/about/` rather than `/about.html`).
- **Feeds:** RSS and Atom feeds with each post's full content, plus a sitemap, are generated on every build.
- **Dark mode:** Catppuccin Latte or Mocha, following the system setting. A footer button switches to the other one; the choice is kept in `localStorage` only while it differs from the system's.
- **Share images:** every blog post and draft gets a generated 1200x630 preview image for social media links, served at `/og/<post>.png`; every other page shares `/og/default.png` (name, byline, and profile photo). Images are cached in `.cache/og/`, so rebuilds only redraw posts whose title, description, or date changed.
- **Tag pages:** every tag used by a published post gets a page at `/tags/<tag>/`. They're kept out of search engines (`robots.txt`, `noindex`, and left out of the sitemap).
- **Structured data:** JSON-LD for search and answer engines: `WebSite` and `Person` on the home page, `ProfilePage` on /about/, and `BlogPosting` with breadcrumbs on posts. Social profiles and other identity details live in `builder/config.py`.
- **Link checking:** the build fails if any page links to an internal page or asset that doesn't exist.
- **Dev server:** local preview with automatic rebuilds on save. Drafts in `notes/wip/` are rendered too, at `/wip/`, which the blog index links to.

## Quick start

The only requirement is [uv](https://github.com/astral-sh/uv), which installs the right Python version (see `.python-version`) and dependencies on first run.

```sh
git clone https://github.com/olivi-eh/olivi-eh.github.io.git
cd olivi-eh.github.io
./dev.sh
```

The site is served at [http://localhost:8082](http://localhost:8082) and rebuilds whenever a file in `notes/`, `data/`, `templates/`, `static/`, or `static-root/` changes.

To produce a one-time production build in `out/`:

```sh
uv run build.py
```

## Project layout

```
notes/
  blog/          Blog posts, served at /<filename>/ and listed in the feeds
  meta/          Standalone pages (index, about, now, 404, ...)
  wip/           Drafts (git ignored) and the post template; dev server only, at /wip/<filename>/
data/            Structured content (resume.toml: employment, projects, education)
templates/       Jinja2 templates (default, blog, blog-index, index, tag, wip-index) and partials (_*.html)
static/          CSS, fonts, and images, served at /static/
static-root/     Files copied to the site root (CNAME, robots.txt)
builder/         The site generator (builder/fonts/ holds the font used for share images)
build.py         Entry point for builds and the dev server
optimize_images.py
out/             Build output (git ignored)
.cache/          Generated share images, reused between builds (git ignored)
```

## Writing content

Each note starts with front matter, followed by a `---` line and the Markdown body:

```
title: My post title
description: One-line summary used in feeds and meta tags.
tags: first-tag
tags: second-tag
published: 2026-01-31
modified: 2026-01-31
template: blog
---
```

| Key | Notes |
| --- | --- |
| `title` | Page title. Omit it to use the site's default title. |
| `description` | Used for meta tags and feeds. Defaults to the site description. The build warns if it's missing (except on the home page) or over 160 characters. |
| `tags` | Repeat the key once per tag. Use lowercase slugs, since each one becomes a `/tags/<tag>/` URL. |
| `published` | `YYYY-MM-DD`. Posts without it are left out of the blog list and feeds. |
| `modified` | `YYYY-MM-DD`. Shown in the footer and used in the sitemap. The home page and blog index use the newest post's date instead when it's later, since they list posts. |
| `template` | `default` (the default), `blog`, `blog-index`, or `index`. (`tag` is used only for generated tag pages.) |
| `related` | Optional, repeatable. The slug (file name without `.md`) of a published post to list under "Related posts". |

The build warns about any other key, which usually means a typo.

Reading time is worked out from the word count (250 words per minute, not counting code blocks and tables), so there's no key for it.

> [!IMPORTANT]
> Every file in `notes/blog/` is published on the next deploy, whatever its `published` date. Keep drafts in `notes/wip/` until they're ready. `notes/wip/!template.md` is a starting point for new posts.
>
> Drafts are git ignored, so they're never committed or deployed. The dev server renders them at `/wip/<filename>/`, with an index at [/wip/](http://localhost:8082/wip/). They stay out of the blog list, tag pages, feeds, and sitemap. Their tags aren't linked, and `related` can only point at published posts.
>
> As a safety net, the production build fails if a file in `notes/blog/` has no title or still has a placeholder from the template (`TITLE`, `DESCRIPTION`, `TAG`). The dev server only warns.

### Markdown extras

On top of standard Markdown (with tables, fenced code, attribute lists, and admonitions):

- **Footnotes:** reference with `[^1]` or `[^*]`, and define at the start of a line with `[^1]: text`. Definitions render in place as small text rather than at the end of the page.
- **Headings:** each page has exactly one `<h1>`. Standalone pages start with a `#` heading and use `##` for sections. Posts get their `<h1>` from the title, so their sections start at `##`; the build warns about a `#` in a post. On the home page, the site name in the header is the `<h1>`, so `index.md` uses only `##`.
- **Shortcodes:** `{caption: text}` for an image caption and `{small: text}` for small text. An image followed by a caption on the next line renders as a `<figure>` with a `<figcaption>`, so give the image alt text that describes what it shows rather than repeating the caption.
- **Cards:** `{cards: <section>}` on a line of its own renders that section of `data/resume.toml` as cards. Add `limit=N` to show only the first N entries, and `more=/url/` to add a "See all" link, as in `{cards: employment limit=2 more=/employment/}`.
- **External links:** links to other sites and to PDFs open in a new tab automatically, with `rel="noopener"`, and screen readers announce that they open a new tab. Links to the profiles in `social_profiles` (`builder/config.py`) also get `rel="me"`.
- **Internal links:** a trailing slash is added to links to pages (`/about` becomes `/about/`), which saves a redirect.
- **Tables:** wrapped in a container that scrolls sideways on narrow screens.
- **Images:** local images get `loading="lazy"` and their width and height added automatically.
- **Icons:** Font Awesome `<i>` icons are decorative, so every page gets `aria-hidden="true"` added to them at build time.

### Resume, employment, and projects

The cards on `/resume/`, `/employment/`, and `/projects/` all come from `data/resume.toml`, so each entry is written once. Entries are listed newest first, and `/resume/` shows the first two of each section. Each entry needs `role`, `org`, `dates`, `logo` (a file in `static/assets/`), `logo_height` (30, 35, or 40), and `highlights`. `location`, `website`, `source`, `logo_alt`, and `logo_dark` (a copy of the logo shown in dark mode) are optional.

### Adding images

Put images in `static/images/<post-name>/`, reference them as `/static/images/<post-name>/<file>`, then convert them before committing:

```sh
uv run optimize_images.py static/images/<post-name>/
```

This resizes each JPEG or PNG to at most 1600 px wide, converts it to WebP, strips all metadata (including GPS location), and updates references in `notes/`.

## Deployment

Every push to `main` runs [gh-pages-deploy.yaml](.github/workflows/gh-pages-deploy.yaml), which builds the site and deploys `out/` to GitHub Pages. In the repository settings, the Pages source must be set to **GitHub Actions**.
