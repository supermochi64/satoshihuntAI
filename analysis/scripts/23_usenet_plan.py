"""Build a download plan: for every newsgroup in selected archive.org Giganews items, keep the LARGEST snapshot
(.mbox.gz) only; filter groups by relevance patterns; report total size.  Output: corpus/usenet/plan.tsv"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
META = ROOT / "corpus/usenet/meta"
INCLUDE = {
    "usenet-microsoft.public": r"microsoft\.public\.(vc|win32\.programmer|platformsdk|dotnet\.(languages\.vc|security|framework\.interop|framework\.sdk)|security|cryptography|crypto|win2000\.security|windowsxp\.security|inetsdk|vstudio|vb\.winapi|winsock|msdn|sdk|windbg|development|kernel|ddk|devices|windowsce\.(embedded|platbuilder|app)|internet|mfc|atl|stl|wince|windows\.server\.security|outlook\.program|data\.oledb|sqlserver\.programming|excel\.programming|word\.vba|access\.(modulesdaovba|formscoding))",
    "usenet-comp.lang": r"comp\.lang\.(c\+\+|c\b|c\.moderated|c\+\+\.moderated|java\.(programmer|security)|python|perl\.misc|functional|misc|asm)",
    "usenet-comp.os": r"comp\.os\.ms-windows\.(programmer|apps|misc|nt|networking|win95|setup)",
    "usenet-comp.security": r"comp\.security",
    "usenet-comp.games": r"comp\.games\.development",
    "usenet-rec.gambling": r"rec\.gambling",
    "usenet-alt.privacy": r"alt\.privacy",
    "usenet-comp.programming": r"comp\.programming",
    "usenet-alt.security": r"alt\.security",
    "usenet-alt.cypherpunks": r".",
}
best = {}
for item, pat in INCLUDE.items():
    p = META / f"{item}.json"
    if not p.exists():
        continue
    d = json.load(open(p))
    for f in d.get("files", []):
        n = f["name"]
        if not n.endswith(".mbox.gz"):
            continue
        m = re.match(r"(.+?)\.(\d{8})\.mbox\.gz$", n)
        if not m:
            continue
        g = m.group(1)
        if not re.match(pat, g):
            continue
        size = int(f.get("size", 0))
        if g not in best or size > best[g][2]:
            best[g] = (item, n, size)
have = {p.name for p in (ROOT / "corpus/usenet/raw").glob("*.mbox.gz")}
rows = sorted(best.items(), key=lambda kv: -kv[1][2])
tot = sum(v[2] for _, v in rows); todo = [(g, v) for g, v in rows if v[1] not in have]
with open(ROOT / "corpus/usenet/plan.tsv", "w") as f:
    for g, (item, n, size) in todo:
        f.write(f"{item}\t{n}\t{size}\n")
print(f"groups: {len(rows)}  total {tot/1e9:.1f} GB; to download: {len(todo)} files, {sum(v[2] for _, v in todo)/1e9:.1f} GB")
for g, (item, n, size) in rows[:25]:
    print(f"  {size/1e6:8.0f} MB  {n}")
