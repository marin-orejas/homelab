#!/usr/bin/env python3
"""Usage:
  commit_text.py --commit-msg FILE
  commit_text.py --pr-title TITLE
  commit_text.py --range BASE..TIP
  commit_text.py --test
"""

import os
import re
import subprocess
import sys

TYPES = ("feat", "fix", "refactor", "test", "docs", "build", "ci", "chore")
COMMIT_MAX = 72
PR_TITLE_MAX = 66
BODY_MAX_LINES = 3

SUBJECT_RE = re.compile(r"^(?P<type>[a-z]+)\((?P<scope>[a-z0-9-]+)\)(?P<bang>!?): (?P<desc>.*)$")
GIT_OWN = re.compile(r'^(?:Merge |Revert ")')
SQUASH_SUFFIX = re.compile(r" \(#\d+\)$")
TRAILER_RE = re.compile(r"^[A-Za-z][A-Za-z0-9-]*: \S")
ATTRIBUTION = re.compile(r"(?im)^co-authored-by:|generated with|\U0001F916")
VAGUE = re.compile(r"^(?:wip|changes?|misc|stuff|update files?|update code|fix (?:bugs?|stuff|it|things))\b",
                   re.IGNORECASE)
NOT_ED = {"embed", "seed", "speed", "need", "feed", "shed", "bleed", "breed", "proceed", "exceed", "succeed"}
VERBS = {
    "add", "remove", "fix", "change", "move", "rename", "replace", "update", "use", "drop", "make", "set",
    "show", "run", "build", "cover", "describe", "document", "bump", "pin", "enable", "disable", "allow",
    "block", "create", "delete", "keep", "check", "lint", "start", "stop", "split", "merge", "mark", "list",
    "read", "write", "test", "handle", "support", "improve", "clean", "return", "store", "load", "send",
    "open", "close", "link", "skip", "reject", "accept", "require", "ignore", "count", "take", "give", "put",
    "sort", "wrap", "catch", "match", "cache", "render", "parse", "format", "scan", "guard", "deny", "ask",
    "protect", "sign", "release", "tag", "publish", "deploy", "install", "upgrade", "migrate", "log", "track",
    "map", "expose", "hide", "limit", "raise", "lower", "reduce", "increase", "extract", "rewrite", "correct",
    "clarify", "explain", "align", "switch", "restore", "revert", "retry", "refactor", "simplify", "extend",
    "generate", "validate", "verify", "configure", "introduce", "flag", "name", "trim",
}


def first_word_problem(desc):
    word = desc.split(" ", 1)[0].lower()
    if word.endswith("ed") and word not in NOT_ED:
        return f'"{word}" is past tense: use the imperative, e.g. "add", not "added"'
    for cut in (1, 2):
        if word.endswith("s") and not word.endswith("ss") and word[:-cut] in VERBS:
            return f'"{word}" is third person: use the imperative, e.g. "{word[:-cut]}"'
    return None


def subject_problems(subject, limit=COMMIT_MAX):
    if GIT_OWN.match(subject):
        return []
    problems = []
    match = SUBJECT_RE.match(subject)
    if not match:
        problems.append('it must be "<type>(<scope>): <description>", e.g. "feat(api): add the login endpoint"')
    else:
        desc = match.group("desc")
        if match.group("type") not in TYPES:
            problems.append(f'the type "{match.group("type")}" is not one of: {", ".join(TYPES)}')
        if not re.match(r"[a-z]", desc):
            problems.append("the description starts with a lowercase verb, e.g. add, fix, remove")
        elif len(desc.split()) < 2:
            problems.append("the description says what changes, in more than one word")
        else:
            problem = first_word_problem(desc)
            if problem:
                problems.append(problem)
        if VAGUE.match(desc):
            problems.append("the description is vague: say what changes, in the project's words")
    if len(subject) > limit:
        problems.append(f"it has {len(subject)} characters, at most {limit}")
    if subject.endswith("."):
        problems.append("it ends with a period")
    if ";" in subject:
        problems.append("it has a semicolon: two changes need two commits")
    if not subject.isascii():
        problems.append("it must be plain ASCII English")
    return problems


def message_lines(raw):
    lines = []
    for line in raw.split("\n"):
        if line.startswith("# ------------------------ >8 ------------------------"):
            break
        if not line.startswith("#"):
            lines.append(line.rstrip())
    while lines and not lines[-1]:
        lines.pop()
    while lines and not lines[0]:
        lines.pop(0)
    return lines


