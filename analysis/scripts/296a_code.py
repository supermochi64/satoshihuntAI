"""Top-20 deep dive v86, group A (30 Nov 2026), step 4: the upgraded whole-program code metric (263, chosen linear configuration, as 286) for the code
tied to group-A leads.  263 and 286 are imported / copied, never edited.
  L-136  the account names its own hobby OS in its posts ("my os", with the system-call names it quotes; site in A.private.md) -> the project's GPL source release of
         3 Jan 2004 (public downloads page, fetched once with the project User-Agent), C files only; third-party files (gzip, glibc strerror, the 486
         disassembler with pre-1997 copyrights) dropped.  Self-link = the account's own description of its code; no identity work.
  L-564  earlier caches u9_code / u9_myjis / u9_mysc / u9_mytinfo (17 Nov) are re-queried in the same run for a common table.
  L-591, L-349, L-686  no whole program held (L-686: 78 code-like lines of posted fragments in 1994; L-349: earlier audit, see LEADS U1).
  extract   150 'extract dir' -> analysis/cache/codeviews/dd296a_<label>.npz (LABEL=DIR ...; SKIP_RE honoured by 150)
  query     263 main() with NAMED = dd296a_* + u9_* + controls -> analysis/results/code_metric/query_dd296a_code.json
usage (box): python 296a_code.py extract LABEL=DIR ... | PYTHONPATH=<usb libs> python 296a_code.py query"""
import importlib.util, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
CFG = '{"pool":"clean","onepair_orig":false,"allpairs":true,"pairs":{"gh_x":1.0},"norm":"as","K":300}'


def extract(args):
    for a in args:
        lab, d = a.split("=", 1); r = subprocess.run([sys.executable, str(HERE / "150_code_views.py"), "extract", "dir", f"dd296a_{lab}", d]); print(lab, "exit", r.returncode, flush=True)


def query():
    sp = importlib.util.spec_from_file_location("q263", HERE / "263_code_metric_query.py"); Q = importlib.util.module_from_spec(sp); sys.modules["q263"] = Q; sp.loader.exec_module(Q)
    cv = ROOT / "analysis/cache/codeviews"
    Q.NAMED = sorted(p.stem for p in cv.glob("dd296a_*.npz")) + sorted(p.stem for p in cv.glob("u9_*.npz")) + ["satoshi_full", "ctl_wxfb", "ctl_gnucleus"]; print("named:", Q.NAMED, flush=True)
    Q.main("linear", CFG, "dd296a_code")


if __name__ == "__main__":
    {"extract": lambda: extract(sys.argv[2:]), "query": query}[sys.argv[1]]()
