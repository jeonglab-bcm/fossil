#!/usr/bin/env python3
"""One-off search record (not part of the pipeline): which topic block gives the paper's counts.

The paper's acute cholecystitis search (its Table S2) is lost. For six topic blocks built from the
terms of the Cochrane review CD005440, count in PubMed (E-utilities, today) the citations matching
block AND the Robinson-Dickersin filter AND our dataset query (humans[mh] AND hasabstract AND
english[la], 1987-2012), and how many of them have RCT_PT. The paper: 3883 and 795.
Usage: topic_search.py OUT.json
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_topic import HSSS  # noqa: E402

DATASET = "humans[mh] AND hasabstract AND english[la] AND 1987:2012[dp]"
LAP = "(laparoscop* OR coelioscop* OR celioscop* OR peritoneoscop*)"
CHOLE = "(cholecystectom* OR colecystectom*)"
ITIS = "(cholecystitis OR colecystitis OR colecistitis)"
BLOCKS = {
    "acute cholecystitis (the earlier choice)": "(cholecystitis[mh] OR cholecystitis[tiab]) AND acute[tiab]",
    "cholecystitis terms": ITIS,
    "laparoscopic cholecystectomy AND cholecystitis terms": f"{LAP} AND {CHOLE} AND {ITIS}",
    "laparoscopic cholecystectomy terms": f"{LAP} AND {CHOLE}",
    "laparoscopic cholecystectomy terms OR cholecystitis terms": f"({LAP} AND {CHOLE}) OR {ITIS}",
    "cholecystectomy terms": CHOLE,
}


def count(term):
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?" + urllib.parse.urlencode(
        {"db": "pubmed", "term": term, "retmax": 0})
    out = subprocess.run(["curl", "-sS", "--retry", "3", url], capture_output=True, text=True).stdout
    time.sleep(0.5)
    return int(re.search(r"<Count>(\d+)</Count>", out).group(1))


def main():
    res = {"paper": {"articles": 3883, "with_rct_pt": 795}, "date": time.strftime("%Y-%m-%d"),
           "filter": HSSS, "dataset": DATASET, "blocks": {}}
    for name, block in BLOCKS.items():
        base = f"({block}) AND {HSSS} AND {DATASET}"
        res["blocks"][name] = {"query": block, "articles": count(base),
                               "with_rct_pt": count(base + " AND randomized controlled trial[pt]")}
        print(name, res["blocks"][name]["articles"], res["blocks"][name]["with_rct_pt"], flush=True)
    json.dump(res, open(sys.argv[1], "w"), indent=1)


if __name__ == "__main__":
    main()
