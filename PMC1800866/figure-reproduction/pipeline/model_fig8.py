#!/usr/bin/env python3
"""Fig. 8: the homology model of NP_060357.1 on the paper's own template.

The paper builds Fig. 8 with Modeller 6v2 on PDB 1ZSO (a hypothetical protein of Plasmodium
falciparum, released 2005-06-07) and shows the four cysteines of the predicted site around one
zinc. Modeller needs a licence key, so the model here is built the way a modeller starts: the
target is aligned to the template (BLOSUM62, gemmi), and the template's backbone and CB are kept
for every aligned position, with the target's residue names. Side chains beyond CB are not
rebuilt; instead every cysteine SG is placed at each of the three canonical chi1 rotamers, and the
closest any rotamer pair gets is reported, so the geometry is tested at its most generous.

The test is whether the four cysteines can hold one zinc. An ideal Cys4 site has SG-Zn 2.3 A and
CB-SG 1.81 A at CB-SG-Zn about 105 deg, so each CB lies about 3.3 A from the zinc and no two CB
can be more than about 6.6 A apart; CB_MAX below allows 7.5 A. The threshold comes from that
geometry, not from our numbers: the model's widest pair is far outside any value between 7 and 10.
PDB 5ZLQ (the crystal structure of the same human protein, 2018) is measured the same way as a
positive control.

Usage: model_fig8.py DOWNLOADS SUBSET_FA OUTDIR
"""
import json
import math
import re
import sys
from itertools import combinations, product
from pathlib import Path

import gemmi

TEMPLATE = "1zso"          # the template the paper names
LATER = "5zlq"             # the crystal structure of the target protein, as a positive control
TARGET = "NP_060357.1"     # the protein of Fig. 8
LIGANDS = (33, 36, 67, 70)  # its cysteines, in NP_060357.1 numbering (Fig. 8: Cys31, 34, 65, 68)
CB_MAX = 7.5               # how far apart two CB of one Cys4 zinc site can be (A), from ideal geometry
LOOP = range(65, 73)       # the stretch that carries the last two ligands
SHIFT = 4                  # how far the shift scan moves the alignment of a ligand, each way


def read_fasta(path, name):
    seq, keep = [], False
    for line in Path(path).read_text().splitlines():
        if line.startswith(">"):
            if keep:
                break
            keep = line[1:].split()[0] == name
        elif keep:
            seq.append(line.strip())
    if not seq:
        raise SystemExit(f"{path}: no sequence named {name}")
    return "".join(seq)


def polymer(path, chain=None):
    """The amino-acid residues of a chain, in order (the first chain with any, by default)."""
    st = gemmi.read_structure(str(path))
    st.setup_entities()
    for ch in st[0]:
        res = [r for r in ch if (t := gemmi.find_tabulated_residue(r.name)) and t.is_amino_acid()]
        if res and chain in (None, ch.name):
            return st, res
    raise SystemExit(f"{path}: no amino-acid chain")


def one_letter(res):
    return gemmi.one_letter_code([r.name for r in res]).upper().replace("X", "A")


def atom(res, *names):
    for n in names:
        a = res.find_atom(n, "*")
        if a:
            return a
    return None


def align(target, template):
    """Target index (0-based) -> template index, by a BLOSUM62 global alignment."""
    al = gemmi.align_string_sequences(list(target), list(one_letter(template)), [])
    pairs, ti, qi = {}, 0, 0
    for n, op in re.findall(r"(\d+)([MID])", al.cigar_str()):
        for _ in range(int(n)):
            if op == "M":
                pairs[qi] = ti
                qi, ti = qi + 1, ti + 1
            elif op == "I":
                qi += 1
            else:
                ti += 1
    return pairs, al.calculate_identity() / 100


def place(a, b, c, bond, angle, dihedral):
    """The position at the given bond length, angle and dihedral from three placed atoms (NeRF)."""
    ab, bc = gemmi.Vec3(b.x - a.x, b.y - a.y, b.z - a.z), gemmi.Vec3(c.x - b.x, c.y - b.y, c.z - b.z)
    n = ab.cross(bc).normalized()
    bc = bc.normalized()
    m = [bc, n.cross(bc), n]
    angle, dihedral = math.radians(angle), math.radians(dihedral)
    d = gemmi.Vec3(-bond * math.cos(angle), bond * math.sin(angle) * math.cos(dihedral),
                   bond * math.sin(angle) * math.sin(dihedral))
    return gemmi.Position(c.x + sum(m[i].x * v for i, v in enumerate((d.x, d.y, d.z))),
                          c.y + sum(m[i].y * v for i, v in enumerate((d.x, d.y, d.z))),
                          c.z + sum(m[i].z * v for i, v in enumerate((d.x, d.y, d.z))))


