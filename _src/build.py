"""Rebuild the standalone page, optionally refreshing its public researchmap data."""
import argparse
import calendar
import json
import re
from collections import defaultdict
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

import figures

SRC = Path(__file__).resolve().parent
PAGE = SRC.parent / 'index.html'
DATA = SRC / 'public.json'
ED = json.loads((SRC / 'editorial.json').read_text(encoding='utf-8'))
PROFILE = 'R000064230'
RESEARCHMAP = 'https://researchmap.jp/yukimiyazaki/'
FIELDS = {
    'published_papers': 'paper_title authors publication_name volume number starting_page ending_page published_paper_owner_roles referee',
    'misc': 'paper_title authors publication_name volume number starting_page ending_page published_paper_owner_roles',
    'presentations': 'presentation_title event invited presentation_type promoter location address_country',
    'research_experience': 'affiliation section job job_title',
    'education': 'affiliation department course',
    'others': 'other_title',
    'teaching_experience': 'subject_name institution_name description',
    'social_contribution': 'social_contribution_title',
    'research_projects': 'research_project_title offer_organization system_name category research_project_owner_role',
    'media_coverage': 'media_coverage_title event publisher media_coverage_type',
}


def safe_url(url):
    parsed = urlsplit(url)
    if (parsed.scheme != 'https' or not parsed.hostname or parsed.username or
            any(c.isspace() or ord(c) < 32 for c in url) or '\\' in url):
        raise ValueError(f'Invalid link: {url!r}')
    return url


def snapshot(path):
    """Only take public fields for this profile. Never copy the raw export."""
    groups = defaultdict(list)
    seen = set()
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        head, m = row['insert'], row['merge']
        kind, rid = head['type'], head['id']
        if kind == 'researchers':
            if rid != PROFILE or m['permalink'] != 'yukimiyazaki' or rid in seen:
                raise ValueError('Expected one profile for yukimiyazaki')
            if m.get('display_profile') != 'disclosed':
                raise ValueError('The profile is not public. Review visibility before rebuilding.')
            seen.add(rid)
            continue
        if head['user_id'] != PROFILE:
            raise ValueError('Unexpected profile in export')
        if m.get('display') != 'disclosed':
            continue
        if kind not in FIELDS or rid in seen or not re.fullmatch('[0-9]+', rid):
            raise ValueError(f'Check record type or duplicate ID: {kind} {rid}')
        seen.add(rid)
        item = {'id': rid}
        for key in FIELDS[kind].split():
            if key not in m:
                continue
            value = m[key]
            if key == 'authors':
                value = [v['name'] for v in (value.get('en') or value['ja'])]
            elif isinstance(value, dict):
                value = {k: v for k, v in value.items() if k in ('en', 'ja') and isinstance(v, str)}
            item[key] = value
        for key in ('publication_date', 'from_date', 'to_date', 'from_event_date', 'to_event_date'):
            if key in m:
                stamp = m[key]
                if not re.fullmatch(r'[0-9]{4}(-[0-9]{2}(-[0-9]{2})?)?', stamp):
                    raise ValueError(f'Unexpected date in record {rid}')
                if stamp != '9999':
                    date.fromisoformat((stamp + '-01-01')[:10])
                item[key] = stamp
        for name in ('doi', 'pubmed_id', 'grant_number'):
            values = m.get('identifiers', {}).get(name)
            if values:
                item[name] = values[0].strip().rstrip('.')
        if kind == 'research_projects' and 'overall_grant_amount' in m:
            item['amount'] = int(m['overall_grant_amount']['total_cost'])
        if kind == 'media_coverage' and m.get('location', {}).get('en', '').startswith('https://'):
            item['url'] = safe_url(m['location']['en'])
        for ref in m.get('see_also', []):
            url, label = ref['@id'], ref.get('label')
            if not url.startswith('https://'):
                continue
            if kind == 'research_projects' and label in ('kaken', 'rm:misc', 'rm:published_papers'):
                item[label] = safe_url(url)
            elif kind in ('presentations', 'media_coverage') and label == 'url':
                item['pdf' if url.endswith('.pdf') else 'url'] = safe_url(url)
            elif kind in ('published_papers', 'misc') and label != 'doi':
                if label == 'code' or urlsplit(url).hostname in ('github.com', 'gitlab.com'):
                    item['code'] = safe_url(url)
        groups[kind].append(item)
    if PROFILE not in seen or not groups['published_papers']:
        raise ValueError('Missing profile or publications. Use a complete researchmap export.')
    for rows in groups.values():
        rows.sort(key=lambda x: x.get('publication_date') or x.get('from_date') or x.get('from_event_date', ''), reverse=True)
    return {'updated': date.today().isoformat(), 'records': dict(groups)}


