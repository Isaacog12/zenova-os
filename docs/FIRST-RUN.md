# Zenova first-run CI procedure

This is the required first-run sequence for the development branch named in
`.zenova-ci.env`. Keep feature work frozen until CI has run on the exact
commit mirrored to the GitHub and (if enabled) GitLab repositories.

## Before starting

1. Push the exact intended development-branch commit to your GitHub repository.
2. If using GitLab, mirror/push that same branch to your GitLab project.
3. Confirm both branch refs point to the exact commit you intend to test.
3. Open the repository's **Actions** tab. If GitHub reports that Actions are
   disabled or billing is blocked, resolve that account/repository issue first.
   A run that fails before a runner starts is not a validation result.

## Required job order

### 1. Validate (automatic, cheap)

- Push the branch to trigger **Zenova staged acceptance pipeline**.
- On push, only the **Lint and validate (fast source gate)** job runs.
- It checks shell syntax, Python compilation, YAML, desktop/security/installer
  rules, source/install parity, icon validation, and Python unit tests.
- Expected runtime: **about 2–5 minutes** on a normal GitHub-hosted runner.
- Required result: the validation job must reach **completed / success** and
  have a validation log and test report. If it fails, stop here and fix that
  failure before building an ISO.

A queued or failed-before-run workflow with no runner steps/logs does not count
as a completed validation run.

### 2. Build the production ISO (manual)

Only after Stage 1 succeeds:

1. In **Actions**, select **Zenova staged acceptance pipeline**.
2. Select **Run workflow** and choose branch `test-2-copy`.
3. Start the workflow manually.
4. Confirm both the validation job and **Build and publish production ISO
   (manual only)** succeed.
5. Open the successful run and record its numeric **run ID**. Confirm it
   published the artifact named `zenova-production-iso`.

Expected runtime: **about 25–60 minutes**, depending on package mirror speed,
runner performance, and whether live-build can reuse cached packages. The ISO
artifact is retained for **7 days**.

Do not start QEMU if the build failed, the artifact is missing, or its checksum
verification fails.

### 3. Run QEMU acceptance (manual, artifact-gated)

Only after Stage 2 succeeds:

1. In **Actions**, select **Zenova QEMU acceptance**.
2. Select **Run workflow** on branch `test-2-copy`.
3. Enter the successful ISO build's numeric run ID in
   `iso_build_run_id`.
4. Start the workflow.

Before launching QEMU, the workflow verifies that the supplied run:
- belongs to this repository and branch, and matches the exact QEMU source commit;
- was manually dispatched from `build-live-image.yml`;
- completed with a successful conclusion; and
- contains the `zenova-production-iso` artifact with a valid SHA-256 file.

It then derives the test-only ISO from that exact production artifact and runs
the 500 GB disk-preservation and Secure Boot ON/OFF acceptance matrix.

Expected runtime: **about 60–180 minutes** (the workflow timeout is 240
minutes). VM performance, ISO extraction, full Calamares installation, and
Secure Boot boot checks can extend the run. Inspect the uploaded QEMU logs,
checksums, screenshots, and job summary; a successful workflow is required
before treating those acceptance requirements as verified.

## What runs automatically

| Trigger | Work performed |
|---|---|
| Push to a matching branch/path | Cheap validation job only |
| Pull request to `test-2-copy` | Cheap validation job only (subject to branch isolation) |
| Manual dispatch of the staged pipeline | Validation, then production ISO build and artifact upload |
| Manual dispatch of QEMU acceptance | Artifact verification, test-only ISO preparation, then QEMU matrix |

The ISO build and QEMU workflow do not run on push. QEMU cannot build an ISO
itself and cannot proceed without the successful manual ISO-build artifact.

## Acceptance status discipline

- **Validation passed** means the source gate passed; it does not prove the ISO
  boots or the installer is safe.
- **ISO build passed** means the production image was built and audited; it
  does not prove installation or Secure Boot boot.
- **QEMU passed** means the recorded VM checks passed for that artifact. It
  does not prove Windows bootability from the fixture disk, and it does not
  authorize testing on a physical laptop.
- Keep the physical laptop untouched. All installation and boot acceptance is
  performed in disposable QEMU virtual machines.
