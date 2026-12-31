#!/usr/bin/env python3
"""Backfill fossil #140 using stored prompt text, without the source transcripts.

Run `python3 tools/backfill_session_ledgers.py` from any directory. This updates
all PMC ledgers, their Markdown logs, and already-published session pages.
"""

import json
import re

import session_page

# Match Paper2Repro PR #25's text classification. A skill invocation such as
# /paper2repro is a human prompt; a session-control command is not.
NOT_PROMPT = ("<local-command-", "<command-stdout>", "<task-notification>",
              "<bash-input>", "<bash-stdout>", "<bash-stderr>", "[Request interrupted")
SESSION_COMMANDS = {
    "add-dir", "agents", "clear", "compact", "config", "context", "cost", "doctor", "effort", "exit", "export",
    "fast", "help", "hooks", "ide", "login", "logout", "mcp", "memory", "model", "permissions", "release-notes",
    "resume", "rewind", "status", "statusline", "tasks", "theme", "usage", "vim",
}
COMMAND_NAME = re.compile(r"<command-name>/?([^<\s]+)</command-name>|^/([\w-]+)\s*$")
USER_HEADING = re.compile(r"^### User( \(sent mid-turn\))? · (.+)$", re.M)
PROMPT_SUMMARY = re.compile(r"^\| Human prompts \| [^\n]* \|$", re.M)


def event_role(row):
    text = row["text"].strip()
    if text.startswith("<task-notification>"):
        return "System notification"
    command = COMMAND_NAME.search(text)
    if not text or text.startswith(NOT_PROMPT) or (
        command and (command.group(1) or command.group(2)) in SESSION_COMMANDS
    ):
        return "Session event"
    return None


def correct(ledger, markdown):
    rows = ledger["prompts"]
    roles = [event_role(row) for row in rows]
    prompts = [row for row, role in zip(rows, roles) if role is None]
    events = [row for row, role in zip(rows, roles) if role is not None]
    fixed = dict(ledger, prompts=prompts, human_prompts=len(prompts),
                 mid_turn_prompts=sum(row["mid_turn"] for row in prompts),
                 system_notifications=ledger.get("system_notifications", 0) + roles.count("System notification"))
    if events:
        # Keep complete original records, including the timestamp and mid-turn
        # flag. The Markdown still shows every turn in its original order.
        fixed["non_human_prompt_rows"] = ledger.get("non_human_prompt_rows", []) + events
    if fixed == ledger:
        return ledger, markdown

    summary, marker, conversation = markdown.partition("\n## Conversation\n")
    headings = list(USER_HEADING.finditer(conversation))
    if len(headings) != len(rows) or any(
        (bool(heading[1]), heading[2]) != (row["mid_turn"], row["at"][:19].replace("T", " "))
        for heading, row in zip(headings, rows)
    ):
        raise ValueError("User headings do not align with the stored prompt rows")
    for heading, role in reversed(list(zip(headings, roles))):
        if role:
            conversation = (conversation[:heading.start()] + f"### {role} · {heading[2]}"
                            + conversation[heading.end():])
    if fixed["human_prompts"] != ledger["human_prompts"] or fixed["mid_turn_prompts"] != ledger["mid_turn_prompts"]:
        summary, n = PROMPT_SUMMARY.subn(
            f"| Human prompts | {fixed['human_prompts']} ({fixed['mid_turn_prompts']} sent mid-turn) |",
            summary,
        )
        if n != 1:
            raise ValueError("Expected one human prompt summary")
    if events:
        other_events = sum(event_role(row) == "Session event" for row in fixed["non_human_prompt_rows"])
        counts = (f"| System notifications (not prompts) | {fixed['system_notifications']} |\n"
                  f"| Other session events (not prompts) | {other_events} |")
        summary = PROMPT_SUMMARY.sub(lambda match: f"{match[0]}\n{counts}", summary)
    return fixed, summary + marker + conversation


def main():
    root = session_page.ROOT
    paths = sorted(root.glob("PMC*/session/ledger.json"))
    changes = []
    # Compute and validate every correction before changing any file.
    for path in paths:
        markdown_path = path.with_name("conversation.md")
        ledger = json.loads(path.read_text())
        markdown = markdown_path.read_text()
        try:
            fixed, log = correct(ledger, markdown)
        except ValueError as e:
            raise ValueError(f"{path}: {e}") from e
        changes.append((path, ledger, fixed, markdown, log))
    for path, ledger, fixed, markdown, log in changes:
        if fixed != ledger:
            path.write_text(json.dumps(fixed, indent=2, ensure_ascii=False) + "\n")
        if log != markdown:
            path.with_name("conversation.md").write_text(log)
        paper = path.parents[1]
        site = root / "site" / paper.name
        published_session = site / "session.html"
        if published_session.is_file():
            index = site / "index.html"
            for file, render in (
                (published_session, lambda _: session_page.session_page(paper)),
                (index, lambda previous: session_page.inject(previous, paper)),
            ):
                previous = file.read_text()
                page = render(previous)
                if page != previous:
                    file.write_text(page)
    print(f"{len(paths)} ledgers: {sum(fixed['human_prompts'] for _, _, fixed, _, _ in changes)} human prompts, "
          f"{sum(fixed['system_notifications'] for _, _, fixed, _, _ in changes)} system notifications")


if __name__ == "__main__":
    main()