def message_problems(raw):
    lines = message_lines(raw)
    if not lines:
        return ["the message is empty"]
    subject, rest = lines[0], lines[1:]
    problems = [f"subject: {p}" for p in subject_problems(subject)]
    if ATTRIBUTION.search(raw):
        problems.append("no Co-Authored-By, tool names or other attribution lines")
    if GIT_OWN.match(subject):
        return problems + [f"line {n} has more than {COMMIT_MAX} characters"
                           for n, line in enumerate(lines, 1) if len(line) > COMMIT_MAX]
    if not rest:
        return problems
    if rest[0]:
        problems.append("a blank line goes between the subject and the body")
    paragraphs = [p for p in "\n".join(rest).split("\n\n") if p.strip()]
    if paragraphs and all(TRAILER_RE.match(line) for line in paragraphs[-1].split("\n")):
        paragraphs = paragraphs[:-1]
    body = [line for p in paragraphs for line in p.split("\n") if line.strip()]
    if len(body) > BODY_MAX_LINES:
        problems.append(f"the body has {len(body)} lines: at most {BODY_MAX_LINES} sentences, one per line")
    for line in body:
        if len(line) > COMMIT_MAX:
            problems.append(f"a body line has {len(line)} characters, at most {COMMIT_MAX}")
        if re.match(r"^\s*(?:[-*+] |\d+[.)] |#)", line):
            problems.append("the body is plain sentences: no lists or headings")
        if ";" in line:
            problems.append("the body has a semicolon: write two sentences")
        if "`" in line or "**" in line:
            problems.append("the body has no Markdown")
    return problems


def range_problems(spec):
    base, _, tip = spec.partition("..")
    revs = [f"{base}..{tip}"] if base.strip("0") else [tip]
    out = subprocess.run(["git", "log", "--no-merges", "--format=%h%x00%B%x01", *revs],
                         capture_output=True, text=True, check=True).stdout
    problems = []
    for entry in filter(str.strip, out.split("\x01")):
        sha, message = entry.strip("\n").split("\x00", 1)
        subject = message.split("\n", 1)[0]
        if SQUASH_SUFFIX.search(subject):
            message = SQUASH_SUFFIX.sub("", subject) + message[len(subject):]
        problems += [f"{sha}: {p}" for p in message_problems(message)]
    return problems


GOOD = [
    "feat(backend): add the User entity and migration",
    "fix(backend): take pole from qualifying, not from the grid",
    "refactor(checks): drop the comments",
    "test(backend): cover GET /api/me without a token",
    "docs(roadmap): mark storage done",
    "build(android): add the version catalog",
    "ci(github): build and test each pull request to main",
    "chore(repo): count SQL in the GitHub languages bar",
    "docs(readme): correct the port",
    "feat(backend)!: remove the v1 endpoints\n\nClients call /api/v2 instead.",
    "fix(api): return 404 for a missing user\n\nThe old 500 hid the real cause.\n\nJira: PIT-21",
    'Revert "feat(api): add the login endpoint"\n\nThis reverts commit 1a2b3c4.',
    "Merge branch 'main' into feat/12-login",
]

BAD = [
    "Update README.md",
    "feat: add login",
    "feat(backend): Add login",
    "feat(backend): add login.",
    "feat(backend): added login",
    "feat(backend): adds login",
    "fix(app): fix stuff",
    "feat(backend): add login; fix tests",
    "feature(backend): add login",
    "feat(Backend): add login",
    "feat(backend): wip",
    "feat(backend): add a very long description that goes on and on past the limit",
    "feat(api): add login\nThe body needs a blank line first.",
    "feat(api): add login\n\n- a list item",
    "feat(api): add login\n\nOne.\nTwo.\nThree.\nFour.",
    "feat(api): add login\n\nCo-Authored-By: Someone <someone@example.com>",
]


def self_test():
    failed = 0
    for message in GOOD:
        problems = message_problems(message)
        if problems:
            failed += 1
            print(f"FAIL good message rejected: {message.splitlines()[0]!r}: {problems}")
    for message in BAD:
        if not message_problems(message):
            failed += 1
            print(f"FAIL bad message accepted: {message.splitlines()[0]!r}")
    title = "feat(api): add the login endpoint and the session cookie for new users"
    if len(title) <= PR_TITLE_MAX or not subject_problems(title, PR_TITLE_MAX):
        failed += 1
        print("FAIL a PR title over 66 characters was accepted")
    print(f"commit_text: {len(GOOD) + len(BAD) + 1 - failed} passed, {failed} failed")
    return 1 if failed else 0


def report(problems, where):
    if not problems:
        return 0
    annotate = os.environ.get("GITHUB_ACTIONS") == "true"
    print(f"{where} breaks the commit rules (docs/workflow.md, Commits):", file=sys.stderr)
    for problem in problems:
        print(f"::error title={where}::{problem}" if annotate else f"  {problem}", file=sys.stderr)
    return 1


def main(argv):
    if argv[1:] == ["--test"]:
        return self_test()
    if len(argv) == 3 and argv[1] == "--commit-msg":
        with open(argv[2], encoding="utf-8") as fh:
            return report(message_problems(fh.read()), "commit message")
    if len(argv) == 3 and argv[1] == "--pr-title":
        return report(subject_problems(argv[2], PR_TITLE_MAX), "PR title")
    if len(argv) == 3 and argv[1] == "--range":
        return report(range_problems(argv[2]), "pushed commits")
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
