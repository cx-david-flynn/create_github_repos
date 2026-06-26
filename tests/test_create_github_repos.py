import subprocess

import create_github_repos as mod
from github import UnknownObjectException


def test_projects_argument_reads_repo_names_from_file(tmp_path):
    repo_file = tmp_path / "repos.txt"
    repo_file.write_text("repo-a\nrepo-b\n")

    project_names = mod.get_project_names(projects=[str(repo_file)])

    assert project_names == ["repo-a", "repo-b"]


def test_create_repositories_with_gh_auth(monkeypatch, capsys):
    calls = []

    def fake_run(command, capture_output=True, text=True, check=False):
            calls.append(command)
            if command[:3] == ["gh", "repo", "view"]:
                if command[-1] == "test-org/existing-repo":
                    return subprocess.CompletedProcess(command, 0, stdout='{"url": "https://example.com/existing-repo"}', stderr="")
                return subprocess.CompletedProcess(command, 1, stdout="", stderr="")
            return subprocess.CompletedProcess(command, 0, stdout='{"url": "https://example.com/new-repo"}', stderr="")
    monkeypatch.setattr(mod.subprocess, "run", fake_run)

    results = mod.create_repositories(
        "ignored-token",
        "test-org",
        ["existing-repo", "new-repo"],
        dry_run=False,
        use_gh_auth=True,
    )

    captured = capsys.readouterr().out
    assert results["skipped_existing"] == [{"name": "existing-repo"}]
    assert results["successful"] == [{"name": "new-repo", "url": "https://github.com/test-org/new-repo"}]
    assert "Using GitHub CLI credentials" in captured
    assert any(command[:2] == ["gh", "repo"] for command in calls)


class FakeRepo:
    def __init__(self, name):
        self.name = name
        self.html_url = f"https://example.com/{name}"


class FakeOrg:
    def __init__(self, existing_names):
        self.login = "test-org"
        self._existing_names = set(existing_names)
        self.created_names = []

    def get_repo(self, repo_name):
        if repo_name not in self._existing_names:
            raise UnknownObjectException(status=404, data={}, headers={})
        return FakeRepo(repo_name)

    def get_repos(self):
        return [FakeRepo(name) for name in sorted(self._existing_names)]

    def create_repo(self, **kwargs):
        name = kwargs["name"]
        self.created_names.append(name)
        return FakeRepo(name)


class FakeGithub:
    def __init__(self, token):
        self.token = token

    def get_organization(self, org_name):
        return FakeOrg(["existing-repo"])


def test_existing_repo_is_skipped_and_next_is_created(monkeypatch, capsys):
    monkeypatch.setattr(mod, "Github", FakeGithub)

    results = mod.create_repositories(
        "fake-token",
        "test-org",
        ["existing-repo", "new-repo"],
        dry_run=False,
    )

    captured = capsys.readouterr().out
    assert results["skipped_existing"] == [{"name": "existing-repo"}]
    assert results["successful"] == [{"name": "new-repo", "url": "https://example.com/new-repo"}]
    assert "Already exists" in captured
    assert "Created" in captured


def test_dry_run_lists_would_create_and_existing(monkeypatch, capsys):
    monkeypatch.setattr(mod, "Github", FakeGithub)

    results = mod.create_repositories(
        "fake-token",
        "test-org",
        ["existing-repo", "new-repo"],
        dry_run=True,
    )

    captured = capsys.readouterr().out
    assert results["skipped_existing"] == [{"name": "existing-repo"}]
    assert results["would_create"] == [{"name": "new-repo"}]
    assert "Would create" in captured
    assert "Already exists" in captured
