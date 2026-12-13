# Public Repository and Confidentiality Guide

## What a public GitHub repository exposes

Everything committed to a public repository can be viewed, cloned, forked, indexed, and copied by other people. This includes source code, documentation, fixtures, commit history, branches, tags, releases, issues, and pull requests. Deleting a file in a later commit does not remove the earlier copy from Git history or from existing clones and forks.

## Keep these materials out of the public repository

- Original datasets, downloaded archives, extracted records, annotations, and derived record-level data.
- The Philippine holdout/test set and any private validation or evaluation records.
- Completed private dataset manifests if source selection or licensing notes are confidential.
- Generated split maps when record IDs, group IDs, or membership are confidential.
- Raw user submissions, uploaded images, URLs, local databases, logs, and backups.
- Trained model weights, checkpoints, private evaluation outputs, and unreleased artifacts.
- API keys, passwords, signing/HMAC keys, access tokens, private certificates, and account credentials.
- Internal notes, unpublished findings, reviewer feedback, and research decisions that the team has not approved for public release.

Keep restricted datasets outside the repository working tree whenever possible. The `.gitignore` rules are a guardrail against accidental commits, not an access-control or encryption mechanism. A file can still be force-added, copied into another tracked location, or exposed by a commit made before it was ignored.

## Dataset manifest

The committed `data/manifest.yaml` intentionally contains only generic source IDs and TODO values. Keep the actual dataset names and source metadata in a separate team-controlled location. A local file named `data/private_manifest.yaml` is ignored by the current `.gitignore`, but external private storage is preferable for genuinely restricted information.

Do not add the Philippine holdout records to `data/ph_test/` while working in a public checkout. The directory is ignored apart from its placeholder `.gitkeep`; that does not make the contents safe if someone force-adds them.

## Before every push or release

1. Inspect the staged changes, not just the working directory: run `git status --short` and review `git diff --cached --stat` and `git diff --cached`.
2. Check which files are tracked with `git ls-files`. Confirm that no data, split map, database, model artifact, local `.env`, secret, private note, or confidential source list is tracked.
3. Confirm local sensitive paths are ignored with `git check-ignore -v data/private_manifest.yaml data/ph_test/example.json splits/example.csv artifacts/example/model.joblib .env` (the example paths need not exist).
4. Search changed files for credentials and private identifiers. Do not paste real secrets into issues, pull requests, commit messages, or CI logs.
5. Review documentation and ownership files for names, assignments, dataset identities, unpublished methods, and internal decisions the team does not want public.
6. Review commit history, branches, tags, releases, issues, and pull requests—not only the current folder contents.

## If a secret or private dataset was already committed

Treat it as exposed. Revoke or rotate credentials immediately. Removing the file in a new commit is not sufficient; assess Git history cleanup and the impact on existing clones, forks, caches, and releases. For datasets, follow the dataset provider's terms and the team's institutional requirements before sharing or attempting redistribution.

## Public/private repository strategy

A public repository is suitable for the approved source code, contracts, generic interfaces, synthetic fixtures, tests, and documentation. Keep restricted data and genuinely confidential research details in a separate private repository or access-controlled storage. If the implementation plan, model choices, findings, or member-specific work assignments are not ready for public disclosure, keep the working repository private and publish a reviewed public copy later.
