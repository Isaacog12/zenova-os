# Phone-only development and remote builds

Zenova source work can continue from the GitHub repository using a mobile browser.
A physical Linux machine is not needed to edit documentation, review source,
write tests or prepare CI configuration. Actual ISO builds and boot tests still
need a remote Linux runner or a local computer.

## GitHub Actions runner status

The GitHub Actions workflow is configured to validate the `test-2` branch.
Recent attempts failed before any job steps started, so they did not test the
source code. The ISO build job is deliberately gated behind an explicit
workflow-dispatch input and will not run on ordinary pushes. Do not repeatedly
request builds while the hosted runner is unavailable.

## GitLab CI alternative

A GitLab pipeline is provided in `.gitlab-ci.yml`. It has two stages:
1. Validate shell scripts, desktop/security configuration, Python syntax and
   installer unit tests from the GitHub `test-2` branch.
2. Build the Debian Trixie amd64 live ISO from the exact commit that passed
   validation. This job is manual and does not start automatically.

To try it from a phone:
1. Sign in to GitLab and import the public repository
   https://github.com/Isaacog12/zenova-os using GitLab's GitHub import flow.
2. Ensure the imported project contains the `test-2` branch and the
   `.gitlab-ci.yml` file.
3. Enable an eligible GitLab-hosted runner if the namespace has access to one.
4. Run a pipeline for the imported `test-2` branch.
5. Wait for the `validate` job to finish successfully.
6. Only when intentionally ready, click the manual `build-iso` job.

Runner availability, verification requirements and monthly compute quotas vary
by GitLab account and namespace. Do not add a payment card or buy a plan just
for this experiment. Read the current GitLab account prompt before enabling a
runner. A pipeline cannot run if the namespace has no eligible runner or has
exhausted its quota.

The build job uses a small x86-64 hosted runner and can fail if live-build
needs exceed the runner's available disk or memory. If it fails, preserve the
job log; do not interpret a failed remote build as proof the source is broken.

## Testing boundary

A successful validation job proves only that the configured static checks and
unit tests passed. A successful ISO build proves that an image was produced
and checksummed. Neither proves that the ISO boots or that the installer is
safe. Boot and hardware testing still require a virtual machine or physical
computer. Never install this pre-alpha image on a real laptop or real disk.
