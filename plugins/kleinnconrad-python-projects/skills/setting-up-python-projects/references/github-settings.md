# Repository settings after the first push

These settings change the repository for everyone. Name them to the user, show the command, and run it only on request.
Replace OWNER/REPO.

## Contents
- [Required check](#required-check)
- [Pull requests from workflows](#pull-requests-from-workflows)
- [Secrets](#secrets)
- [Dependabot](#dependabot)

## Required check

`CI passed` is the only status that branch protection of `main` needs; it stays the same when jobs are added.

```bash
gh api -X PUT repos/OWNER/REPO/branches/main/protection --input - <<'EOF'
{"required_status_checks": {"strict": false, "checks": [{"context": "CI passed"}]},
 "enforce_admins": false, "required_pull_request_reviews": null, "restrictions": null}
EOF
```

Leave it out when a workflow pushes to `main` directly, such as a pipeline that commits data: the required check would
block that push. Private repositories need a paid plan for branch protection.

## Pull requests from workflows

release-please, and review workflows that open pull requests, need "Allow GitHub Actions to create and approve pull
requests" (Settings, Actions, General). The default permission of the token stays read; the workflows ask for write in
their `permissions:` block.

```bash
gh api -X PUT repos/OWNER/REPO/actions/permissions/workflow -f default_workflow_permissions=read -F can_approve_pull_request_reviews=true
```

## Secrets

Every secret that the README lists is set as a repository secret. The user types the value at the prompt; it never
appears in the chat, in a file or in a command line.

```bash
gh secret set NAME --repo OWNER/REPO
```

## Dependabot

Version updates start from `.github/dependabot.yml` without any setting. Alerts about vulnerable dependencies are
separate:

```bash
gh api -X PUT repos/OWNER/REPO/vulnerability-alerts
```
