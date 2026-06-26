#!/usr/bin/env python3
"""
GitHub Repository Creator Script

Creates public repositories in a specified GitHub organization.

Requirements:
    pip install PyGithub
    gh auth login  # optional, when using --use-gh-auth

Usage:
    python create_github_repos.py --token YOUR_GITHUB_TOKEN --org ORGANIZATION_NAME --projects repo1 repo2 repo3
    python create_github_repos.py --token YOUR_GITHUB_TOKEN --org ORGANIZATION_NAME --projects-file sample_projects.txt
    python create_github_repos.py --org ORGANIZATION_NAME --projects-file sample_projects.txt --use-gh-auth
    python create_github_repos.py --org ORGANIZATION_NAME --projects-file sample_projects.txt --use-gh-auth --dry-run
"""

import argparse
import os
import subprocess
import sys
from github import Github, GithubException, UnknownObjectException


def get_project_names(projects=None, projects_file=None):
    if projects:
        resolved_names = []
        for item in projects:
            if os.path.isfile(item):
                with open(item, "r") as f:
                    resolved_names.extend(line.strip() for line in f if line.strip())
            else:
                resolved_names.append(item)
        return resolved_names

    if projects_file:
        try:
            with open(projects_file, "r") as f:
                return [line.strip() for line in f if line.strip()]
        except FileNotFoundError:
            print(f"Error: File not found: {projects_file}")
            sys.exit(1)

    return []


def get_org_client(token=None, use_gh_auth=False):
    if use_gh_auth:
        print("Using GitHub CLI credentials")
        return None

    if not token:
        raise ValueError("A GitHub token is required unless --use-gh-auth is provided")

    gh = Github(token)
    return gh.get_organization(token)


