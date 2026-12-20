# test-2-copy installer and updater validation

## Scope and safety

This checklist applies only to `test-2-copy`. Use disposable QEMU virtual
disks only. Never run installer or disk-write tests on the user's laptop or
another physical disk.

The normal installer path is the Zenova guided free-space picker. The
**Advanced partitioning** button opens the separate Calamares manual editor.
The guided path must not shrink, format, move or replace existing Windows
partitions. It creates one new ext4 root partition only inside the selected
unallocated extent and reuses the existing FAT EFI System Partition without
formatting it.

## Current CI evidence

On commit `dabc781534cef4ef1944a98092241cb3bdc12253`, GitLab
`lint-and-validate` passed:
- 17 static security checks;
- 74 static Calamares/UEFI/free-space checks;
- WhiteSur icon-theme validation;
- 36 Python unit tests, including stale free extents, partition overlap,
  existing-partition changes, EFI capacity and root-only formatting.

These checks validate source/configuration and test doubles. They do not
prove the installer has safely written a real virtual disk or booted an
installed system.

## First ISO boot gate

1. Produce the ISO and retain its SHA-256 checksum and full build log.
2. Boot that exact ISO in QEMU with UEFI/OVMF.
3. Confirm the default live entry starts and GNOME reaches the live desktop.
4. Confirm the Zenova installer opens and lists the virtual disk.
5. Inspect the disk/free-space view and cancel before writes for the first
   smoke test.
6. Capture screenshots and the QEMU serial log.

Do not start the disk-write acceptance until this smoke test passes.

## Guided free-space disk-write acceptance

Create a disposable 500 GB GPT QEMU disk with:
- a 100 MiB FAT32 EFI System Partition;
- a 200 GB NTFS partition;
- the remaining capacity unallocated;
- deterministic placeholder files under `EFI/Microsoft`.

This fixture checks preservation; it is not a bootable Windows installation.

Before installation:
- Record the NTFS partition start, size and SHA-256 checksum.
- Record every file and checksum under `EFI/Microsoft`.
- Record all existing EFI files and `efibootmgr -v`.
- Take a VM snapshot.

In the normal Zenova installer:
1. Select the target disk.
2. Select only the displayed **Free space** extent.
3. Review the confirmation naming the disk and free-space capacity.
4. Confirm that the new ext4 root will be created only in that extent.
5. Confirm the existing EFI partition will be mounted at `/boot/efi` and
   will not be formatted, resized or replaced.
6. Proceed only if the plan contains no operation against existing NTFS,
   MSR, Recovery or EFI partitions.

After installation:
- Verify the new root partition occupies only the selected free extent.
- Verify the existing EFI partition is mounted at `/boot/efi` and remains
  unformatted.
- Verify NTFS partition geometry and SHA-256 are unchanged.
- Verify `EFI/Microsoft` and all pre-existing EFI files are byte-for-byte
  unchanged.
- Verify a separate firmware entry labelled **Zenova** exists and points to
  the Zenova EFI loader path.
- Remove the ISO and boot the installed Zenova disk.
- Repeat the installed-disk boot with Secure Boot enabled and disabled where
  supported by the test VM.

The fixture does not prove that Windows itself boots. It proves only that the
NTFS partition and its placeholder EFI files were preserved.

## Advanced partitioning

1. Open **Advanced partitioning**.
2. Confirm it launches the separate Calamares configuration.
3. Verify the manual partition editor is available.
4. Cancel and confirm no disk changes were made.

## Updater tests — deferred until after first ISO/QEMU boot

The online dock component channel is configured in `.github/workflows/publish-dock-update.yml` to publish versioned Debian packages to the `zenova-dock-update` GitHub prerelease. A fresh ISO installs the `zenova-dock-performance` 1.0.0 baseline package and the updated Zenova Update Manager. The updater checks the fixed GitHub release endpoint, requires the release asset's API-provided SHA-256 digest, downloads only the expected package URL, verifies the digest before elevation, and installs with APT `--no-remove`. The dock profile is delivered as a small Debian package and applied through the system dconf database; it does not replace the ISO or GNOME Shell extension. An older installed image that lacks this updated updater needs a one-time bootstrap (or installation from the refreshed ISO) before it can use the new component channel.

Additional online component-channel checks:
- Confirm the release workflow successfully publishes `zenova-dock-performance_1.0.1_all.deb` and the API exposes its SHA-256 digest.
- On a disposable installed VM with baseline version 1.0.0, check Zenova updates and confirm version 1.0.1 is offered.
- Change the asset digest or download URL in a test response and confirm installation is refused before administrator authentication.
- Install the valid package, verify the package version and effective dconf values, then log out/in and measure dock hover frame pacing.
- Confirm a second check reports the dock component as up to date.

1. Open Zenova Update Manager in an installed disposable VM.
2. Verify it starts without Python or GTK errors.
3. Check for updates and inspect the package plan and versions.
4. Confirm installation requires administrator authentication.
5. Use a local signed APT test repository and verify only reviewed upgrades
   are installed.
6. Verify unsigned or invalid repository metadata is rejected.
7. Change the simulated package plan after review and require a fresh review.
8. Verify transactions that would remove packages are blocked.

## Release gate

No production release or physical-disk installation is allowed until ISO
boot, guided installation, cancellation, partition preservation, EFI handling,
installed-system boot, updater, live-media integrity and desktop acceptance
have passed on the same commit. Record logs, screenshots, checksums and the
exact source commit.
