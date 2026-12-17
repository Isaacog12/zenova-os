# Building Zenova development images

The active redesign branch is declared once in `.zenova-ci.env`. The
repository is portable across GitHub owners and repository names. Do not push
this work to `main` or the original `test-2` branch.

The current image is experimental. It is not a production installer or stable
OS release. The selected desktop architecture is GNOME Shell + Mutter.

## Stage-a validation

Run:

    bash scripts/validate-ci.sh

The GitHub Actions workflow performs the same checks on the branch declared in
`.zenova-ci.env`, caches APT archives, frees removable preinstalled runner
space and always uploads diagnostics. Static validation is not runtime proof.

## CI stages and release gate

The pipeline is being built in acceptance order: source validation, boot-to-
installer, free-space installation and dual boot, GNOME desktop, custom shell
components, update/app-update, then full acceptance. ISO production must remain
gated until the runtime acceptance suite has passed on the same commit.

A runner failure before job steps start is infrastructure/startup failure, not
a passing test and not evidence that source validation ran.

## Safe test policy

- Use disposable QEMU disks only; never test experimental partitioning against
  a physical laptop disk.
- The required dual-boot fixture is a 500 GB virtual disk with a 200 GB NTFS
  Windows partition and the remainder unallocated.
- Record pre-install and post-install hashes of the Windows partition.
- Record EFI System Partition contents before/after and verify it was not
  reformatted.
- Capture each installer step and desktop acceptance surface.
- Do not describe a feature as complete without evidence from the same commit.

## Current installer limitation

Calamares is retained as the installer framework, but its complete install and
dual-boot flows have not passed QEMU validation. The Python storage planner is
read-only; it does not partition, format, copy the OS or install GRUB. Do not
install this pre-alpha image on a physical disk.

## Failure handoff

When a job fails, download its job log and test report, then run:

    bash scripts/collect-failure.sh failed-job.log test-report.txt

Paste the output (last 200 log lines plus the full test report), job name, run
URL, branch and commit SHA into the project conversation. Diagnostics are
uploaded even when a CI step fails.
