"""Put the results table of results.json into the two READMEs, between their markers.

usage: update_readmes.py RESULTS_JSON README [README ...]

The table is the output of check_results.py --markdown, so no verdict is typed by hand.
"""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
START, END = "<!-- results:start -->", "<!-- results:end -->"


def main(results, *readmes):
    p = subprocess.run([sys.executable, str(HERE / "check_results.py"), results, "--markdown", "--skip-files"],
                       capture_output=True, text=True)
    table = p.stdout.strip()
    if not table:
        sys.exit(p.stderr)
    for name in readmes:
        text = Path(name).read_text()
        if START not in text or END not in text:
            sys.exit(f"{name}: no results markers")
        text = re.sub(re.escape(START) + ".*?" + re.escape(END), lambda _m: f"{START}\n{table}\n{END}", text, flags=re.S)
        Path(name).write_text(text)
        print(f"updated {name}")


if __name__ == "__main__":
    main(*sys.argv[1:])
