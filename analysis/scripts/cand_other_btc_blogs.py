"""Blog posts for Gavin Andresen, Peter Todd, Mike Hearn.

 - gavin_andresen: gavintech.blogspot.com (Blogger JSON feed, full content; author field checked).
   gavinandresen.ninja (2015-2016) now redirects off-site and archive.org was offline -> not collected.
 - peter_todd:     petertodd.org (all post links on the index page; <article class="post"> content).
 - mike_hearn:     Medium RSS feeds medium.com/feed/@octskyward and blog.plan99.net/feed (most recent
                   ~10 posts each, full content:encoded; dc:creator checked).
Code blocks (<pre>, div.highlight), blockquotes and figure captions are removed.
Output: corpus/candidates/<slug>/blog_docs.jsonl ; raw/blog/*
"""
import json
import re
import sys
from datetime import datetime, timezone

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import CAND, fetch, html_to_text, make_rec, raw_dir

DROP = ('blockquote', 'pre', 'div.highlight', 'figure', 'figcaption', 'script', 'style', 'div.quote')


def iso_utc(s):
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        return dt.date().isoformat(), None
    u = dt.astimezone(timezone.utc)
    return u.date().isoformat(), u.strftime('%Y-%m-%dT%H:%M:%SZ')


def write(slug, recs):
    with open(CAND / slug / 'blog_docs.jsonl', 'w') as f:
        for r in sorted(recs, key=lambda r: r['date'] or ''):
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(slug, len(recs), sum(r['words'] for r in recs))


def gavin():
    slug = 'gavin_andresen'
    rd = raw_dir(slug, 'blog')
    url = 'https://gavintech.blogspot.com/feeds/posts/default?alt=json&max-results=500'
    d = json.loads(fetch(url, rd / 'gavintech_feed.json'))
    recs = []
    for e in d['feed'].get('entry', []):
        if e['author'][0]['name']['$t'] != 'Gavin Andresen':
            continue
        link = next(l['href'] for l in e['link'] if l['rel'] == 'alternate')
        date, dt = iso_utc(e['published']['$t'])
        text = html_to_text(e['content']['$t'], drop_selectors=DROP)
        r = make_rec(slug, 'blog:' + link, e['title']['$t'], date, None, 'blog', link, text)
        r['published_utc'] = dt  # Blogger publish time (may be scheduled/edited); not a writing timestamp
        recs.append(r)
    write(slug, recs)


def todd():
    slug = 'peter_todd'
    rd = raw_dir(slug, 'blog')
    idx = fetch('https://petertodd.org/', rd / 'index.html')
    from bs4 import BeautifulSoup
    links = sorted(set(re.findall(r'href="(/20\d\d/[^"#?]+)"', idx)))
    recs = []
    for l in links:
        url = 'https://petertodd.org' + l
        h = fetch(url, rd / (l.strip('/').replace('/', '_') + '.html'), delay=2)
        if not h:
            continue
        soup = BeautifulSoup(h, 'lxml')
        art = soup.select_one('article.post')
        title = soup.select_one('h1.post-title').get_text(' ', strip=True)
        t = soup.select_one('time[datetime]')
        date = iso_utc(t['datetime'])[0] if t else l[1:5]
        body = art.select_one('div.post-content') or art
        text = html_to_text(str(body), drop_selectors=DROP)
        recs.append(make_rec(slug, 'blog:' + l, title, date, None, 'blog', url, text))
    write(slug, recs)


def hearn():
    slug = 'mike_hearn'
    rd = raw_dir(slug, 'blog')
    from bs4 import BeautifulSoup
    recs = {}
    for url, fn in (('https://medium.com/feed/@octskyward', 'medium_octskyward.xml'),
                    ('https://blog.plan99.net/feed', 'blog_plan99.xml')):
        x = fetch(url, rd / fn, delay=3)
        soup = BeautifulSoup(x, 'xml')
        for it in soup.find_all('item'):
            creator = it.find('creator')
            if not creator or creator.get_text(strip=True) != 'Mike Hearn':
                continue
            link = it.find('link').get_text(strip=True).split('?')[0]
            key = link.rstrip('/').split('-')[-1]  # medium post id
            if key in recs:
                continue
            ce = it.find('encoded')
            if not ce:
                continue
            text = html_to_text(ce.get_text(), drop_selectors=DROP)
            pd = datetime.strptime(it.find('pubDate').get_text(strip=True), '%a, %d %b %Y %H:%M:%S %Z')
            r = make_rec(slug, 'blog:medium:' + key, it.find('title').get_text(strip=True),
                         pd.date().isoformat(), None, 'blog', link, text)
            r['published_utc'] = pd.strftime('%Y-%m-%dT%H:%M:%SZ')
            recs[key] = r
    write(slug, list(recs.values()))


def gavin_ninja():
    """gavinandresen.ninja (Ghost blog, 2015-2017+) via Wayback: earliest 200 capture of each post path."""
    slug = 'gavin_andresen'
    rd = raw_dir(slug, 'blog_ninja')
    from bs4 import BeautifulSoup
    cdx = fetch('https://web.archive.org/cdx/search/cdx?url=gavinandresen.ninja/*&output=json'
                '&fl=original,timestamp&filter=statuscode:200&filter=mimetype:text/html',
                rd / 'cdx.json', delay=5)
    rows = json.loads(cdx)[1:]
    best = {}
    for orig, ts in rows:
        path = re.sub(r'^https?://gavinandresen\.ninja(:80)?', '', orig).split('?')[0].split('#')[0].rstrip('/')
        if not path or re.match(r'/(tag|page|rss|author|assets|content|ghost|amp|favicon)', path) or '/amp' in path:
            continue
        if path not in best or ts < best[path]:
            best[path] = ts
    recs = list(load_existing(slug))
    for path, ts in sorted(best.items()):
        url = f'https://web.archive.org/web/{ts}id_/http://gavinandresen.ninja{path}'
        h = fetch(url, rd / (path.strip('/').replace('/', '_') + f'_{ts}.html'), delay=5)
        if not h:
            continue
        soup = BeautifulSoup(h, 'lxml')
        # Svbtle platform: <article class="post"> holds <time>, <h1 class="article_title"> and the body paragraphs
        tt = soup.select_one('h1.article_title, h1.post-title, h1')
        title_txt = tt.get_text(' ', strip=True) if tt else path
        body = soup.select_one('article.post, section.post-content, div.post-content, div.gh-content')
        if body:
            for x in body.select('time, h1.article_title, figure'):
                x.decompose()
        if not body:
            print('no body', path)
            continue
        au = soup.select_one('meta[name="author"], a[rel="author"], span.author-name, .author-name')
        tm = BeautifulSoup(h, 'lxml').select_one('time[datetime]')
        pm = soup.select_one('meta[property="article:published_time"]')
        when = (pm['content'] if pm else (tm['datetime'] if tm else None))
        date = when[:10] if when else None
        text = html_to_text(str(body), drop_selectors=DROP)
        r = make_rec(slug, 'blog:ninja:' + path, title_txt, date, None, 'blog',
                     'http://gavinandresen.ninja' + path, text)
        r['archive_capture'] = url
        r['published_raw'] = when
        recs.append(r)
    write(slug, recs)


def load_existing(slug):
    p = CAND / slug / 'blog_docs.jsonl'
    if p.exists():
        for l in open(p):
            r = json.loads(l)
            if not r['id'].startswith('blog:ninja:'):
                yield r


if __name__ == '__main__':
    for a in sys.argv[1:]:
        {'gavin': gavin, 'gavin_ninja': gavin_ninja, 'todd': todd, 'hearn': hearn}[a]()
