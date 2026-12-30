"""Write the pull-request description from results.json, so that it cannot drift from the numbers.

Usage: pr_body.py RESULTS_JSON NOTES_JSON OUT_MD

The results table, the totals and the list for a person are the output of check_results.py
--markdown (the same text as the README's table). The review paragraph is built from the items'
review blocks, the list of causes from the items' cause blocks (one line per distinct cause, with
its status and the items that share it), the conclusions from results.json's claims. Only the
prose that is not a result (citation, opening, package, run) comes from results_notes.json ("pr");
the session's counts are read from ../session/ledger.json.
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main(results, notes, out):
    R = json.loads(Path(results).read_text())
    N = json.loads(Path(notes).read_text())
    P = N["pr"]
    table = subprocess.run([sys.executable, str(HERE / "check_results.py"), results, "--markdown", "--skip-files"],
                           capture_output=True, text=True, check=True).stdout.strip()
    items = R["items"]
    rev = [i for i in items if (i.get("review") or {}).get("verdict") == i.get("verdict")]
    by_verdict = {}
    for i in rev:
        by_verdict.setdefault(i["verdict"], []).append(i["label"])
    review = ""
    if rev:
        url = rev[0]["review"]["url"]
        who = rev[0]["review"]["by"]
        review = (f"**Review** ([{who}]({url})): {len(rev)} items carry a `review` block, each with a reason; the Measure column "
                  "says what the numbers alone gave. "
                  + " ".join(f"{v.capitalize()}: {'; '.join(labels)}." for v, labels in by_verdict.items()))
    causes = {}
    for i in items:
        c = i.get("cause")
        if c and i["verdict"] != "exact":
            causes.setdefault((c["status"], c["summary"]), []).append(i["label"])
    cause_lines = [f"- **{'; '.join(labels)}** ({status}): {summary}" for (status, summary), labels in causes.items()]
    concl = ["| Conclusion | Test on our run | Result |", "| --- | --- | --- |"] + [
        f"| {c['text']} | {c['test']} | {c['result']}{'. ' + c['detail'] if c.get('detail') else ''} |" for c in R.get("claims", [])]
    L = json.loads((Path(notes).resolve().parent.parent / "session" / "ledger.json").read_text())
    session = (f"`{R['paper']['id']}/session/ledger.json` records the session that made the reproduction: {L['human_prompts']} prompts, "
               f"{L['assistant_responses']} responses, {L['tool_calls']} tool calls, {L['wall_clock_minutes']:.0f} min wall clock. ")
    body = "\n\n".join([
        f"## {P['title']} ({R['paper']['id']})", P["citation"], P["opening"],
        "### What came back\n" + table, review,
        "### The paper's conclusions\n" + "\n".join(concl) + "\n\n" + N["page"]["claims_line"],
        "### Not exact, and why\n" + "\n".join(cause_lines),
        "### Package\n" + P["package"], "### Run\n" + P["run"], "### Session\n" + session + P["session"]]) + "\n"
    Path(out).write_text(body)
    print(f"wrote {out} ({len(body.splitlines())} lines)")


if __name__ == "__main__":
    main(*sys.argv[1:4])
