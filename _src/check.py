"""Offline checks for the generated GitHub Pages file. Optionally compare a JSONL export."""
import argparse
import json
import re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

import build


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.tags = []
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def values(self, attr):
        return [attrs[attr] for _, attrs in self.tags if attr in attrs]


def check(export=None):
    data = json.loads(build.DATA.read_text(encoding='utf-8'))
    html = build.PAGE.read_text(encoding='utf-8')
    if export:
        raw = [json.loads(line) for line in export.read_text(encoding='utf-8-sig').splitlines() if line.strip()]
        expected = [r['insert']['id'] for r in raw if r['insert']['type'] == 'researchers'
                    or r['merge'].get('display') == 'disclosed']
        assert Counter(expected) == Counter(Page(html).values('data-rm-id')), 'Public researchmap IDs differ'
        assert data['records'] == build.snapshot(export)['records'], 'Import this export before checking'
    assert html == build.build(data), 'Outdated index.html. Run python3 _src/build.py'
    page = Page(html)
    ids = page.values('id')
    assert len(ids) == len(set(ids)), 'Duplicate HTML IDs'
    legacy = {'research', 'career', 'education', 'publications', 'misc', 'talks', 'grants', 'teaching-service', 'media'}
    assert legacy.issubset(ids), 'A legacy anchor is missing'
    for url in page.values('href'):
        if url.startswith('#'):
            assert url[1:] in ids, f'Missing anchor {url}'
        else:
            build.safe_url(url)

    canonical = [a['href'] for t, a in page.tags if t == 'link' and a.get('rel') == 'canonical']
    assert canonical == ['https://yukimiyazaki.github.io/']
    person = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)[1])
    assert person['@type'] == 'Person' and person['url'] == canonical[0]
    assert set(person['sameAs']).issubset(page.values('href')), 'Profile link is missing'
    assert page.values('src') == ['https://www.googletagmanager.com/gtag/js?id=G-XLSSJYPBVE']
    assert html.count("gtag('config',") == html.count("gtag('config', 'G-XLSSJYPBVE')") == 1
    assert len(page.values('data-lang')) == 2 and set(page.values('data-filter')) == {'all', 'first'}
    assert all(a.get('aria-hidden') == 'true' for t, a in page.tags if t == 'svg')
    papers = data['records']['published_papers']
    misc = data['records'].get('misc', [])
    for p in papers + misc:
        assert '<strong>' in build.names(p), f"Check name for record {p['id']}"
        assert build.title(p) in html
        doi = p.get('doi')
        if doi:
            assert 'https://doi.org/' + doi in page.values('href')
            if p.get('pubmed_id') and doi in build.ED['pubmed']:
                assert p['pubmed_id'] == build.ED['pubmed'][doi], f'Conflicting PubMed IDs for {doi}'
    print(f"OK: {len(page.values('data-rm-id'))} records including profile, {len(papers)} publications, "
          f"{len(misc)} other works, {len([i for i in ids if i.startswith('selected-') and i != 'selected-publications'])} selected.")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('export', nargs='?', type=Path)
    check(parser.parse_args().export)