def create_repositories(token, org_name, project_names, dry_run=False, use_gh_auth=False):
    """
    Create public repositories in the specified GitHub organization.

    Args:
        token (str): GitHub personal access token
        org_name (str): Organization name
        project_names (list): List of repository names to create

    Returns:
        dict: Results with created repos and any errors
    """
    try:
        if use_gh_auth:
            print("Using GitHub CLI credentials")
            org_name_for_display = org_name
            org = None
        else:
            if not token:
                raise ValueError("A GitHub token is required unless --use-gh-auth is provided")

            gh = Github(token)
            org = gh.get_organization(org_name)
            org_name_for_display = org.login

        print(f"Connected to GitHub organization: {org_name_for_display}")
        action = "Would create" if dry_run else "Creating"
        print(f"{action} {len(project_names)} repository(ies)...\n")

        results = {
            "successful": [],
            "failed": [],
            "skipped_existing": [],
            "would_create": []
        }

        for repo_name in project_names:
            if use_gh_auth:
                try:
                    check = subprocess.run(
                        ["gh", "repo", "view", f"{org_name}/{repo_name}"],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    if check.returncode == 0:
                        results["skipped_existing"].append({"name": repo_name})
                        print(f"ℹ Already exists: {repo_name}")
                        continue
                except FileNotFoundError:
                    results["failed"].append({"name": repo_name, "error": "gh CLI not found"})
                    print(f"✗ Failed to check {repo_name}: gh CLI not found\n")
                    continue

                if dry_run:
                    results["would_create"].append({"name": repo_name})
                    print(f"• Would create: {repo_name}\n")
                    continue

                try:
                    create_result = subprocess.run(
                        ["gh", "repo", "create", f"{org_name}/{repo_name}", "--public", "--confirm"],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    if create_result.returncode == 0:
                        results["successful"].append({"name": repo_name, "url": f"https://github.com/{org_name}/{repo_name}"})
                        print(f"✓ Created: {repo_name}")
                        print(f"  URL: https://github.com/{org_name}/{repo_name}\n")
                    else:
                        results["failed"].append({"name": repo_name, "error": create_result.stderr.strip() or create_result.stdout.strip()})
                        print(f"✗ Failed to create {repo_name}: {create_result.stderr.strip() or create_result.stdout.strip()}\n")
                except FileNotFoundError:
                    results["failed"].append({"name": repo_name, "error": "gh CLI not found"})
                    print(f"✗ Failed to create {repo_name}: gh CLI not found\n")
                continue

            try:
                repo = org.get_repo(repo_name)
                results["skipped_existing"].append({
                    "name": repo_name
                })
                print(f"ℹ Already exists: {repo_name}")
                print(f"  URL: {repo.html_url}\n")

            except UnknownObjectException:
                if dry_run:
                    results["would_create"].append({
                        "name": repo_name
                    })
                    print(f"• Would create: {repo_name}\n")
                    continue

                try:
                    repo = org.create_repo(
                        name=repo_name,
                        description="",
                        private=False,  # Public repository
                        auto_init=False  # Don't auto-initialize with README
                    )

                    results["successful"].append({
                        "name": repo_name,
                        "url": repo.html_url
                    })
                    print(f"✓ Created: {repo_name}")
                    print(f"  URL: {repo.html_url}\n")
                except GithubException as e:
                    results["failed"].append({
                        "name": repo_name,
                        "error": str(e)
                    })
                    print(f"✗ Failed to create {repo_name}: {e}\n")

            except GithubException as e:
                results["failed"].append({
                    "name": repo_name,
                    "error": str(e)
                })
                print(f"✗ Failed to check {repo_name}: {e}\n")

        # Summary
        print("\n" + "="*60)
        if dry_run:
            print(
                f"Summary: {len(results['would_create'])} would create, "
                f"{len(results['skipped_existing'])} already existed, "
                f"{len(results['failed'])} failed"
            )
        else:
            print(
                f"Summary: {len(results['successful'])} successful, "
                f"{len(results['skipped_existing'])} already existed, "
                f"{len(results['failed'])} failed"
            )

        if results["failed"]:
            print("\nFailed repositories:")
            for failed in results["failed"]:
                print(f"  - {failed['name']}: {failed['error']}")

        return results

    except GithubException as e:
        print(f"Error: Failed to authenticate or access organization: {e}")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Create public GitHub repositories in an organization from either a list of names or a file, using a token or gh CLI auth",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python create_github_repos.py --token ghp_xxxxx --org my-org --projects repo1 repo2 repo3
  python create_github_repos.py --token ghp_xxxxx --org my-org --projects-file sample_projects.txt
  python create_github_repos.py --org my-org --projects-file sample_projects.txt --use-gh-auth
  python create_github_repos.py --org my-org --projects-file sample_projects.txt --use-gh-auth --dry-run
        """
    )

    parser.add_argument(
        "--token",
        help="GitHub personal access token (or set GITHUB_TOKEN environment variable)"
    )
    parser.add_argument(
        "--org",
        required=True,
        help="GitHub organization name"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview repositories that would be created and those that already exist without creating anything"
    )
    parser.add_argument(
        "--use-gh-auth",
        action="store_true",
        help="Use the authenticated GitHub CLI (gh) credentials instead of a personal access token"
    )

    # Create mutually exclusive group for input method
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        "--projects",
        nargs="+",
        help="Space-separated list of repository names (e.g., repo1 repo2 repo3)"
    )
    input_group.add_argument(
        "--projects-file",
        type=str,
        help="Path to file with one repository name per line"
    )

    args = parser.parse_args()

    # Get project names from either command line or file
    project_names = get_project_names(projects=args.projects, projects_file=args.projects_file)

    if not project_names:
        print("Error: No project names provided")
        sys.exit(1)

    if not args.token and not args.use_gh_auth:
        print("Error: provide --token or use --use-gh-auth")
        sys.exit(1)

    # Create repositories
    create_repositories(args.token, args.org, project_names, dry_run=args.dry_run, use_gh_auth=args.use_gh_auth)


if __name__ == "__main__":
    main()