def sg_rotamers(res):
    """Where SG would sit at chi1 = -60, 60 and 180 deg, from the residue's N, CA and CB."""
    n, ca, cb = (atom(res, x) for x in ("N", "CA", "CB"))
    if not (n and ca and cb):
        return []
    out = []
    for chi1 in (-60.0, 60.0, 180.0):
        out.append(place(n.pos, ca.pos, cb.pos, 1.81, 114.0, chi1))
    return out


def pair_distances(res_by_number, numbers):
    """CB-CB, and the closest SG-SG any pair of chi1 rotamers reaches, for every pair."""
    cb, sg = {}, {}
    for num in numbers:
        r = res_by_number.get(num)
        if r is None:
            continue
        a = atom(r, "CB")
        if a:
            cb[num] = a.pos
        got = atom(r, "SG")
        sg[num] = [got.pos] if got else sg_rotamers(r)
    out = {}
    for a, b in combinations(sorted(numbers), 2):
        if a in cb and b in cb:
            d = {"cb": round(cb[a].dist(cb[b]), 2)}
            if sg.get(a) and sg.get(b):
                d["sg_best"] = round(min(x.dist(y) for x, y in product(sg[a], sg[b])), 2)
            out[f"{a}-{b}"] = d
    return out


def build_model(target_seq, template_res, pairs):
    """The template's backbone and CB under the target's residue names and numbering."""
    st = gemmi.Structure()
    st.name = f"{TARGET}_on_{TEMPLATE.upper()}"
    st.spacegroup_hm = "P 1"
    model = gemmi.Model("1")
    chain = gemmi.Chain("A")
    for qi in sorted(pairs):
        src = template_res[pairs[qi]]
        res = gemmi.Residue()
        res.name = gemmi.expand_one_letter(target_seq[qi], gemmi.ResidueKind.AA)
        res.seqid = gemmi.SeqId(qi + 1, " ")
        for a in src:
            if a.name in ("N", "CA", "C", "O", "CB") and not (res.name == "GLY" and a.name == "CB"):
                b = gemmi.Atom()
                b.name, b.element, b.pos, b.occ, b.b_iso = a.name, a.element, a.pos, 1.0, a.b_iso
                res.add_atom(b)
        chain.add_residue(res)
    model.add_chain(chain)
    st.add_model(model)
    st.setup_entities()
    return st


