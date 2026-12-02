"""Top-20 deep dive v86 (30 Nov 2026), group B: data collection and standard battery for L-834, L-847, L-522 (mail units, new in v86) and the members of
the two linked persons L-223 and L-772 (already studied in V48 / V50 / V55 and research/deep_dive_2026-11-22.md).
Reuses 276_sf77_mail.py UNCHANGED (collect / battery / stackrate) with its globals pointed at this deep dive; 276 is never edited.

Same rules as 276 / 280: public posts only, no personal-life data, no attempt to identify anyone, From-header display names are not recorded for the mail
units; a second account of the same author is added ONLY where our own data already links it (the 295 overlap table: shared documents; the fusion
named.json membership of a person| unit).  Real addresses / display names stay in local files (*.private.*, satoshis_ssd); reports use the codenames.
Obfuscation rule: spelling, habits, spacing, hours, time zone, volume and self-statements are description only and never lower anything.

accounts (slug -> key as held; one ACC row per key so that 276 runs unchanged; members of one codename are merged only in the write-up)
  l834_mail  L-834 mail unit            l834_nntp  its nntp partner (295 overlap: 5 of 5 nntp documents shared)
  l847_mail  L-847 mail unit            l522_mail  L-522 mail unit
  l223_*     L-223 members (named.json)  l772_*     L-772 members (named.json; the OSR member is covered by research/deep_dive_2026-11-22.md)
Work dir ~/satoshis_ssd/dd296b (raw per key, private); results analysis/results/deep_dive_v86/B/ (counts and codenames only; the 276 JSONs hold
snippets and are therefore written as *.private.json).
usage (box): PYTHONPATH=<usb libs> python 296b_dd_mail.py collect | battery | stackrate"""
import importlib.util, json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
W = Path(os.path.expanduser("~/satoshis_ssd/dd296b")); RAW = W / "raw"; RAW.mkdir(parents=True, exist_ok=True)
OUT = ROOT / "analysis/results/deep_dive_v86/B"; OUT.mkdir(parents=True, exist_ok=True)
STORE = W / "store"                         # symlinks to the production store venues (read only) + this deep dive's own held-out venue
ACC = json.load(open(W / "accounts.private.json"))            # {slug: key}; kept off the repo
CODE = {s: "L-" + s[1:4] for s in ACC}


def main():
    STORE.mkdir(exist_ok=True)
    for v in ("usenet", "usenet2", "lists", "lists2"):
        p = STORE / v
        if not p.exists(): p.symlink_to(Path("/mnt/usb/satoshis_data/claude_ml/store") / v)
    sp = importlib.util.spec_from_file_location("s276", HERE / "276_sf77_mail.py"); M = importlib.util.module_from_spec(sp); sys.modules["s276"] = M; sp.loader.exec_module(M)
    M.ACC = dict(ACC); M.CODE = dict(CODE); M.W = W; M.RAW = RAW; M.OUT = W / "out276"; M.STORE = STORE; (W / "out276").mkdir(exist_ok=True)
    M.SHARDS = dict(M.SHARDS); M.SHARDS["nntp"] = "~/satoshis_ssd/store_tmp"          # nntp ingest: shard-XX-YY sub-files, matched by 276's glob
    stage = sys.argv[1]; {"collect": M.collect, "battery": M.battery, "stackrate": M.stackrate}[stage]()
    src = {"collect": "collect_mail.json", "battery": "battery_mail.json", "stackrate": "stackrate_mail.json"}[stage]
    (OUT / src.replace(".json", ".private.json")).write_text((W / "out276" / src).read_text())


if __name__ == "__main__":
    main()
