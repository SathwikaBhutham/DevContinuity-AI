"""Build the fictional history in the demo repository on GitHub.

Safe to run again: work that already exists on GitHub is kept and skipped.
"""

import argparse
import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data/sample/customer-analytics"
PAUSE = 1.0


def run(*command, cwd=None, text=None, env=None, check=True):
    """Run a program and return its output, or stop with its error message."""
    environment = {**os.environ, **(env or {})}
    environment.pop("GITHUB_TOKEN", None)
    environment.pop("GH_TOKEN", None)
    result = subprocess.run(
        command, cwd=cwd, input=text, env=environment, capture_output=True,
        encoding="utf-8",
    )
    if check and result.returncode:
        raise SystemExit(f"Failed: {' '.join(command[:3])}\n{result.stderr.strip()}")
    return result


class DemoRepository:
    """Local copy of the demo repository, plus its issues and pull requests."""

    def __init__(self, name, folder, developers):
        self.name = name
        self.folder = folder
        self.developers = developers
        run("git", "clone", "--quiet", f"https://github.com/{name}.git", str(folder))
        self.git("config", "core.autocrlf", "false")
        self.git("config", "commit.gpgsign", "false")
        first = self.git("rev-list", "--max-parents=0", "origin/main").split()[-1]
        self.git("switch", "--quiet", "-C", "main", first)
        fields = "number,title,state"
        self.issues = {i["title"]: i for i in self.list("issue", fields)}
        self.pulls = {p["title"]: p for p in self.list("pr", fields + ",comments")}

    def git(self, *arguments, env=None):
        return run("git", *arguments, cwd=self.folder, env=env).stdout.strip()

    def gh(self, *arguments, text=None):
        return run("gh", *arguments, "--repo", self.name, text=text).stdout.strip()

    def list(self, kind, fields):
        found = self.gh(kind, "list", "--state", "all", "--limit", "200",
                        "--json", fields)
        return json.loads(found)

    def write(self, *arguments, text=None):
        """Change something on GitHub, slowly enough to respect its limits."""
        time.sleep(PAUSE)
        return self.gh(*arguments, text=text)

    def identity(self, developer, email, date):
        name = self.developers[developer]["name"]
        return {
            "GIT_AUTHOR_NAME": name, "GIT_COMMITTER_NAME": name,
            "GIT_AUTHOR_EMAIL": email, "GIT_COMMITTER_EMAIL": email,
            "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date,
        }

    def commit(self, step):
        for name, content in step["files"].items():
            path = self.folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content.encode())
        self.git("add", "--all")
        env = self.identity(step["author"], step["email"], step["date"])
        self.git("commit", "--quiet", "-m", step["message"], env=env)

    def push(self, branch):
        """Upload a branch unless GitHub already has these commits."""
        known = run("git", "merge-base", "--is-ancestor", branch, f"origin/{branch}",
                    cwd=self.folder, check=False)
        if known.returncode:
            self.git("push", "--quiet", "origin", branch)

    def issue(self, step):
        title = step["title"]
        if title not in self.issues:
            url = self.write("issue", "create", "--title", title,
                             "--body-file", "-", text=step["body"])
            self.issues[title] = {"number": number_from(url), "state": "OPEN"}
        return self.issues[title]["number"]

    def pull_request(self, step, body):
        title, branch = step["title"], step["slug"]
        self.git("switch", "--quiet", "-C", branch, "main")
        for commit in step["commits"]:
            self.commit(commit)
        self.push(branch)
        if title not in self.pulls:
            url = self.write("pr", "create", "--base", "main", "--head", branch,
                             "--title", title, "--body-file", "-", text=body)
            self.pulls[title] = {
                "number": number_from(url), "state": "OPEN", "comments": []
            }
        pull = self.pulls[title]
        for comment in step["comments"][len(pull["comments"]):]:
            self.write("pr", "comment", str(pull["number"]),
                       "--body-file", "-", text=comment)
        self.git("switch", "--quiet", "main")
        if step["merged_at"]:
            self.merge(step, pull)
        return pull["number"]

    def merge(self, step, pull):
        """Merge with the story's date. GitHub then marks the PR as merged."""
        developer = step["merged_by"]
        email = self.developers[developer]["emails"][0]
        message = f"Merge pull request #{pull['number']}: {step['title']}"
        self.git("merge", "--quiet", "--no-ff", "-m", message, step["slug"],
                 env=self.identity(developer, email, step["merged_at"]))
        self.push("main")
        for _ in range(30):
            if pull["state"] == "MERGED":
                return
            time.sleep(PAUSE)
            answer = self.gh("pr", "view", str(pull["number"]), "--json", "state")
            pull["state"] = json.loads(answer)["state"]
        raise SystemExit(f"GitHub has not marked PR #{pull['number']} as merged yet. "
                         "Run the script again.")

    def close_issue(self, title):
        number = str(self.issues[title]["number"])
        state = json.loads(self.gh("issue", "view", number, "--json", "state"))
        if state["state"] == "OPEN":
            self.write("issue", "close", number)


def number_from(url):
    return int(url.rstrip("/").rsplit("/", 1)[-1])


def build(repository, steps):
    """Replay the whole story and return the GitHub number of each item."""
    numbers = {"issues": {}, "pull_requests": {}}
    for position, step in enumerate(steps, start=1):
        kind = step["type"]
        label = step.get("title") or step["message"]
        print(f"[{position}/{len(steps)}] {kind}: {label}", flush=True)
        if kind == "commit":
            repository.commit(step)
            repository.push("main")
        elif kind == "issue":
            numbers["issues"][step["slug"]] = repository.issue(step)
        else:
            body = re.sub(
                r"\{issue:([\w-]+)\}",
                lambda match: f"#{numbers['issues'][match[1]]}",
                step["body"],
            )
            number = repository.pull_request(step, body)
            numbers["pull_requests"][step["slug"]] = number
    for step in steps:
        if step.get("closed_by"):
            repository.close_issue(step["title"])
    return numbers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True, help="owner/name")
    name = parser.parse_args().repository
    if not name.endswith("-demo"):
        parser.error("the repository name must end with -demo")

    history = json.loads((DATA / "history.json").read_text(encoding="utf-8"))
    print(f"This will add fictional history to {name} on GitHub.")
    if input("Type the repository name to continue: ").strip() != name:
        raise SystemExit("Cancelled. Nothing was changed.")

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        repository = DemoRepository(name, Path(folder) / "demo", history["developers"])
        numbers = build(repository, history["steps"])
    target = DATA / "github_numbers.json"
    target.write_text(json.dumps(numbers, indent=2) + "\n", encoding="utf-8")
    print(f"Done. Numbers saved to {target.name}.")


if __name__ == "__main__":
    main()
