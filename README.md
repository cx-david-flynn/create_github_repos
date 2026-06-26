A way to rapidly create a series of repos to use for customer demos.

Creates public repositories in a specified GitHub organization.

Requirements:
    pip install PyGithub
    gh auth login  # optional, when using --use-gh-auth

Usage:
    python create_github_repos.py --token YOUR_GITHUB_TOKEN --org ORGANIZATION_NAME --projects repo1 repo2 repo3
    python create_github_repos.py --token YOUR_GITHUB_TOKEN --org ORGANIZATION_NAME --projects-file sample_projects.txt
    python create_github_repos.py --org ORGANIZATION_NAME --projects-file sample_projects.txt --use-gh-auth
    python create_github_repos.py --org ORGANIZATION_NAME --projects-file sample_projects.txt --use-gh-auth --dry-run
