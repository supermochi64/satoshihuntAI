"""Wider Gmane pass (NNTP news.gmane.io, public list archives): every list near Satoshi's profile that was not yet held, messages dated before 2009 only.
Cryptography practice and standards (GnuPG, cryptlib, libtom, OpenPGP/PKIX/TLS/CFRG/S-MIME/SAAG working groups, Mozilla crypto), Windows hobby and tool lists
(Dev-C++, MSVC, gcc-help, Subversion and TortoiseSVN users, Inno Setup, SQLite), P2P programs written like Bitcoin (MUTE, WASTE), game developers, Bugtraq.
Uses the fetcher of 31 (one connection per group, resumable, 4 groups in parallel).
usage: python 165_gmane_wide.py [GROUP ...]   -> corpus/population/gmane4/<group>.jsonl ; headers in analysis/results/gmane4/over_<group>.json"""
import importlib.util, json, os, re, sys
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from pathlib import Path
os.environ.setdefault("RESDIR", "analysis/results/gmane4"); os.environ.setdefault("CORDIR", "corpus/population/gmane4")
sp = importlib.util.spec_from_file_location("g31", Path(__file__).parent / "31_gmane_toolchain.py"); G = importlib.util.module_from_spec(sp); _a = sys.argv; sys.argv = [_a[0], "none"]
GROUPS = """gmane.comp.encryption.gpg.user gmane.comp.encryption.gpg.devel gmane.comp.encryption.gpg.libgcrypt.devel gmane.comp.encryption.cryptlib gmane.comp.lib.libtom
gmane.comp.security.cryptography.randombit gmane.ietf.openpgp gmane.ietf.irtf.cfrg gmane.ietf.x509 gmane.ietf.tls gmane.ietf.saag gmane.ietf.smime gmane.comp.mozilla.crypto
gmane.comp.peer-to-peer.mute.general gmane.comp.peer-to-peer.waste.discuss gmane.comp.peer-to-peer.waste.general gmane.comp.gnu.dev-cpp.user gmane.comp.programming.msvc
gmane.comp.windows.innosetup.general gmane.comp.lib.boost.asio.user gmane.comp.lib.wxwidgets.wxcode.user gmane.games.devel.general gmane.games.devel.windows gmane.games.devel.opengl
gmane.comp.finance.quickfix.devel gmane.comp.finance.quickfix.user gmane.network.peer-to-peer.netsukuku gmane.ietf.p2psip gmane.mail.spam.hashcash gmane.comp.security.otr.devel
gmane.comp.security.otr.user gmane.comp.encryption.pgp.sks gmane.comp.encryption.pgp.keyserver-folk gmane.comp.version-control.subversion.tortoisesvn.user gmane.comp.gcc.help
gmane.comp.security.bugtraq gmane.comp.db.sqlite.general gmane.comp.version-control.subversion.user gmane.comp.security.cypherpunks""".split()


def pre2009(d):
    try: return parsedate_to_datetime(d).year < 2009
    except Exception:
        m = re.search(r"\b(19[89]\d|20[0-2]\d)\b", d or ""); return (int(m.group(1)) < 2009) if m else True


def one(g):
    try:
        f = G.RES / f"over_{g}.json"
        if not f.exists(): G.over(g)
        ids = [r["n"] for r in json.load(open(f)) if pre2009(r["date"])]; print(g, "headers", len(json.load(open(f))), "| before 2009:", len(ids), flush=True)
        r = G.bodies(g, ids); print("done", r, flush=True); return r
    except Exception as e:
        print("FAILED", g, repr(e)[:200], flush=True)


if __name__ == "__main__":
    sp.loader.exec_module(G) if False else None
    src = open(Path(__file__).parent / "31_gmane_toolchain.py").read().split('if __name__ == "__main__":')[0]; exec(compile(src, "g31", "exec"), G.__dict__)
    with ThreadPoolExecutor(4) as ex: list(ex.map(one, _a[1:] or GROUPS))