def bi(en, ja):
    if not en or not ja or en == ja:
        return escape(en or ja)
    return f'<span class="en" lang="en">{escape(en)}</span><span class="ja" lang="ja">{escape(ja)}</span>'


def localized(value):
    ja, en = value.get('ja', ''), value.get('en', '')
    if not ja or ja == en:
        ja = ED['japanese'].get(en, ja)
    ja = ja.replace('神経科・精神科 医員 (~2024/03;専門研修プログラム)', '神経科・精神科 医員（2024年3月まで専門研修プログラム）')
    ja = ja.replace('-新型タバコ問題も含め-', '―新型タバコ問題も含め―')
    en = en.replace('heat-not-bun ', 'heat-not-burn ').replace('INTERNATIONAL PSYCHOGERIATRICS', 'International Psychogeriatrics')
    en = en or ED['translations'].get(ja, '')
    if en and not ja:
        return f'<span lang="en">{escape(en)}</span>'
    if ja and not en:
        return f'<span lang="ja">{escape(ja)}</span>'
    return bi(en, ja)


def link(url, label, ja=''):
    return f'<a href="{escape(safe_url(url))}">{bi(label, ja)}</a>'


def links(items):
    return '<div class="links">' + ''.join(items) + '</div>' if items else ''


def date_text(stamp):
    if stamp == '9999':
        return bi('Present', '現在')
    if len(stamp) < 7:
        return escape(stamp)
    year, month = stamp[:4], int(stamp[5:7])
    return bi(f'{calendar.month_abbr[month]} {year}', f'{year}年{month}月')


def title(p):
    val = p['paper_title']
    text = val.get('en') or val['ja']
    clean = (text.replace('Evalution', 'Evaluation').replace('lewy bodies', 'Lewy bodies')
             .replace('‒', '–').replace('ウエラブル', 'ウェアラブル').replace('14 年', '14年'))
    return escape(clean, quote=False).replace('123I-MIBG', '<sup>123</sup>I-MIBG')


def names(p, short=False):
    english = 'en' in p['paper_title']
    equal = ED['equal'].get(p.get('doi'), [])
    if equal and p['authors'][:len(equal)] != equal:
        raise ValueError(f"Check equal authors for {p['doi']}")
    result = []
    for raw in p['authors']:
        for name in re.split('[,、，]', raw) if not english else [raw]:
            name = 'Penny Rapaport' if name.strip() == 'Penny Rapapor' else name.strip()
            if english:
                parts = name.split()
                initials = ['-'.join(x[0] for x in re.split('[-‐]', v) if x) for v in parts[:-1]]
                display = ' '.join(initials + parts[-1:])
            else:
                display = ''.join(name.split()).replace('宮崎友希', '宮﨑友希')
                if p['id'] == '50070845':
                    display = display.replace('鍵本英輝', '鐘本英輝')
            me = name == 'Yuki Miyazaki' or display == '宮﨑友希'
            text = escape(display)
            if me:
                text = '<strong>' + text + '</strong>'
            if name in equal and not short:
                text += '†'
            result.append(text)
    if short and len(result) > 4:
        # Always show the owner, without reordering any coauthors.
        last = next((i + 1 for i, name in enumerate(result) if '<strong>' in name), 0)
        stop = max(3, last)
        if stop < len(result):
            return ', '.join(result[:stop]) + ' et al.'
    return (', ' if english else '、').join(result)


def journal(p):
    v = p['publication_name']
    return escape(v.get('en') or v['ja'], quote=False)


