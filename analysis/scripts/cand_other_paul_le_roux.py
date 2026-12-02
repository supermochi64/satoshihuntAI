"""Paul Le Roux corpus.
Sources (all under corpus/candidates/paul_le_roux/raw/):
  e4m_github/  E4M 2.00 / 2.01 source zips (github.com/SophiaAtkinson/E4M mirror of the original e4m.net downloads)
     - doc/manual.html (user manual), readme.txt (developer guide), readme.html (release readme)  -> genre doc
     - comments from source files carrying 'Copyright (C) 1998-99 Paul Le Roux' only (third-party crypto
       code by Eric Young etc. excluded)                                                      -> genre code_comment
  e4m_net/     Wayback captures (<=2003) of www.e4m.net pages (faq, news, policy, contact, ...)  -> genre doc
  usenet/      Giganews Usenet archive on archive.org (usenet-alt.security): posts From 'Paul Le Roux'
               in alt.security.scramdisk (2003-2004)                                           -> genre email (usenet)
2.00 files are only used where they add text absent from 2.01 (exact-duplicate docs are dropped).
"""
import sys, re, gzip, mailbox, email, email.policy
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import *

SLUG = 'paul_le_roux'
R = CAND / SLUG / 'raw'
recs = []

# ---------- E4M docs
def add_html_doc(path, id_, title, date, url):
    h = path.read_bytes().decode('latin-1')
    t = html_to_text(h)
    recs.append(make_rec(SLUG, id_, title, date, None, 'doc', url, t))

E201 = R / 'e4m_github' / 'x201' / 'e4m201'
E200 = R / 'e4m_github' / 'x200'
GH = 'https://github.com/SophiaAtkinson/E4M'
add_html_doc(E201 / 'doc' / 'manual.html', 'e4m201:manual', 'E4M 2.01 user manual', '1999-09-19', GH + ' (E4M201s.zip doc/manual.html)')
add_html_doc(E201 / 'readme.html', 'e4m201:readme', 'E4M 2.01 readme', '1999-09-19', GH + ' (E4M201s.zip readme.html)')
t = (E201 / 'readme.txt').read_bytes().decode('latin-1')
recs.append(make_rec(SLUG, 'e4m201:devguide', 'How to build Encryption for the Masses: A Developers Guide', '1999-09-19',
                     None, 'doc', GH + ' (E4M201s.zip readme.txt)', t.strip()))

# ---------- E4M source comments (Le Roux-copyright files only)
CMT = re.compile(r'/\*(.*?)\*/|//([^\n]*)', re.S)
STR = re.compile(r'"((?:[^"\\\n]|\\.)*)"')
for f in sorted(E201.rglob('*')):
    if f.suffix.lower() not in ('.c', '.h'):
        continue
    src = f.read_bytes().decode('latin-1')
    if 'le roux' not in src.lower():
        continue
    parts = []
    for m in CMT.finditer(src):
        c = m.group(1) if m.group(1) is not None else m.group(2)
        if re.search(r'Copyright \(C\)|license\.txt|paulca@', c):
            continue
        c = re.sub(r'^\s*\*+ ?', '', c, flags=re.M).strip()
        if nwords(c) >= 2:
            parts.append(re.sub(r'[ \t]*\n[ \t]*', ' ', c))  # join lines, keep intra-line spacing
    if parts:
        rel = f.relative_to(E201).as_posix()
        recs.append(make_rec(SLUG, 'e4m201:src:' + rel, 'comments in ' + rel, '1999-09-19', None,
                             'code_comment', GH + ' (E4M201s.zip ' + rel + ')', '\n'.join(parts)))

# ---------- user-facing message strings from resource scripts (Le Roux-written UI text)
ui = []
for f in sorted(E201.rglob('*.rc')):
    s = f.read_bytes().decode('latin-1')
    for m in STR.finditer(s):
        x = m.group(1).replace('\\n', ' ').replace('\\"', '"')
        if nwords(x) >= 5 and not re.search(r'\.(h|ico|bmp)$|MS Sans|Copyright|\\\\', x):
            ui.append(x)
if ui:
    recs.append(make_rec(SLUG, 'e4m201:ui_strings', 'E4M 2.01 dialog/message strings (.rc)', '1999-09-19', None,
                         'doc', GH + ' (E4M201s.zip *.rc)', '\n'.join(dict.fromkeys(ui))))

# ---------- e4m.net website (Wayback)
for f in sorted((R / 'e4m_net').glob('*.html')):
    page, ts = f.stem.split('_')
    if page in ('main', 'download'):
        continue
    h = f.read_bytes().decode('latin-1')
    t = html_to_text(h)
    d = f'{ts[:4]}-{ts[4:6]}-{ts[6:8]}'
    r = make_rec(SLUG, 'e4m.net:' + page, 'www.e4m.net ' + page + '.html', None, None, 'doc',
                 f'https://web.archive.org/web/{ts}/http://www.e4m.net/{page}.html', t)
    r['archive_capture'] = ts
    recs.append(r)

# ---------- Usenet (Giganews archive) -- From: must name Paul Le Roux
for mb in sorted((R / 'usenet').glob('*.mbox.gz')):
    raw = gzip.open(mb).read()
    for chunk in re.split(rb'\n(?=From nobody )', raw):
        if b'Le Roux' not in chunk[:3000] and b'leroux' not in chunk[:3000].lower():
            continue
        msg = email.message_from_bytes(chunk.split(b'\n', 1)[1], policy=email.policy.compat32)
        frm = str(msg.get('From', ''))
        if not re.search(r'Paul Le ?Roux|pleroux', frm, re.I):
            continue
        body = msg.get_payload(decode=True) or b''
        if isinstance(msg.get_payload(), list):
            body = msg.get_payload()[0].get_payload(decode=True) or b''
        txt = clean_email_body(body.decode('latin-1'))
        date, dtu = parse_mail_date(msg.get('Date'))
        mid = str(msg.get('Message-ID', '')).strip()
        r = make_rec(SLUG, 'usenet:' + mid, str(msg.get('Subject', '')), date, dtu, 'email',
                     'https://archive.org/details/usenet-alt.security (' + mb.name + ') ' + mid, txt)
        r['from'] = frm
        r['newsgroups'] = str(msg.get('Newsgroups', ''))
        recs.append(r)

n = write_docs(SLUG, recs)
print('wrote', n, summarize(SLUG))
