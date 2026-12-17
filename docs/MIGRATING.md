# Migrating Zenova to another GitHub account

This repository is designed to be portable. The development branch is set once
in `.zenova-ci.env`; do not duplicate the branch name in workflow files,
scripts or documentation.

## 1. Copy the repository and every branch

Use a machine with Git installed. Replace the source and destination URLs with
the actual repository URLs:

    git clone --bare SOURCE_URL zenova-os.git
    cd zenova-os.git
    git push --mirror DESTINATION_URL
    cd ..
    rm -rf zenova-os.git

A mirror push copies all refs (branches and tags), not just the default branch.
If the destination repository already has commits, back it up first: mirror
push updates and deletes destination refs to match the source.

Verify the isolated branch exists at the destination:

    git ls-remote --heads DESTINATION_URL

Confirm the branch named by `.zenova-ci.env` is present. Do not change the
default branch to the development branch unless you deliberately want that.

## 2. Enable GitHub Actions

1. Open the destination repository.
2. Select **Settings → Actions → General**.
3. Under Actions permissions, allow the required actions.
4. Under Workflow permissions, keep **Read repository contents** sufficient
   for stage-a validation.
5. Open **Actions** and enable workflows if GitHub prompts you.

The workflow uses `github.repository` context through checkout and does not
embed an owner or repository name. It only performs work on the branch declared
in `.zenova-ci.env`; pushes to other branches are skipped.

## 3. Variables and secrets

Stage-a validation requires no repository variables or secrets.

Later publishing stages support configurable values. Set these only when
those stages are enabled:

| Name | Type | Purpose | Development default |
|---|---|---|---|
| `ZENOVA_APT_REPO_URL` | Variable | APT repository base URL | Empty; local unsigned test repository |
| `ZENOVA_APT_SIGNING_KEY` | Secret | ASCII-armored private signing key | Empty; CI creates a throwaway test key |
| `ZENOVA_APT_KEY_ID` | Variable | Signing key fingerprint/ID | Generated test key |
| `ZENOVA_RELEASE_CHANNEL` | Variable | Stable or beta | `beta` |
| `ZENOVA_BRANCH` | Variable | Optional branch override for release tooling | `.zenova-ci.env` remains authoritative for stage isolation |

Never store a private signing key in the repository or an Actions variable.
Production releases must use a protected Actions environment and a dedicated
signing secret. The unsigned/local repository is only for disposable CI tests.

## 4. Run the first validation

1. Open **Actions → Zenova staged acceptance pipeline**.
2. Select **Run workflow**.
3. Choose the branch named in `.zenova-ci.env`.
4. Start the workflow and open the **Lint and validate (stage a)** job.
5. A passing job must show all script syntax checks, desktop/security static
   validation, Python compilation, storage-source parity and unit tests passing.
6. Download the `zenova-stage-a-diagnostics` artifact even when the job fails.

The ISO build is deliberately not part of stage a. Do not build or install an
ISO until the subsequent boot, installer, partition-preservation, update and
desktop screenshot acceptance jobs have been implemented and passed.

## 5. When CI fails: prepare a handoff

Download the failed job log and the test-report artifact. Save them locally,
then run:

    bash scripts/collect-failure.sh failed-job.log test-report.txt

Copy the output's **last 200 CI log lines** and the complete test report and
paste them into the project conversation. Include the failing job name, run
URL, branch and commit SHA. The workflow retains logs, reports and screenshots
as artifacts with `if: always()`, including on failure.

## 6. GitLab mirror

If GitLab is also used, configure it as a mirror of the destination GitHub
repository. The GitLab pipeline checks out its own mirrored commit; it does
not clone a hard-coded GitHub owner/repository. Set the same development branch
in the mirrored `.zenova-ci.env` file.
