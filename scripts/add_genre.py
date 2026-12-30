#!/usr/bin/env python3
"""
Write <textClass> genre markup into the engdracor-ext plays, from the genre
column of corpus_metadata.csv.

Markup follows the DraCor ODD (section "Genre"): the API evaluates only
<classCode scheme="http://www.wikidata.org/entity/"> holding one of the
normalised genre Q-numbers. A <term type="genreTitle"> records the designation
as attested, and is NOT evaluated by the API — so a genre outside the
normalised set (farce, drama) gets a term and no classCode, which is the
honest encoding: DraCor will show it as unclassified rather than mislabelled.

    python3 add_genre.py tei-completed corpus_metadata.csv            # report
    python3 add_genre.py tei-completed corpus_metadata.csv --apply    # write

Dry run by default. Line endings, indentation and the encoding declaration are
preserved; every file is re-parsed before writing and skipped if the edit
would break well-formedness.
"""

import argparse, csv, glob, os, re, sys
from xml.etree import ElementTree as ET

# The four genres the DraCor API normalises. Anything else gets a term only.
NORMALISED = {
    "comedy":      ("Q40831",   "Comedy"),
    "tragedy":     ("Q80930",   "Tragedy"),
    "tragicomedy": ("Q192881",  "Tragicomedy"),
    "satyr play":  ("Q1050848", "Satyr play"),
}
SKIP = {"", "nan", "none", "n/a", "unknown", "?"}
SCHEME = "http://www.wikidata.org/entity/"


def build_textclass(genre, indent):
    """<textClass> as a text block, indented to match its neighbours."""
    i, i2, i3 = indent, indent + " ", indent + "  "
    out = [i + "<textClass>"]
    code = NORMALISED.get(genre.lower())
    if code:
        out.append('%s<classCode scheme="%s">%s</classCode> <!-- %s -->'
                   % (i2, SCHEME, code[0], code[1]))
    out.append(i2 + "<keywords>")
    out.append('%s<term type="genreTitle">%s</term>' % (i3, genre))
    out.append(i2 + "</keywords>")
    out.append(i + "</textClass>")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("directory")
    ap.add_argument("csvfile")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    with open(args.csvfile, encoding="utf-8-sig", newline="") as fh:
        sample = fh.read(2048); fh.seek(0)
        delim = ";" if sample.count(";") > sample.count(",") else ","
        rows = {r["slug"]: (r.get("genre") or "").strip()
                for r in csv.DictReader(fh, delimiter=delim)}

    written = normalised = term_only = 0
    skipped, problems = [], []

    for path in sorted(glob.glob(os.path.join(args.directory, "*.xml"))):
        slug = os.path.splitext(os.path.basename(path))[0]
        genre = rows.get(slug)

        if genre is None:
            skipped.append((slug, "not listed in the csv")); continue
        if genre.lower() in SKIP:
            skipped.append((slug, "genre is %r in the csv" % genre)); continue

        with open(path, "r", encoding="utf-8", newline="") as fh:
            text = original = fh.read()

        if re.search(r"<textClass[\s>]", text):
            skipped.append((slug, "already has a <textClass>")); continue

        # insert as the last child of <profileDesc>, after <particDesc>
        m = re.search(r"([ \t]*)</profileDesc>", text)
        if not m:
            problems.append((slug, "no </profileDesc> to insert before")); continue
        indent = m.group(1) + " "
        block = build_textclass(genre, indent)
        text = text[:m.start()] + block + "\n" + m.group(0) + text[m.end():]

        if original.count("\r\n") > original.count("\n") / 2:
            text = text.replace("\r\n", "\n").replace("\n", "\r\n")

        try:
            ET.fromstring(text.encode("utf-8"))
        except ET.ParseError as e:
            problems.append((slug, "edit would break well-formedness (%s)" % e)); continue

        written += 1
        if genre.lower() in NORMALISED: normalised += 1
        else: term_only += 1
        if args.apply:
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(text)

    print("=" * 64)
    print(("APPLIED" if args.apply else "DRY RUN — nothing written"))
    print("=" * 64)
    print("  files given a <textClass> : %d" % written)
    print("    with a normalised code  : %d  (counted by the API)" % normalised)
    print("    genreTitle term only    : %d  (API shows these as unclassified)" % term_only)
    print("  skipped                   : %d" % len(skipped))
    reasons = {}
    for _, why in skipped:
        key = re.sub(r"'.*'", "'…'", why)
        reasons[key] = reasons.get(key, 0) + 1
    for why, n in sorted(reasons.items(), key=lambda x: -x[1]):
        print("      %-34s %d" % (why, n))
    if skipped:
        print("\n  skipped files:")
        for s, why in skipped[:40]:
            print("      %-52s %s" % (s, why))
        if len(skipped) > 40: print("      … %d more" % (len(skipped) - 40))
    if problems:
        print("\n  PROBLEMS (%d):" % len(problems))
        for s, why in problems: print("      %s: %s" % (s, why))
    if not args.apply:
        print("\nRe-run with --apply to write.")


if __name__ == "__main__":
    main()
