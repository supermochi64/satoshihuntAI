"""Non-word typo inventory of Satoshi's own text, by medium (23 Nov 2026, deobfuscation pass).
Why: (1) a spell checker removes non-word typos where it runs; their rate per medium shows where a checker was active (browser textarea, webmail, word processor)
and so where a dictionary could have shaped his spelling.  (2) Motor typos are below conscious control: the letters substituted, doubled, dropped or swapped carry
the keyboard layout (QWERTY vs QWERTZ / AZERTY / Dvorak; UK vs US punctuation keys) and typing style.
  input   the media of 219_layer_split.py; hunspell with en_US + en_GB (LibreOffice dictionaries, DICTS=dir)
  output  analysis/results/deobf/typos.json: per medium tokens checked, unknown tokens with counts and contexts (to be classified by hand into typo / jargon)
usage: python3 220_typos.py   (DICTS=<dir with en_US.* en_GB.*>)"""
import collections, importlib.util, json, os, re, subprocess
from pathlib import Path
HERE = Path(__file__).parent; ROOT = HERE.parents[1]
sp = importlib.util.spec_from_file_location("l219", HERE / "219_layer_split.py"); L = importlib.util.module_from_spec(sp); sp.loader.exec_module(L)
DICTS = os.environ.get("DICTS", "/tmp/satoshi_scratch/dict_now")
TOK = re.compile(r"(?<![\w./\\@#$%-])([A-Za-z][a-z]+(?:'[a-z]+)?)(?![\w/\\@(-]|\.\w)")         # plain lower-case or capitalised words, not part of paths, URLs or code


def unknown(words):
    out = set()
    for d in ("en_US", "en_GB"):
        p = subprocess.run(["hunspell", "-d", f"{DICTS}/{d}", "-l"], input="\n".join(words), capture_output=True, text=True); s = set(p.stdout.split())
        out = s if d == "en_US" else (out & s)                        # unknown to both dictionaries
    return out


def main():
    M = L.media(); res = {}
    for m, docs in M.items():
        docs = [(a, t.replace("\xa0", " "), c) for a, t, c in docs]
        toks = collections.Counter(); ctx = collections.defaultdict(list)
        for _, t, ref in docs:
            t2 = re.sub(r"https?://\S+|\S+@\S+|`[^`]*`", " ", t)
            for mm in TOK.finditer(t2):
                w = mm.group(1); toks[w] += 1
                if len(ctx[w]) < 3: ctx[w].append(f"{ref} | {t2[max(0, mm.start() - 50): mm.end() + 40].replace(chr(10), ' ')}")
        unk = unknown(list(toks))
        rows = sorted(((w, toks[w], ctx[w]) for w in unk), key=lambda r: (-r[1], r[0].lower()))
        res[m] = {"tokens": sum(toks.values()), "types": len(toks), "unknown_types": len(rows), "unknown_tokens": sum(r[1] for r in rows), "unknown": rows}
        print(f"{m:26s} tokens {res[m]['tokens']:6d}  unknown types {len(rows):4d}  tokens {res[m]['unknown_tokens']:5d}")
    out = ROOT / "analysis/results/deobf/typos.json"; json.dump(res, open(out, "w"), indent=1)


if __name__ == "__main__":
    main()
