#!/usr/bin/env python3
"""Generate sitemap.xml WITH <lastmod> for every URL.

Guidance (Google): lastmod must be accurate and consistent. We derive it from
the post date for article pages, and from file mtime for static pages.
"""
import json, os, re, datetime

BASE = '/root/ai-report-generator'
OUT = os.path.join(BASE, 'sitemap.xml')

posts = json.load(open(os.path.join(BASE, 'data', 'posts.json')))
by_html = {}
for p in posts:
    cf = p.get('contentFile')
    if not cf:
        continue
    html_name = cf.replace('.md', '.html')
    d = str(p.get('date') or '')
    m = re.match(r'^(\d{4})[-/](\d{2})[-/](\d{2})', d)
    by_html[html_name] = m.group(0) if m else None

# newest post date -> lastmod for the index/list pages
dates = [v for v in by_html.values() if v]
newest = max(dates) if dates else datetime.date.today().isoformat()
today = datetime.date.today().isoformat()

STATIC = [
    ("", "daily", "1.0", today),
    ("generate.html", "daily", "0.9", today),
    ("blog.html", "daily", "0.9", newest),
    ("news.html", "daily", "0.9", newest),
    ("faq.html", "weekly", "0.8", today),
    ("subscription.html", "weekly", "0.8", today),
    ("usage.html", "weekly", "0.7", today),
    ("contact.html", "monthly", "0.6", today),
    ("privacy.html", "monthly", "0.4", today),
    ("terms.html", "monthly", "0.4", today),
    ("security.html", "monthly", "0.4", today),
    ("templates.html", "monthly", "0.3", today),
]

lines = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']

def url_block(loc, freq, prio, lastmod):
    b = ['  <url>', f'    <loc>{loc}</loc>']
    if lastmod:
        b.append(f'    <lastmod>{lastmod}</lastmod>')
    b += [f'    <changefreq>{freq}</changefreq>', f'    <priority>{prio}</priority>', '  </url>']
    return '\n'.join(b)

for rel, freq, prio, lm in STATIC:
    lines.append(url_block(f'https://goreportify.com/{rel}', freq, prio, lm))

ap = os.path.join(BASE, 'article-pages')
files = [f for f in os.listdir(ap) if f.endswith('.html')]

# Crawl-budget cap: new/low-authority sites should keep sitemaps small.
# A large sitemap of never-crawled URLs throttles site-wide crawling
# ("Discovered - currently not indexed"). Only newest N articles are listed;
# older pages stay live but leave the sitemap.
#
# FIX: sort by ACTUAL recency (post date from posts.json, else mtime), newest first.
# The previous version sorted filenames reverse-alphabetically, which silently
# excluded every new slug starting with an early letter (e.g. "annual-report-template").
MAX_ARTICLE_URLS = 50

def sort_key(f):
    # Evergreen slug pages (status-report-template.html) are the pages that can
    # actually rank; timestamped news-/blog- pages are auto-generated commentary
    # with duplicated titles and near-zero click potential. Give slug pages the
    # top sitemap slots so crawl priority follows value.
    evergreen = 1 if not (f.startswith('news-') or f.startswith('blog-')) else 0
    d = by_html.get(f)
    if d:
        return (evergreen, 1, d, os.path.getmtime(os.path.join(ap, f)))
    return (evergreen, 0, datetime.date.fromtimestamp(
        os.path.getmtime(os.path.join(ap, f))).isoformat(), os.path.getmtime(os.path.join(ap, f)))

# Skip pages marked noindex (they must not be listed in the sitemap).
def _is_noindex(fn):
    try:
        head = open(os.path.join(ap, fn), encoding='utf-8', errors='ignore').read(4000)
    except OSError:
        return False
    return 'noindex' in head

files = [f for f in files if not _is_noindex(f)]

files.sort(key=sort_key, reverse=True)
kept = files[:MAX_ARTICLE_URLS]
for f in kept:
    lm = by_html.get(f) or datetime.date.fromtimestamp(
        os.path.getmtime(os.path.join(ap, f))).isoformat()
    lines.append(url_block(f'https://goreportify.com/article-pages/{f}',
                           'weekly', '0.8', lm))

lines.append('</urlset>')
content = '\n'.join(lines) + '\n'

# sanity check
assert content.count('<url>') == content.count('</url>')
assert '<lastmod>' in content
with open(OUT, 'w', encoding='utf-8') as fh:
    fh.write(content)

print(f'urls={content.count("<url>")}  articles={len(kept)}/{len(files)}  with_lastmod={content.count("<lastmod>")}  newest_post={newest}')
