# /// script
# dependencies = ["pyyaml"]
# ///
"""Regression check for waybill.yaml: which channel each stream name lands in.

Re-implements Waybill's matching (the shared "clean" chain, exactMatch/regex/
hasPrefix/containsAny, keep/drop) over the names in tests/streams.txt and
compares the result with tests/expected.tsv.

    uv run tests/check.py            # show differences, exit 1 if any
    uv run tests/check.py --update   # accept the current result

shortcut: a re-implementation, not Waybill itself; it ignores priorities, tags
and epgSchedule. If Plan disagrees with it, Plan is right: fix this script.
"""
import re, sys, unicodedata
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
MANIFEST, STREAMS, EXPECTED = ROOT / "waybill.yaml", ROOT / "tests/streams.txt", ROOT / "tests/expected.tsv"


def transform(value, transformers):
    for t in transformers or []:
        if t["type"] == "normalizeUnicode":
            value = unicodedata.normalize("NFKC", value)
        elif t["type"] == "regex":
            value = re.sub(t["pattern"], re.sub(r"\$(\d+)", r"\\g<\1>", t["replacement"]), value)
        else:
            raise SystemExit(f"unsupported transformer {t['type']}")
    return value


def accepts(m, name):
    v = transform(name, m.get("transformers"))
    flags = 0 if m.get("caseSensitive") else re.I
    fold = (lambda s: s) if m.get("caseSensitive") else str.lower
    if m["type"] == "exactMatch":
        return fold(v) in {fold(x) for x in m["values"]}
    if m["type"] == "regex":
        return re.search(m["pattern"], v, flags) is not None
    if m["type"] == "hasPrefix":
        return any(fold(v).startswith(fold(p)) for p in m["prefixes"])
    if m["type"] == "containsAny":
        return any(fold(s) in fold(v) for s in m["substrings"])
    raise SystemExit(f"unsupported matcher {m['type']}")


def channels(o):
    if isinstance(o, dict):
        if "matchers" in o and "channelNumber" in o:
            yield o
        for v in o.values():
            yield from channels(v)
    elif isinstance(o, list):
        for v in o:
            yield from channels(v)


def member_takes(member, name):
    keep = None  # like Waybill: matchers run in sequence over the candidate set
    for m in member["matchers"]:
        hit = accepts(m, name)
        if m.get("action", "keep") == "drop":
            if keep is None:
                keep = True
            keep = keep and not hit
        else:
            keep = hit if keep is None else (keep and hit)
    return bool(keep)


def main():
    manifest = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
    members = list(channels(manifest))
    names = sorted({n.strip() for n in STREAMS.read_text(encoding="utf-8").splitlines()
                    if n.strip() and not n.startswith("#")})
    rows = []
    for n in names:
        hits = [m["name"] for m in members if member_takes(m, n)]
        rows.append(f"{n}\t{' + '.join(hits) or '-'}")
    got = "\n".join(rows) + "\n"
    if "--update" in sys.argv:
        EXPECTED.write_text(got, encoding="utf-8")
        print(f"{len(rows)} names written to {EXPECTED.name}")
        return
    want = dict(l.split("\t", 1) for l in EXPECTED.read_text(encoding="utf-8").splitlines())
    diff = [f"{n!r}: {want.get(n, '(new name)')} -> {c}" for n, c in (r.split("\t", 1) for r in rows)
            if want.get(n) != c]
    multi = [r for r in rows if "\t" in r and " + " in r.split("\t", 1)[1]]
    for d in diff:
        print(d)
    for r in multi:
        print("in several channels:", r.replace("\t", " -> "))
    print(f"{len(rows)} names, {len(diff)} changed")
    sys.exit(1 if diff else 0)


if __name__ == "__main__":
    main()
