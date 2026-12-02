"""Scrape seclists.org mailing-list archives (MHonArc) for posts by given authors.
Used for dave_kleiman and craig_wright (SecurityFocus Security Basics etc.).

Usage: python -I cand_other_seclists.py index <list> <y0> <y1>      # fetch month indexes
       python -I cand_other_seclists.py fetch <slug> <list> <regex>  # fetch matching messages
       -> raw/seclists/<list>/<yyyy>_<Mon>_<n>.html  ; parsing is done by parse_seclists() (imported)
"""
import sys, re, json, html as H
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import *

IDX = CAND / '_shared_raw' / 'seclists_index'
MONS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


def index(lst, y0, y1):
    for y in range(int(y0), int(y1) + 1):
        for m in MONS:
            try:
                fetch(f'https://seclists.org/{lst}/{y}/{m}/index.html', IDX / lst / f'{y}_{m}.html', delay=2.0)
            except Throttled as e:
                print('THROTTLED', e); return
        print(lst, y, flush=True)


ITEM = re.compile(r'<a name="(\d+)" href="\d+">(.*?)</a>\s*<em>(.*?) \((\w{3} \d+)\)</em>', re.S)


def matches(lst, rx):
    out = []
    for f in sorted((IDX / lst).glob('*.html')):
        if f.stat().st_size == 0:
            continue
        y, m = f.stem.split('_')
        for n, subj, who, d in ITEM.findall(f.read_text('utf-8', 'replace')):
            if re.search(rx, H.unescape(who), re.I):
                out.append((y, m, n, H.unescape(subj), H.unescape(who)))
    return out


def fetch_msgs(slug, lst, rx):
    ms = matches(lst, rx)
    print(len(ms), 'matching index entries', flush=True)
    d = raw_dir(slug, f'seclists/{lst}')
    for i, (y, m, n, subj, who) in enumerate(ms):
        try:
            fetch(f'https://seclists.org/{lst}/{y}/{m}/{n}', d / f'{y}_{m}_{n}.html', delay=2.0)
        except Throttled as e:
            print('THROTTLED', e); return
        if i % 100 == 0:
            print(i, y, m, n, who, flush=True)


SIGNOFF = re.compile(r'^\s*(Respectfully|Regards|Best regards|Kind regards|Cheers|Thanks|Thank you|Sincerely|'
                     r'Dave Kleiman|Dave|Craig|Craig Wright|Craig S\.? Wright|Dr\.? Craig)\b.{0,40}$', re.I)


def strip_signoff(t, max_tail=120):
    """Cut a trailing sign-off + signature block (only if what follows the sign-off line is short)."""
    lines = t.split('\n')
    for i in range(len(lines) - 1, max(-1, len(lines) - 40), -1):
        if SIGNOFF.match(lines[i]) and nwords('\n'.join(lines[i + 1:])) <= max_tail:
            if nwords('\n'.join(lines[:i])) > 0:
                cut = i
                # keep scanning upward for an earlier sign-off inside the same tail
                for j in range(i - 1, max(-1, i - 6), -1):
                    if SIGNOFF.match(lines[j]):
                        cut = j
                return '\n'.join(lines[:cut]).strip()
    return t


def parse_seclists(slug, lst, from_rx, extra_stop=()):
    """Parse fetched message pages; keep those whose From matches from_rx. Returns records."""
    recs = []
    d = CAND / slug / 'raw' / 'seclists' / lst
    if not d.exists():
        return recs
    for f in sorted(d.glob('*.html')):
        s = f.read_text('utf-8', 'replace')
        head = re.search(r'<!--X-Head-of-Message-->(.*?)<!--X-Head-of-Message-End-->', s, re.S)
        body = re.search(r'<!--X-Body-of-Message-->(.*?)<!--X-Body-of-Message-End-->', s, re.S)
        if not head or not body:
            continue
        hd = H.unescape(re.sub(r'<[^>]+>', '', head.group(1)))
        frm = re.search(r'From:\s*(.*)', hd)
        dat = re.search(r'Date:\s*(.*)', hd)
        frm = frm.group(1).strip() if frm else ''
        if not re.search(from_rx, frm, re.I):
            continue
        subj = re.search(r'<title>(.*?)</title>', s, re.S)
        subj = H.unescape(subj.group(1)).split(': ', 1)[-1].strip() if subj else ''
        raw = body.group(1)
        raw = re.sub(r'<a [^>]*>(.*?)</a>', r'\1', raw, flags=re.S)
        txt = H.unescape(re.sub(r'<[^>]+>', '', raw))
        date, dtu = parse_mail_date(dat.group(1) if dat else None)
        # Outlook-style top-posting: everything after the original-message header is quoted text
        txt = re.split(r'(?im)^\s*-+ ?Original Message ?-+\s*$|^\s*From: .*\n\s*(?:Sent|Date): ', txt)[0]
        clean = clean_email_body(txt, extra_stop=extra_stop)
        clean = strip_signoff(clean)
        y, m, n = f.stem.split('_')
        r = make_rec(slug, f'seclists:{lst}:{y}{m}:{n}', subj, date, dtu, 'email',
                     f'https://seclists.org/{lst}/{y}/{m}/{n}', clean)
        r['from'] = frm
        r['list'] = lst
        recs.append(r)
    return recs


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'index':
        index(a[1], a[2], a[3])
    elif a[0] == 'fetch':
        fetch_msgs(a[1], a[2], a[3])
    elif a[0] == 'list':
        for x in matches(a[1], a[2]):
            print(*x, sep='\t')
