"""Planet Source Code C/C++ CD volumes (2002C, C_Volume2, C_Volume3; archive.org PSC-JUMBO_RESOURCE_CDS, Codex download 13 Nov 2026).
Each Data/Zips/*.psc is a zip of one submission (2002-2005, mostly Windows C/C++).  Runs on the box.
Per submission: Bitcoin-0.1 code fingerprints (same regexes as script 42) + British/American spelling in comments.
Usage: 55_psc_iso_scan.py <iso>...   Output analysis/results/code/psc_iso_scan.json"""
import io, json, re, subprocess, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FP = {"fX_bool": r"\bbool\s+f[A-Z]\w*", "vch": r"\bvch[A-Z]\w*", "CRITICAL_BLOCK": r"\bCRITICAL_BLOCK\s*\(", "loop_macro": r"#define\s+loop\b",
      "define2sp": r"^#define  \S", "IMPLEMENT_SERIALIZE": r"IMPLEMENT_SERIALIZE", "foreach": r"\bforeach\s*\(", "n_int": r"\bint\s+n[A-Z]\w*",
      "str_string": r"\bstring\s+str[A-Z]\w*", "map_": r"\bmap<[^>]+>\s+map[A-Z]\w*", "v_vector": r"\bvector<[^>]+>\s+v[A-Z]\w*",
      "p_ptr": r"\b\w+\*\s*p[A-Z]\w*", "psz": r"\bpsz[A-Z]\w*", "CWnd": r"\bCWnd\b", "wx": r"\bwx[A-Z]\w+",
      "uint256": r"\buint256\b", "CDataStream": r"\bCDataStream\b", "printf_debug": r"\bprintf\(\"[A-Z]\w+\(\)"}
CORE = ("fX_bool", "vch", "CRITICAL_BLOCK", "loop_macro", "define2sp", "IMPLEMENT_SERIALIZE", "str_string", "map_", "v_vector")
BRIT = re.compile(r"\b(colour|behaviour|favour|honour|initialis|serialis|optimis|recognis|organis|realis|analys|centre|licence|cancelled|travelled)\w*", re.I)
AMER = re.compile(r"\b(color|behavior|favor|honor|initializ|serializ|optimiz|recogniz|organiz|realiz|analyz|center|license|canceled|traveled)\w*", re.I)
CMT = re.compile(r"//[^\n]*|/\*.*?\*/", re.S)


def scan(args):
    name, data = args
    a = {k: 0 for k in FP}; a.update(lines=0, files=0, brit=0, amer=0)
    if data[:4] == bytes(x ^ 0xFF for x in b"PK\x03\x04"): data = bytes(b ^ 0xFF for b in data)   # inverted-byte .psc
    try: z = zipfile.ZipFile(io.BytesIO(data))
    except Exception: return None
    for i in z.infolist():
        if Path(i.filename).suffix.lower() not in (".cpp", ".h", ".c", ".hpp", ".cc", ".cxx") or i.file_size > 3_000_000: continue
        try: t = z.read(i).decode("latin-1")
        except Exception: continue
        a["files"] += 1; a["lines"] += t.count("\n")
        for k, rx in FP.items(): a[k] += len(re.findall(rx, t, re.M))
        c = " ".join(CMT.findall(t)); a["brit"] += len(BRIT.findall(c)); a["amer"] += len(AMER.findall(c))
    if not a["files"]: return None
    a["score"] = sum(bool(a[k]) for k in CORE); a["name"] = name
    return a


def items(isos):
    for iso in isos:
        names = [n for n in subprocess.run(["bsdtar", "-tf", iso], capture_output=True, text=True).stdout.split("\n") if n.lower().endswith(".psc")]
        for n in names:
            yield f"{Path(iso).stem}/{Path(n).name}", subprocess.run(["bsdtar", "-xOf", iso, n], capture_output=True).stdout


if __name__ == "__main__":
    with ProcessPoolExecutor(8) as ex: rows = [r for r in ex.map(scan, items(sys.argv[1:]), chunksize=8) if r]
    rows.sort(key=lambda r: (-r["score"], -r["fX_bool"]))
    (ROOT / "analysis/results/code").mkdir(parents=True, exist_ok=True)
    json.dump(rows, open(ROOT / "analysis/results/code/psc_iso_scan.json", "w"), indent=1)
    print("submissions with C/C++:", len(rows), "lines:", sum(r["lines"] for r in rows))
    from collections import Counter
    print("score dist:", sorted(Counter(r["score"] for r in rows).items()))
    for r in rows[:20]: print({k: v for k, v in r.items() if v})
