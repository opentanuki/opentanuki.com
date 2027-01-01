"""Plan a Pages deployment from the last successful main-branch publication."""

import datetime as dt
import hashlib
import json
import os
import subprocess
from pathlib import Path


def catalogue_key():
    # The homepage and source assets are overlaid independently. Shared layouts affect every page.
    tree = subprocess.check_output(["git", "ls-files", "--stage", "--", "content", "tools",
                                    "assets/algorithm-cards.js", "manifesto.md", "site.yml", "package.json", "package-lock.json", ":(exclude)tools/home.py"])
    return hashlib.sha256(tree).hexdigest()


def api(path):
    repo = os.environ["GITHUB_REPOSITORY"]
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{repo}/actions/{path}"]))


def previous():
    """Find a still available archive from this workflow. Ignore PRs, failures and skipped refreshes."""
    for artifact in api("artifacts?per_page=100")["artifacts"]:
        run = artifact.get("workflow_run") or {}
        if (artifact["expired"] or not artifact["name"].startswith("pages-") or run.get("head_branch") != "main"
                or str(run.get("head_repository_id")) != os.environ["GITHUB_REPOSITORY_ID"]):
            continue
        info = api(f'runs/{run["id"]}')
        if (info["path"] == ".github/workflows/pages.yml" and info["conclusion"] == "success"
                and info["event"] in ("push", "workflow_dispatch", "schedule")):
            return artifact
    return None


def plan(event, key, prior, sha, dependencies):
    prefix = f"pages-{key}-"
    same = prior and prior["name"].startswith(prefix)
    if same and event == "push":
        return dict(mode="home", artifact=prior["name"], run=prior["workflow_run"]["id"])
    refs = dependencies()
    fingerprint = hashlib.sha256(json.dumps(refs, sort_keys=True).encode()).hexdigest()
    name = prefix + fingerprint
    if same and event == "schedule" and prior["name"] == name:
        # Renew the archive periodically even when no catalogue data changes.
        created = dt.datetime.fromisoformat(prior["created_at"].replace("Z", "+00:00"))
        if sha == prior["workflow_run"]["head_sha"] and dt.datetime.now(dt.timezone.utc) - created < dt.timedelta(days=14):
            return dict(mode="skip")
        return dict(mode="home", artifact=name, run=prior["workflow_run"]["id"])
    return dict(mode="build", artifact=name, **refs)


def revisions():
    refs = {}
    for name in ("database", "proof-graphs", "circuit-graph"):
        repo = f"https://github.com/opentanuki/{name}.git"
        refs[name.replace("-", "_")] = subprocess.check_output(
            ["git", "ls-remote", "--exit-code", repo, "refs/heads/main"], text=True).split()[0]
    return refs


if __name__ == "__main__":
    result = plan(os.environ["GITHUB_EVENT_NAME"], catalogue_key(), previous(), os.environ["GITHUB_SHA"], revisions)
    print(result)
    with Path(os.environ["GITHUB_OUTPUT"]).open("a") as out:
        for key, value in result.items():
            print(f"{key}={value}", file=out)