def citation(p):
    info = ED['citation'].get(p.get('doi'), {})
    volume = p.get('volume') or info.get('volume', '')
    issue = p.get('number') or info.get('number', '')
    pages = p.get('starting_page') or info.get('pages', '')
    if issue.startswith('e') and issue[1:].isdigit() and not pages:
        pages, issue = issue, ''
    if issue:
        volume += '(' + issue + ')'
    end = p.get('ending_page')
    if end and end != pages:
        pages += ('-' if p['id'] == '52795803' else '–') + end
    ref = (' ' + volume if volume else '') + ((': ' if volume else ' · ') + pages if pages else '')
    out = journal(p) + escape(ref) + ' · ' + date_text(info.get('print', p['publication_date']))
    if 'online' in info:
        out += ' · ' + bi('Online ', 'オンライン公開 ') + date_text(info['online'])
    return out


def paper_links(p, misc=False):
    items = []
    doi = p.get('doi')
    if doi:
        items.append(link('https://doi.org/' + doi, 'DOI'))
    pmid = p.get('pubmed_id') or ED['pubmed'].get(doi)
    if pmid:
        items.append(link(f'https://pubmed.ncbi.nlm.nih.gov/{pmid}/', 'PubMed'))
    # Link only verified open full texts. Publisher PDF links in exports can require a subscription.
    pmc = ED['pmc_pdf'].get(doi)
    if pmc:
        items.append(link(f'https://pmc-oa-opendata.s3.amazonaws.com/{pmc}/{pmc}.pdf', 'PDF'))
    code = p.get('code') or ED['code'].get(doi)
    if code:
        items.append(link(code, 'Code'))
    if misc or not items:
        items.append(link(RESEARCHMAP + ('misc/' if misc else 'published_papers/') + p['id'], 'researchmap'))
    return links(items)


def contribution(p):
    doi = p.get('doi', '')
    roles = p.get('published_paper_owner_roles', [])
    notes = []
    if doi in ED['equal']:
        notes.append(bi('Co-first author', '共同筆頭著者'))
    elif 'lead' in roles:
        notes.append(bi('First author', '筆頭著者'))
    if 'corresponding' in roles:
        notes.append(bi('Corresponding author', '責任著者'))
    if doi.startswith('10.2139/ssrn.'):
        notes.append(bi('Preprint', 'プレプリント'))
    return ' · '.join(notes)


def bibliography(rows, misc=False):
    by_year = defaultdict(list)
    for p in rows:
        doi = p.get('doi', '')
        roles = p.get('published_paper_owner_roles', [])
        first = 'lead' in roles or doi in ED['equal']
        role = contribution(p)
        note = f'<p class="byline">{role}</p>' if role else ''
        attr = ' data-first' if first else ''
        lang = 'en' if 'en' in p['paper_title'] else 'ja'
        url = 'https://doi.org/' + doi if doi else RESEARCHMAP + ('misc/' if misc else 'published_papers/') + p['id']
        by_year[p['publication_date'][:4]].append(f'''<li class="entry" data-rm-id="{p['id']}"{attr}>
<h4 lang="{lang}"><a href="{escape(safe_url(url))}">{title(p)}</a></h4>
<p class="venue">{citation(p)}</p>
<p class="authors" lang="{lang}">{names(p)}</p>
{note}{paper_links(p, misc)}
</li>''')
    return '\n'.join(f'<div class="group"><h3>{escape(year)}</h3><ol>' + '\n'.join(items) + '</ol></div>'
                     for year, items in by_year.items())


def selections(rows):
    by_doi = {p['doi']: p for p in rows if p.get('doi')}
    selected = json.loads((SRC / 'selected.json').read_text(encoding='utf-8'))
    topics = [pick['topic'] for pick in selected if pick.get('topic')]
    if not 3 <= len(selected) <= 5 or sorted(topics) != ['ai', 'eeg', 'epidemiology']:
        raise ValueError('Select 3–5 papers with one topic each for eeg, epidemiology and ai.')
    blocks, targets = [], {}
    for pick in selected:
        doi = pick['doi']
        if doi not in by_doi:
            raise ValueError(f'{doi} not found. Check the export or edit selected.json.')
        p = by_doi[doi]
        anchor = 'selected-' + p['id']
        if pick.get('topic'):
            label = bi(*pick.get('link', ['Related paper', '関連論文']))
            targets['paper-' + pick['topic']] = f'<a href="#{anchor}">{label} <span aria-hidden="true">↓</span></a>'
        year = p['publication_date'][:4]
        online = ED['citation'].get(doi, {}).get('online')
        if online and online[:4] != year:
            year = bi('Online ' + online[:4], online[:4] + '年オンライン公開')
        role = contribution(p)
        credit = f' <span class="byline">{role}</span>' if role else ''
        lang = 'en' if 'en' in p['paper_title'] else 'ja'
        blocks.append(f'''<article class="feature" id="{anchor}" tabindex="-1">
<p class="journal">{journal(p)} <span class="year">{year}</span></p>
<div><h3 lang="{lang}"><a href="https://doi.org/{escape(doi)}">{title(p)}</a></h3>
<p class="authors"><span lang="{lang}">{names(p, short=True)}</span>{credit}</p>
<p class="synopsis">{bi(pick['en'], pick['ja'])}</p>
{paper_links(p)}</div>
</article>''')
    if len({a['doi'] for a in selected}) != len(selected):
        raise ValueError('Duplicate DOI in selected.json')
    return {'selected': '\n'.join(blocks), **targets}


