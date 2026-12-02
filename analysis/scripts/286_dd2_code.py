"""Top-2 deep dive (27 Nov 2026), step 7: the upgraded code metric (263, chosen linear configuration) for the only C code tied to the two accounts.
L-335: no code (3 code-like lines in its comments).  L-704: no code in its comments (13 code-like lines, config snippets); the 2001 C tool linked from its
2002 profile homepage survives only as a stripped Linux binary (no source); an UNVERIFIED same-handle SourceForge login (Dec-2008 FLOSSmole metadata) admins
two C / GTK projects registered in July 2002, whose public release archives were downloaded from the projects' /files/ pages (robots.txt allows them).
Those archives are NOT linked to the Slashdot account by hard evidence (their maintainer address differs from the one on the account's 2002 profile line),
so the result is description only and is never counted for or against the Slashdot account.

  extract   150 'extract dir' per code base (unit = file) -> analysis/cache/codeviews/dd2_<label>.npz   (run once per DIR given as LABEL=DIR)
  query     263 main() with NAMED replaced by the dd2_* caches (263 itself unchanged; its module global is overridden in this process) and the requested
            configuration {"pool":"clean","onepair_orig":false,"allpairs":true,"pairs":{"gh_x":1.0},"norm":"as","K":300}
            -> analysis/results/code_metric/query_dd2_code.json  (Bitcoin v0.1 as the query; each code base's score, rank among 8,073 GitHub programs, LR)
usage (box): python 286_dd2_code.py extract LABEL=DIR ... | PYTHONPATH=<usb libs> python 286_dd2_code.py query"""
import importlib.util, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
CFG = '{"pool":"clean","onepair_orig":false,"allpairs":true,"pairs":{"gh_x":1.0},"norm":"as","K":300}'


def extract(args):
    for a in args:
        lab, d = a.split("=", 1); r = subprocess.run([sys.executable, str(HERE / "150_code_views.py"), "extract", "dir", f"dd2_{lab}", d]); print(lab, "exit", r.returncode, flush=True)


def query():
    sp = importlib.util.spec_from_file_location("q263", HERE / "263_code_metric_query.py"); Q = importlib.util.module_from_spec(sp); sys.modules["q263"] = Q; sp.loader.exec_module(Q)
    Q.NAMED = sorted(p.stem for p in (ROOT / "analysis/cache/codeviews").glob("dd2_*.npz")) + ["satoshi_full", "ctl_wxfb", "ctl_gnucleus"]; print("named:", Q.NAMED, flush=True)
    Q.main("linear", CFG, "dd2_code")


if __name__ == "__main__":
    {"extract": lambda: extract(sys.argv[2:]), "query": query}[sys.argv[1]]()