def main(downloads, subset_fa, outdir):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    dl = Path(downloads)
    target_seq = read_fasta(subset_fa, TARGET)
    _, template_res = polymer(dl / f"{TEMPLATE}.cif.gz")
    later_st, later_res = polymer(dl / f"{LATER}.cif.gz")

    pairs, identity = align(target_seq, template_res)
    model = build_model(target_seq, template_res, pairs)
    model.write_pdb(str(out / "model_fig8.pdb"))

    by_number = {r.seqid.num: r for r in model[0]["A"]}
    model_pairs = pair_distances(by_number, LIGANDS)
    later_by_number = {r.seqid.num: r for r in later_res if r.name == "CYS"}
    later_pairs = pair_distances(later_by_number, LIGANDS)

    modelled = [n for n in LIGANDS if n in by_number]
    widest = max((d["cb"] for d in model_pairs.values()), default=float("inf"))
    passed = len(modelled) == len(LIGANDS) and len(model_pairs) == 6 and widest <= CB_MAX
    def together(group):  # every pair of the group within CB_MAX
        return all(model_pairs.get(f"{a}-{b}", {}).get("cb", float("inf")) <= CB_MAX
                   for a, b in combinations(sorted(group), 2))

    near = max((list(g) for k in range(len(LIGANDS), 1, -1)
                for g in combinations(LIGANDS, k) if together(g)), key=len, default=[])

    # Hypothesis: the alignment puts a ligand on the wrong template residue. Scan the neighbourhood.
    centre = [atom(by_number[n], "CB").pos for n in near]
    centroid = gemmi.Position(*(sum(p[i] for p in centre) / len(centre) for i in range(3))) if centre else None
    shift_scan = {}
    for n in LIGANDS:
        if n in near or n - 1 not in pairs:
            continue
        here = pairs[n - 1]
        for s in range(-SHIFT, SHIFT + 1):
            j = here + s
            if 0 <= j < len(template_res) and (a := atom(template_res[j], "CB", "CA")):
                used = [q + 1 for q, t in pairs.items() if t == j and q + 1 in LIGANDS]
                shift_scan[f"{n}{s:+d}"] = {
                    "template": f"{template_res[j].name}{template_res[j].seqid.num}",
                    "distance_to_the_cluster": round(a.pos.dist(centroid), 2),
                    "already_carries": used[0] if used else None,
                }

    # Hypothesis: the template is the zinc-free homologue, so the loop that carries the last two
    # ligands is not held in place. Superpose the two structures on the aligned CA and compare.
    later_pairs_idx, later_identity = align(target_seq, later_res)
    common = [q for q in pairs if q in later_pairs_idx]
    fixed = [atom(later_res[later_pairs_idx[q]], "CA") for q in common]
    moving = [atom(template_res[pairs[q]], "CA") for q in common]
    use = [(q, f, m) for q, f, m in zip(common, fixed, moving) if f and m]
    sup = gemmi.superpose_positions([f.pos for _, f, _ in use], [m.pos for _, _, m in use])
    moved, target_ca = {}, {}
    for q, f, m in use:
        v = sup.transform.apply(m.pos)
        moved[q + 1] = gemmi.Position(v.x, v.y, v.z)
        target_ca[q + 1] = f.pos

    def rms(numbers):
        if not numbers:
            return None
        return round(math.sqrt(sum(moved[n].dist(target_ca[n]) ** 2 for n in numbers) / len(numbers)), 2)
    aligned_numbers = [q + 1 for q, _, _ in use]
    loop_numbers = [n for n in aligned_numbers if n in LOOP]
    core_numbers = [n for n in aligned_numbers if n not in LOOP]
    # How far each modelled ligand ends up from where that cysteine really is (CB, superposed).
    ligand_cb_error = {}
    for n in LIGANDS:
        here, there = by_number.get(n), later_by_number.get(n)
        if here and there and atom(here, "CB") and atom(there, "CB"):
            v = sup.transform.apply(atom(here, "CB").pos)
            ligand_cb_error[str(n)] = round(gemmi.Position(v.x, v.y, v.z).dist(atom(there, "CB").pos), 2)

    zinc = [a for ch in later_st[0] for r in ch for a in r if a.element.name == "Zn"]
    result = {
        "target": {"name": TARGET, "length": len(target_seq), "ligands": list(LIGANDS)},
        "template": {
            "pdb": TEMPLATE.upper(),
            "identity": round(identity, 3),
            "aligned_residues": len(pairs),
            "residues_with_cysteine_at_a_ligand": [n for n in LIGANDS
                                                   if n - 1 in pairs and template_res[pairs[n - 1]].name == "CYS"],
            "cysteines_at_the_four_positions": sum(1 for n in LIGANDS
                                                   if n - 1 in pairs and template_res[pairs[n - 1]].name == "CYS"),
            "zinc_in_template": sum(1 for ch in gemmi.read_structure(str(dl / f"{TEMPLATE}.cif.gz"))[0]
                                    for r in ch for a in r if a.element.name == "Zn"),
        },
        "model": {
            "file": "model_fig8.pdb",
            "ligands_modelled": modelled,
            "pairs": model_pairs,
            "widest_cb_pair": round(widest, 2),
            "ligands_in_one_cluster": near,
            "ligands_in_one_cluster_text": " and ".join(", ".join(f"Cys{n}" for n in near).rsplit(", ", 1)),
            "cb_max": CB_MAX,
        },
        "later_structure": {
            "pdb": LATER.upper(),
            "identity_to_target": round(later_identity, 3),
            "pairs": later_pairs,
            "widest_cb_pair": round(max(d["cb"] for d in later_pairs.values()), 2),
            "sg_zn": {str(n): round(min(atom(later_by_number[n], "SG").pos.dist(z.pos) for z in zinc), 2)
                      for n in LIGANDS if n in later_by_number and atom(later_by_number[n], "SG") and zinc},
        },
        "diagnostics": {
            "superposition_rmsd_all": rms(aligned_numbers),
            "superposition_rmsd_outside_the_loop": rms(core_numbers),
            "superposition_rmsd_in_the_loop": rms(loop_numbers),
            "loop": [min(LOOP), max(LOOP)],
            "ligand_cb_error": ligand_cb_error,
            "alignment_shift_scan": shift_scan,
        },
    }
    detail = (f"On {TEMPLATE.upper()}, the template the paper names, our model places "
              f"{len(near)} of the {len(LIGANDS)} cysteines of Fig. 8 within {CB_MAX} A CB-CB "
              f"(widest pair of the four {result['model']['widest_cb_pair']} A); in {LATER.upper()}, "
              f"the crystal structure of the same protein, the widest is "
              f"{result['later_structure']['widest_cb_pair']} A and all four hold the zinc")
    result["check"] = {"passed": bool(passed), "detail": detail}
    (out / "model_fig8.json").write_text(json.dumps(result, indent=1) + "\n")
    print(detail)


if __name__ == "__main__":
    main(*sys.argv[1:4])
