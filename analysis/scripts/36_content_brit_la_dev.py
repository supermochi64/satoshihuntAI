"""Content screen: authors who, in their OWN text (quotes removed), say they are British/UK and live/work in LA/SoCal
and do software work.  Per author accumulate three indicator sets over all posts (2000-2010):
  BRIT: 'I am british', 'UK citizen', 'british citizen', 'from the UK', 'from England', 'UK passport', 'my british', 'brit here' ...
  LA:   Los Angeles, L.A., San Fernando, Van Nuys, Burbank, Glendale, Pasadena, Santa Monica, Sherman Oaks, Encino, Torrance,
        Long Beach, Orange County, Irvine, Thousand Oaks, Valencia, Santa Clarita, Ventura, Culver City, Hollywood, SoCal ...
  DEV:  software engineer/developer, programmer, C++, Visual C++, MFC, Windows programming, coder, developer
Memory-safe per-file pickles; prints authors hitting all three sets (with snippets) and writes JSON."""
import gzip, json, os, pickle, re, sys, email
from concurrent.futures import ProcessPoolExecutor, as_completed
from email.utils import parseaddr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TMP = ROOT / "analysis/cache/content_pkl"; TMP.mkdir(parents=True, exist_ok=True)
BRIT = re.compile(r"\b(i'?m|i am|we'?re|we are|as a|being)\s+(a\s+)?(british|english|scottish|welsh|brit|uk citizen|british citizen)\b|\b(uk|british) (citizen|passport|national|subject)s?\b|\bfrom (the uk|england|scotland|wales|britain|london|manchester|birmingham)\b|\bback (home )?in (the uk|england|blighty)\b", re.I)
LA = re.compile(r"\b(los angeles|l\.a\.|san fernando|van nuys|burbank|glendale|pasadena|santa monica|sherman oaks|encino|torrance|long beach|orange county|irvine|thousand oaks|valencia|santa clarita|ventura|culver city|hollywood|socal|southern california|woodland hills|northridge|redondo|manhattan beach|westwood|malibu|calabasas|studio city)\b", re.I)
DEV = re.compile(r"\b(software (engineer|developer|development|company|consultant)|programmer|c\+\+|visual c|mfc|win32|windows programming|coder|i (write|develop) software|developer)\b", re.I)


def own_text(m):
    p = m if not m.is_multipart() else next((x for x in m.walk() if x.get_content_type() == "text/plain"), None)
    if p is None: return ""
    raw = p.get_payload(decode=True) or b""
    try: t = raw.decode(p.get_content_charset() or "latin-1", "replace")
    except (LookupError, TypeError): t = raw.decode("latin-1", "replace")
    return "\n".join(l for l in t.splitlines() if not l.lstrip().startswith(">") and not re.search(r"(wrote|writes):\s*$", l))


def scan(path):
    acc = {}; cur = []
    def flush(lines):
        if not lines: return
        m = email.message_from_bytes(b"".join(lines))
        a = (parseaddr(m.get("From", ""))[1] or "").lower()
        if not a: return
        d = str(m.get("Date") or "")
        y = re.search(r"\b(19|20)\d\d\b", d)
        if not y or not 2000 <= int(y.group()) <= 2010: return
        t = own_text(m)
        e = acc.setdefault(a, {"name": m.get("From", "")[:60], "n": 0, "words": 0, "brit": [], "la": [], "dev": [], "groups": set(), "dates": set()})
        e["n"] += 1; e["words"] += len(t.split()); e["groups"].add(Path(path).name.split(".20")[0]); e["dates"].add(y.group())
        for k, rx in (("brit", BRIT), ("la", LA), ("dev", DEV)):
            if len(e[k]) < 4:
                mm = rx.search(t)
                if mm: e[k].append(t[max(0, mm.start() - 90): mm.end() + 90].replace("\n", " "))
    try:
        with gzip.open(path, "rb") as fh:
            for line in fh:
                if line.startswith(b"From ") and cur: flush(cur); cur = []
                cur.append(line)
            flush(cur)
    except (OSError, EOFError): pass
    acc = {a: e for a, e in acc.items() if e["brit"] or e["la"]}
    out = TMP / (Path(path).name + ".pkl")
    with open(out, "wb") as f: pickle.dump(acc, f)
    return str(out)


if __name__ == "__main__":
    tot = {}
    with ProcessPoolExecutor(4, max_tasks_per_child=8) as ex:
        for fu in as_completed([ex.submit(scan, p) for p in sys.argv[1:]]):
            pp = fu.result(); acc = pickle.load(open(pp, "rb")); os.remove(pp)
            for a, e in acc.items():
                t = tot.get(a)
                if t is None: tot[a] = e; continue
                t["n"] += e["n"]; t["words"] += e["words"]; t["groups"] |= e["groups"]; t["dates"] |= e["dates"]
                for k in ("brit", "la", "dev"): t[k] = (t[k] + e[k])[:4]
    hits = [dict(a=a, **{k: (sorted(v) if isinstance(v, set) else v) for k, v in e.items()}) for a, e in tot.items() if e["brit"] and e["la"] and e["dev"]]
    hits.sort(key=lambda h: -h["words"])
    out = ROOT / "analysis/results/usenet" / (os.environ.get("OUT", "content_brit_la_dev") + ".json")
    json.dump(hits, open(out, "w"), indent=1)
    print("authors with BRIT & LA & DEV:", len(hits), " (brit&la:", sum(1 for e in tot.values() if e["brit"] and e["la"]), ")")
    for h in hits[:60]:
        print(f"\n## {h['a']} | {h['name']} | posts={h['n']} words={h['words']} years={h['dates']} groups={h['groups'][:4]}")
        print("   BRIT:", h["brit"][0][:200]); print("   LA:  ", h["la"][0][:200]); print("   DEV: ", h["dev"][0][:200])
