"""Builds the JSON-LD (schema.org) structured data embedded in pages for search and answer engines."""

import json
from typing import Any

from builder.config import author, domain, language, site_name, social_profile_urls

PERSON_ID = f'{domain}#person'
WEBSITE_ID = f'{domain}#website'

JsonNode = dict[str, Any]


def person(resume_data: dict[str, list[dict[str, Any]]]) -> JsonNode:
    node: JsonNode = {
        '@type': 'Person',
        '@id': PERSON_ID,
        'name': author,
        'url': domain,
        'image': f'{domain}static/assets/profile.jpg',
        'sameAs': social_profile_urls,
    }
    # The first employment entry is the current job while its dates run to "Now"
    current = next(iter(resume_data.get('employment', [])), None)
    if current and current['dates'].endswith('Now'):
        node['jobTitle'] = current['role']
        node['worksFor'] = {'@type': 'Organization', 'name': current['org']}
    return node


def author_reference() -> JsonNode:
    return {'@type': 'Person', '@id': PERSON_ID, 'name': author, 'url': f'{domain}about/'}


def blog_posting(post: dict[str, Any]) -> JsonNode:
    node: JsonNode = {
        '@type': 'BlogPosting',
        'headline': post['title_raw'],
        'description': post['description'],
        'url': post['url'],
        'mainEntityOfPage': post['url'],
        'datePublished': post['published'].isoformat(),
        'dateModified': (post['modified'] or post['published']).isoformat(),
        'author': author_reference(),
        'image': domain + post['og_image'],
        'inLanguage': language,
        'wordCount': post['word_count'],
    }
    if post['tags']:
        node['keywords'] = post['tags']
    return node


def breadcrumbs(post: dict[str, Any]) -> JsonNode:
    trail = [('Home', domain), ('Blog', f'{domain}blog/'), (post['title_raw'], post['url'])]
    return {
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': i, 'name': name, 'item': url}
            for i, (name, url) in enumerate(trail, start=1)
        ],
    }


def graph_for(page: dict[str, Any], resume_data: dict[str, list[dict[str, Any]]]) -> list[JsonNode]:
    """Returns the JSON-LD nodes for a page, or an empty list if it has none."""
    if page['template'] == 'blog' and page['published']:
        return [blog_posting(page), breadcrumbs(page)]
    if page['slug'] == 'index':
        website: JsonNode = {
            '@type': 'WebSite',
            '@id': WEBSITE_ID,
            'url': domain,
            'name': site_name,
            'inLanguage': language,
            'author': {'@id': PERSON_ID},
        }
        return [website, person(resume_data)]
    if page['slug'] == 'about':
        profile: JsonNode = {
            '@type': 'ProfilePage',
            'url': page['url'],
            'name': page['title_raw'],
            'mainEntity': {'@id': PERSON_ID},
        }
        return [profile, person(resume_data)]
    return []


def to_json(nodes: list[JsonNode]) -> str:
    data = {'@context': 'https://schema.org', '@graph': nodes}
    # Escape "</" so the JSON can't close the surrounding <script> element early
    return json.dumps(data, ensure_ascii=False, indent=2).replace('</', '<\\/')
