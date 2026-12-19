"""Write every interface text in English, Telugu and Hindi to one CSV for a native-speaker or medical-translator review.

The Telugu and Hindi texts were drafted by the assistant and have not been reviewed by a person (docs/I18N.md).
Reviewers fill the last two columns; `safety_relevant` marks the texts that tell a laboratory what to do.

    python scripts/export_translations.py                 # writes docs/translations_for_review.csv
    python scripts/export_translations.py --stdout        # prints it
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOGUES = ROOT / "src" / "discern" / "i18n"
# Texts that name a call, a warning or an action: a wrong word here could mislead, so these get reviewed first.
SAFETY = ("call.", "js.voice_", "actcard.", "warn.", "alerttitle.", "alertbody.", "resw.", "result.ref_", "result.flag_",
          "result.safety_alert", "driver.", "banner", "lsamp.opt_", "title:Bedaquiline", "queue.catalogue_call", "risk.", "gauge.")


def rows() -> list[list[str]]:
    en, te, hi = (json.loads((CATALOGUES / f"{lang}.json").read_text(encoding="utf-8")) for lang in ("en", "te", "hi"))
    out = [["key", "english", "telugu", "hindi", "safety_relevant", "reviewer_telugu_ok", "reviewer_hindi_ok", "reviewer_comment"]]
    for key in sorted(en, key=lambda k: (not k.startswith(SAFETY), k)):
        out.append([key, en[key], te[key], hi[key], "yes" if key.startswith(SAFETY) else "", "", "", ""])
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stdout", action="store_true", help="print instead of writing docs/translations_for_review.csv")
    args = parser.parse_args()
    buffer = io.StringIO(newline="")
    csv.writer(buffer, lineterminator="\n").writerows(rows())
    if args.stdout:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stdout.write(buffer.getvalue())
    else:
        target = ROOT / "docs" / "translations_for_review.csv"
        target.write_text(buffer.getvalue(), encoding="utf-8-sig", newline="")      # BOM so Excel shows Telugu and Hindi correctly
        print(f"wrote {target.relative_to(ROOT)} ({len(rows()) - 1} texts)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