def line(record, heading, details='', refs=(), label='', current=False):
    start = record.get('publication_date') or record.get('from_date') or record.get('from_event_date', '')
    end = record.get('to_date') or record.get('to_event_date')
    period = date_text(start)
    if end and end != start:
        period += ' – ' + date_text(end)
    if label:
        period += f'<small>{label}</small>'
    if details:
        details = f'<p class="detail">{details}</p>'
    cls = 'line current' if current else 'line'
    return f'''<div class="{cls}" data-rm-id="{record['id']}">
<div class="date">{period}</div>
<div><h4>{heading}</h4>{details}{links(refs)}</div>
</div>'''


def fields(record, *keys):
    return ' · '.join(localized(record[k]) for k in keys if record.get(k))


def career(rows):
    positions, credentials = [], []
    for r in rows:
        if not r.get('from_date'):
            credentials.append(line(r, localized(r['affiliation'])))
            continue
        job = dict(r['job'])
        if job.get('en') == 'visiting academic staff':
            job['en'] = 'Visiting Academic Staff'
        heading = localized(r['job_title'] if 'job_title' in r else job)
        detail = fields(r, 'affiliation', 'section')
        if r['affiliation'].get('ja') == '大阪大学' and r.get('section', {}).get('ja') == '医学部附属病院':
            detail = bi('Osaka University Hospital', '大阪大学医学部附属病院')
        if r.get('job_title'):
            detail += ' · ' + localized(job)
        positions.append(line(r, heading, detail, current=r.get('to_date') == '9999'))
    return ''.join(positions), ''.join(credentials)


def study(r):
    heading = localized(r['affiliation'])
    if r['id'] in ED['education']:
        heading += ' · ' + bi(*ED['education'][r['id']])
    return line(r, heading, fields(r, 'department', 'course'))


def presentation(r):
    refs = []
    if r.get('url'):
        refs.append(link(r['url'], 'Event', '開催情報'))
    if r.get('pdf'):
        refs.append(link(r['pdf'], 'Speaker profiles (PDF)', '登壇者紹介（PDF）'))
    if r['id'] in ED['abstracts']:
        refs.append(link('https://doi.org/' + ED['abstracts'][r['id']], 'Abstract', '抄録'))
    if not refs:
        refs.append(link(RESEARCHMAP + 'presentations/' + r['id'], 'researchmap'))
    venue = fields(r, 'event', 'promoter', 'location')
    country = {'GBR': ('UK','英国'), 'JPN': ('Japan','日本'), 'CAN': ('Canada','カナダ')}.get(r.get('address_country'))
    if country:
        venue += ', ' + bi(*country)
    label = bi('Invited', '招待講演') if r.get('invited') else ''
    if r.get('presentation_type') == 'poster_presentation':
        label = bi('Poster', 'ポスター発表')
    return line(r, localized(r['presentation_title']), venue, refs, label)


def grant(r):
    roles = {'principal_investigator': ('Principal investigator', '研究代表者'),
             'co_investigator': ('Co-investigator', '研究分担者')}
    role = roles.get(r.get('research_project_owner_role'))
    funder = fields(r, 'offer_organization', 'system_name', 'category')
    refs = []
    if 'amount' in r:
        cost = f"{r['amount']:,}"
        funder += '<br>' + bi(f'Total award JPY {cost} (including indirect costs)', f'総額{cost}円（間接経費を含む）')
    if 'kaken' in r:
        refs.append(link(r['kaken'], 'KAKENHI ' + r['grant_number']))
    elif 'grant_number' in r:
        funder += ' · ' + escape(r['grant_number'])
    if 'rm:misc' in r:
        refs.append(link(r['rm:misc'], 'Related abstract', '関連抄録'))
    if 'rm:published_papers' in r:
        refs.append(link(r['rm:published_papers'], 'Related paper', '関連論文'))
    return line(r, localized(r['research_project_title']), funder, refs, bi(*role) if role else '')


