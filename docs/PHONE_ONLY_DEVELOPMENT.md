# Phone-only development and remote builds

Zenova source work can continue from the GitHub repository using a mobile browser.
A physical Linux machine is not needed to edit documentation, review source,
write tests or prepare CI configuration. Actual ISO builds and boot tests still
need a remote Linux runner or a local computer.

## GitHub Actions billing lock

The GitHub Actions workflow remains in the repository, but the current account
lock prevents GitHub-hosted jobs from starting. Do not keep repeatedly
dispatching it while the account is locked.

## GitLab CI alternative

A GitLab pipeline is provided in `.gitlab-ci.yml`. It has two stages:
1. Validate shell scripts, desktop/security configuration, Python syntax and
   installer unit tests.
2. Build the Debian Trixie amd64 live ISO and publish the ISO plus SHA-256
   manifest as a short-lived pipeline artifact.

To try it from a phone:
1. Sign in or create a free account at https://gitlab.com.
2. Import the existing public repository
   https://github.com/Isaacog12/zenova-os using GitLab's GitHub import flow.
3. Keep the imported project public and enable GitLab-hosted runners if
   available to the project.
4. Open Build > Pipelines and start a pipeline on the imported `main` branch.
5. If validation passes, open the `build-iso` job and download its artifacts.

GitLab Free currently lists 400 shared-runner compute minutes per month.
GitLab may require payment-card verification before enabling shared runners
for a namespace; do not add a card or buy a plan just for this experiment.
Check the current account prompt first. A pipeline cannot run if the account
does not have access to a hosted runner or has exhausted its quota.

The build job uses the small x86-64 hosted runner and can fail if live-build
needs exceed the runner's available disk or memory. If it fails, preserve the
job log; do not interpret a failed remote build as proof the source is broken.

## Testing boundary

A successful pipeline artifact proves only that an ISO was produced and
checksummed. It does not prove that the ISO boots or that the installer is safe.
Boot and hardware testing still require a virtual machine or physical computer.
Never install this pre-alpha image on a real laptop or real disk.
