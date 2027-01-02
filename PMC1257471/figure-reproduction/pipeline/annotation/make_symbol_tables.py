"""One-off: gene symbols for the Hedenfalk IMAGE clones and the Alon GenBank accessions from the last UniGene build."""
import gzip, re, sys, csv
src, clones_f, acc_f, out_clone, out_acc = sys.argv[1:6]
clones = set(l.strip() for l in open(clones_f) if l.strip())
accs = set(l.strip().upper() for l in open(acc_f) if l.strip())
cm, am = {}, {}
cid = sym = title = None
with gzip.open(src, "rt", errors="replace") as f:
    for line in f:
        if line.startswith("ID "):
            cid, sym, title = line.split()[1], "", ""
        elif line.startswith("GENE "):
            sym = line.split(None, 1)[1].strip()
        elif line.startswith("TITLE "):
            title = line.split(None, 1)[1].strip()
        elif line.startswith("SEQUENCE"):
            m = re.search(r"ACC=([A-Z0-9_]+)", line)
            if m and m.group(1) in accs:
                am.setdefault(m.group(1), set()).add((cid, sym, title))
            m = re.search(r"CLONE=IMAGE:(\d+)", line)
            if m and m.group(1) in clones:
                cm.setdefault(m.group(1), set()).add((cid, sym, title))
for path, mp in ((out_clone, cm), (out_acc, am)):
    with open(path, "w", newline="") as f:
        w = csv.writer(f, delimiter="\t"); w.writerow(["id", "n_clusters", "cluster", "symbol", "title"])
        for k in sorted(mp):
            for c in sorted(mp[k]):
                w.writerow([k, len(mp[k]), *c])
print(len(cm), "of", len(clones), "clones;", len(am), "of", len(accs), "accessions")