def media(r):
    refs = [link(r['url'], 'Article','記事')] if 'url' in r else []
    outlet = fields(r, 'publisher', 'event')
    medium = {'internet': ('Web','ウェブ'), 'paper': ('Press','新聞・雑誌'), 'media_report': ('TV','テレビ')}.get(r.get('media_coverage_type'))
    if medium:
        outlet += ' · ' + bi(*medium)
    return line(r, localized(r['media_coverage_title']), outlet, refs)


def build(data):
    groups = defaultdict(list, data['records'])
    papers = groups['published_papers']
    misc = groups['misc']
    jobs, credentials = career(groups['research_experience'])
    credentials += ''.join(line(r, localized(r['other_title'])) for r in groups['others'])
    teaching = ''.join(line({'to_date': ED['teaching_end'].get(r['id']), **r},
                            fields(r, 'subject_name', 'institution_name'), fields(r, 'description'))
                       for r in groups['teaching_experience'])
    service = ''.join(line(r, fields(r, 'social_contribution_title')) for r in groups['social_contribution'])
    updated = date.fromisoformat(data['updated'])
    corrections = sum(title(p).startswith('Author Correction:') for p in papers)
    peer = sum(bool(p.get('referee')) and not title(p).startswith('Author Correction:') for p in papers)
    preprints = sum(p.get('doi', '').startswith('10.2139/ssrn.') for p in papers)
    counts = [(peer, 'peer-reviewed article', '査読付き論文'), (corrections, 'author correction', '訂正記事'), (preprints, 'preprint', 'プレプリント')]
    note = bi(', '.join(f'{n} {en}' + ('s' if n != 1 else '') for n, en, ja in counts if n) + '.',
              '、'.join(f'{ja}{n}件' for n, en, ja in counts if n) + '。')
    values = {
        'styles': (SRC / 'site.css').read_text(encoding='utf-8').strip(),
        'script': (SRC / 'site.js').read_text(encoding='utf-8').strip(),
        'wave': figures.wave(), 'eeg': figures.eeg(), 'ai': figures.ai(), 'epidemiology': figures.epidemiology(),
        'papers': bibliography(papers), 'paper-count': str(len(papers)), 'paper-note': note,
        'misc': bibliography(misc, misc=True), 'misc-count': str(len(misc)),
        'talks': ''.join(map(presentation, groups['presentations'])),
        'grants': ''.join(map(grant, groups['research_projects'])),
        'career': jobs, 'education': ''.join(map(study, groups['education'])), 'credentials': credentials,
        'service': teaching + service, 'media': ''.join(map(media, groups['media_coverage'])),
        'year': str(updated.year),
        'updated': bi(f'Last updated: {updated:%B %Y}', f'最終更新：{updated.year}年{updated.month}月'),
        **selections(papers),
    }
    template = (SRC / 'site.html').read_text(encoding='utf-8')
    def fill(match):
        key = match[1]
        return bi(*key.split('|', 1)) if '|' in key else values[key]
    page = re.sub(r'\{\{([^{}]+)\}\}', fill, template)
    ids = re.findall('data-rm-id="([^"]+)"', page)
    expected = [PROFILE] + [r['id'] for rows in groups.values() for r in rows]
    if sorted(ids) != sorted(expected) or len(set(ids)) != len(ids):
        raise ValueError('Public record IDs and rendered entries do not match')
    return page


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('export', type=Path, nargs='?', help='researchmap JSONL, kept outside the repository')
    parser.add_argument('--date', type=date.fromisoformat, help='override the update date (YYYY-MM-DD)')
    args = parser.parse_args()
    data = snapshot(args.export) if args.export else json.loads(DATA.read_text(encoding='utf-8'))
    if args.date:
        data['updated'] = args.date.isoformat()
    page = build(data)
    if args.export or args.date:
        DATA.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    PAGE.write_text(page, encoding='utf-8')
    print(f"Wrote {PAGE.name}, {page.count('data-rm-id=')} public records.")
