#!/usr/bin/env bash
# Validate the real Calamares configuration and safe UEFI install contract.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
python3 - <<'PY'
from pathlib import Path
import sys
import yaml

failures = []
checks = 0
def need(label, condition, fix):
    global checks
    checks += 1
    if not condition:
        failures.append(f"{label}. Fix: {fix}")

def text(path):
    p = Path(path)
    if not p.is_file():
        failures.append(f"missing required file {path}")
        return ""
    return p.read_text(encoding="utf-8")

def config(path):
    raw = text(path)
    if not raw:
        return {}
    try:
        value = yaml.safe_load(raw)
        if not isinstance(value, dict):
            failures.append(f"{path} must contain a YAML mapping")
            return {}
        return value
    except yaml.YAMLError as exc:
        failures.append(f"invalid YAML in {path}: {exc}")
        return {}

settings_path = "config/includes.chroot/etc/calamares/settings.conf"
partition_path = "config/includes.chroot/etc/calamares/modules/partition.conf"
mount_path = "config/includes.chroot/etc/calamares/modules/mount.conf"
bootloader_path = "config/includes.chroot/etc/calamares/modules/bootloader.conf"
branding_path = "config/includes.chroot/etc/calamares/branding/zenova/branding.desc"
cleanup_path = "config/includes.chroot/etc/calamares/modules/shellprocess-cleanup.conf"
settings = config(settings_path)
advanced_settings = config("config/includes.chroot/etc/calamares-advanced/settings.conf")
qemu_settings = config("tests/qemu-acceptance/settings.conf")

def require_shellprocess_instance(label, settings_obj, instance_id, config_name):
    instances = settings_obj.get("instances", [])
    match = next((item for item in instances
                  if isinstance(item, dict)
                  and item.get("id") == instance_id
                  and item.get("module") == "shellprocess"
                  and item.get("config") == config_name), None)
    need(label, match is not None,
         f"declare the shellprocess instance {instance_id!r} with config {config_name!r} in the corresponding settings.conf")

require_shellprocess_instance(
    "normal Calamares cleanup instance maps to its configuration",
    settings, "cleanup", "shellprocess-cleanup.conf")
require_shellprocess_instance(
    "Advanced Calamares cleanup instance maps to its configuration",
    advanced_settings, "cleanup", "shellprocess-cleanup.conf")
require_shellprocess_instance(
    "QEMU acceptance user instance maps to its configuration",
    qemu_settings, "acceptance-user", "shellprocess-acceptance-user.conf")
require_shellprocess_instance(
    "QEMU acceptance cleanup instance maps to its configuration",
    qemu_settings, "acceptance-cleanup", "shellprocess-acceptance-cleanup.conf")
require_shellprocess_instance(
    "QEMU acceptance production cleanup instance maps to its configuration",
    qemu_settings, "cleanup", "shellprocess-cleanup.conf")
partition = config(partition_path)
mount = config(mount_path)
bootloader = config(bootloader_path)
branding = config(branding_path)
cleanup = config(cleanup_path)

packages_raw = text("config/package-lists/zenova-desktop.list.chroot")
packages = {line.strip() for line in packages_raw.splitlines()
            if line.strip() and not line.lstrip().startswith("#")}

picker_path = "installer/zenova_disk_picker.py"
prepare_path = "installer/zenova-partition-prepare"
storage_path = "installer/zenova_storage.py"
picker = text(picker_path)
prepare = text(prepare_path)
storage = text(storage_path)
module_path = "installer/calamares-zenova-partition/main.py"
module = text(module_path)
need("disk picker renders free-space choices", 'Free space\\n' in picker and 'Advanced partitioning' in picker,
     f"render free-space buttons and an Advanced action in {picker_path}")
need("Advanced button launches the separate manual Calamares configuration",
     '"-c", "/etc/calamares-advanced"' in picker,
     f"launch the advanced settings directory from {picker_path}")
need("disk picker requires an explicit plain-English confirmation",
     "Confirm Zenova installation" in picker and "will NOT be formatted" in picker,
     f"show the preservation confirmation in {picker_path}")
need("only new free-space partition is formatted",
     '"mkfs.ext4", "-F", "-L", "ZenovaRoot", root["path"]' in storage,
     f"format only the newly created root device in {storage_path}")
need("partition helper revalidates selected free extent",
     "selected free-space area changed" in storage or "selected free extent" in storage,
     f"revalidate free extents before writing in {storage_path}")
need("hard safety guard compares existing partition metadata before and after",
     "old_after != before" in storage and "verify_old != before" in storage
     and "existing partition changed" in storage,
     f"abort if any pre-existing partition metadata changes in {storage_path}")
need("EFI free space is checked before partition creation", "_require_esp_capacity(esp[\"path\"])" in storage and "No partition has been created" in storage and storage.index("_require_esp_capacity(esp[\"path\"])") < storage.index('command(["parted", "--script", disk, "unit", "s", "mkpart"'), f"measure read-only ESP free space before parted mkpart in {storage_path}")
need("existing EFI partition is preserved and never formatted",
     "esp_final != esp" in storage and "EFI partition" in storage
     and '"/boot/efi"' in module and '"fs": "fat32"' in module,
     f"verify and pass the existing FAT EFI partition through to Calamares in {storage_path} and {module_path}")
need("Calamares module provides root and EFI to mount/fstab/bootloader",
     'globalstorage.insert("partitions", partitions)' in module
     and 'globalstorage.insert("efiSystemPartition", "/boot/efi")' in module
     and 'globalstorage.insert("firmwareType", "efi")' in module,
     f"populate Calamares global storage in {module_path}")
need("guided installer package contains partitioning and GTK dependencies",
     "parted" in packages and "e2fsprogs" in packages and "python3-gi" in packages
     and "gir1.2-gtk-4.0" in packages,
     "add parted, e2fsprogs and GTK4 Python bindings to the desktop package list")

for package in ("calamares", "grub-efi-amd64", "grub-efi-amd64-bin",
                "grub-efi-amd64-signed", "shim-signed", "efibootmgr", "os-prober"):
    need(f"installer image contains {package}", package in packages,
         f"add {package} to config/package-lists/zenova-desktop.list.chroot")

show_steps = [step for stage in settings.get("sequence", []) if isinstance(stage, dict)
              for step in (stage.get("show") or [])]
need("default guided flow hides Calamares manual partitioning",
     "partition" not in show_steps,
     f"remove partition from the show sequence in {settings_path}")
need("Advanced configuration retains manual partitioning",
     "partition" in [step for stage in config("config/includes.chroot/etc/calamares-advanced/settings.conf").get("sequence", [])
                     if isinstance(stage, dict) for step in (stage.get("show") or [])],
     "keep the manual partition view in config/includes.chroot/etc/calamares-advanced/settings.conf")
need("no destructive partition choice is preselected",
     partition.get("initialPartitioningChoice") == "none",
     f"set initialPartitioningChoice: none in {partition_path}")
efi = partition.get("efi", {})
need("existing EFI System Partition is mounted at /boot/efi",
     isinstance(efi, dict) and efi.get("mountPoint") == "/boot/efi",
     f"set efi.mountPoint: /boot/efi in {partition_path}")
need("EFI minimum size is at least the UEFI minimum",
     isinstance(efi, dict) and str(efi.get("minimumSize", "")) in {"32MiB", "32M", "32"},
     f"set efi.minimumSize to 32MiB in {partition_path}")
restrictions = partition.get("directoryFilesystemRestrictions", [])
efi_restriction = any(
    isinstance(item, dict) and item.get("mountpoint") == "efi"
    and "fat32" in item.get("allowedFilesystemTypes", [])
    for item in restrictions
)
need("EFI mountpoint is restricted to FAT32", efi_restriction,
     f"restrict the efi mountpoint to fat32 in {partition_path}")

need("UEFI installation uses GRUB",
     bootloader.get("efiBootLoader") == "grub",
     f"set efiBootLoader: grub in {bootloader_path}")
need("Calamares calls the Zenova signed-GRUB wrapper",
     bootloader.get("grubInstall") == "/usr/local/sbin/zenova-grub-install",
     f"set grubInstall to the Zenova wrapper in {bootloader_path}")
need("signed GRUB uses Zenova image directory",
     bootloader.get("efiBootloaderId") == "Zenova",
     f"set efiBootloaderId: Zenova in {bootloader_path}")
need("EFI fallback loader overwrite is disabled",
     bootloader.get("installEFIFallback") is False,
     f"set installEFIFallback: false in {bootloader_path}")

sequence = settings.get("sequence", [])
exec_steps = []
for stage in sequence:
    if isinstance(stage, dict) and isinstance(stage.get("exec"), list):
        exec_steps.extend(stage["exec"])
need("default installer runs the Zenova disk job before mount",
     "zenova-partition" in exec_steps and exec_steps.index("zenova-partition") < exec_steps.index("mount"),
     f"run zenova-partition before mount in {settings_path}")
required = ["zenova-partition", "mount", "unpackfs", "fstab", "initramfs",
            "bootloader", "shellprocess@cleanup", "umount"]
positions = {name: exec_steps.index(name) for name in required if name in exec_steps}
for name in required:
    need(f"Calamares execution includes {name}", name in positions,
         f"include {name} in the exec sequence in {settings_path}")
for before, after in (("zenova-partition", "mount"), ("mount", "unpackfs"),
                      ("unpackfs", "fstab"), ("fstab", "initramfs"),
                      ("initramfs", "bootloader"), ("bootloader", "shellprocess@cleanup"),
                      ("shellprocess@cleanup", "umount")):
    need(f"Calamares runs {before} before {after}",
         before in positions and after in positions and positions[before] < positions[after],
         f"correct the exec order in {settings_path}")

extra_mounts = mount.get("extraMounts", [])
efivars = any(isinstance(item, dict) and item.get("mountPoint") == "/sys/firmware/efi/efivars"
              and item.get("efi") is True for item in extra_mounts)
need("efivarfs is mounted for UEFI bootloader registration", efivars,
     f"add the efi-only efivarfs extraMount in {mount_path}")

cleanup_script = cleanup.get("script", [])
if isinstance(cleanup_script, str):
    cleanup_script = [cleanup_script]
cleanup_text = "\n".join(str(item) for item in cleanup_script)
need("Advanced Calamares has its own shellprocess cleanup module configuration",
     Path("config/includes.chroot/etc/calamares-advanced/modules/shellprocess-cleanup.conf").is_file(),
     "copy shellprocess-cleanup.conf into config/includes.chroot/etc/calamares-advanced/modules/")
need("Advanced shellprocess cleanup configuration matches normal cleanup",
     Path("config/includes.chroot/etc/calamares-advanced/modules/shellprocess-cleanup.conf").is_file()
     and Path("config/includes.chroot/etc/calamares-advanced/modules/shellprocess-cleanup.conf").read_text()
         == Path("config/includes.chroot/etc/calamares/modules/shellprocess-cleanup.conf").read_text(),
     "keep Advanced and normal cleanup module configs identical")

need("Calamares cleanup runs inside the installed target",
     cleanup.get("dontChroot", False) is False,
     f"set dontChroot: false in {cleanup_path}")
for path in ("/etc/xdg/autostart/zenova-installer.desktop",
             "/etc/polkit-1/rules.d/49-zenova-live-installer.rules",
             "/usr/local/sbin/zenova-grub-install"):
    need(f"installed target removes live-only file {path}",
         path in cleanup_text, f"remove {path} in {cleanup_path}")
need("installed target removes live-session GDM autologin",
     "AutomaticLoginEnable=True" in cleanup_text and "AutomaticLogin=zenova" in cleanup_text,
     f"remove the live autologin settings in {cleanup_path}")

wrapper_path = "config/includes.chroot/usr/local/sbin/zenova-grub-install"
wrapper = text(wrapper_path)
need("Zenova wrapper enables Debian's signed UEFI GRUB",
     "--uefi-secure-boot" in wrapper and "/usr/sbin/grub-install" in wrapper,
     f"call grub-install with --uefi-secure-boot in {wrapper_path}")
need("Zenova wrapper renames only a new EFI/Zenova boot entry",
     "efibootmgr" in wrapper and "Zenova" in wrapper
     and r"File(\EFI\Zenova\shimx64.efi)" in wrapper,
     f"rename the new Debian vendor entry without touching Windows in {wrapper_path}")
need("Zenova wrapper requires the local grub.cfg beside the signed EFI image", "EFI/Zenova/grub.cfg" in wrapper and "did not create EFI/Zenova/grub.cfg" in wrapper, f"require the local Secure Boot config beside the EFI image in {wrapper_path}")
need("Zenova wrapper checks ESP free space before copying boot files", "df -B1 --output=avail" in wrapper and "free_bytes < 33554432" in wrapper and wrapper.index("df -B1 --output=avail") < wrapper.rindex('\n"$real_grub" "${args[@]}"'), f"check ESP free space before grub-install in {wrapper_path}")
need("Zenova wrapper refuses to overwrite an unrelated EFI/Zenova directory",
     "refusing to overwrite an existing EFI/Zenova directory" in wrapper,
     f"fail safely when EFI/Zenova is already owned by another OS in {wrapper_path}")

hook_path = "config/hooks/normal/010-enable-gdm.hook.chroot"
hook = text(hook_path)
need("live image enables GDM autologin for the live user",
     "AutomaticLoginEnable=True" in hook and "AutomaticLogin=zenova" in hook,
     f"configure live-only GDM autologin in {hook_path}")
need("live image installs the Zenova Calamares job in Debian multiarch module path",
     'CALAMARES_MODULE_DIR="/usr/lib/$(python3 -c' in hook
     and '/calamares/modules/zenova-partition"' in hook,
     f"install the Python job in Debian multiarch Calamares modules from {hook_path}")
need("live image installs the guided picker, privileged helper and storage library",
     "zenova_disk_picker.py" in hook and "zenova-partition-prepare" in hook
     and "zenova_storage.py" in hook,
     f"install all guided installer components from {hook_path}")
need("installed target removes all live-only guided installer components",
     "/usr/local/bin/zenova-disk-picker" in cleanup_text
     and "/usr/local/sbin/zenova-partition-prepare" in cleanup_text
     and "/usr/local/share/zenova" in cleanup_text,
     f"remove live-only installer files during {cleanup_path}")
need("live image makes the GRUB wrapper executable",
     "chmod 0755 /usr/local/sbin/zenova-grub-install" in hook,
     f"chmod the GRUB wrapper in {hook_path}")

autostart_path = "config/includes.chroot/etc/xdg/autostart/zenova-installer.desktop"
autostart = text(autostart_path)
need("GNOME session automatically launches the guided disk picker",
     "Exec=/usr/local/bin/zenova-disk-picker" in autostart,
     f"set the Zenova picker Exec line in {autostart_path}")
polkit_path = "config/includes.chroot/etc/polkit-1/rules.d/49-zenova-live-installer.rules"
polkit = text(polkit_path)
need("Polkit authorizes only the live user's Calamares and disk-preparation helper",
     'subject.user === "zenova"' in polkit
     and '"/usr/bin/calamares"' in polkit
     and '"/usr/local/sbin/zenova-partition-prepare"' in polkit,
     f"restrict Polkit to the Zenova live user, Calamares and partition helper in {polkit_path}")

launcher_path = "config/includes.chroot/usr/share/applications/zenova-installer.desktop"
launcher = text(launcher_path)
need("desktop installer launcher opens the guided disk picker",
     "Exec=/usr/local/bin/zenova-disk-picker" in launcher,
     f"set the guided picker Exec in {launcher_path}")
need("Windows boot discovery remains enabled",
     "GRUB_DISABLE_OS_PROBER=false" in text("config/includes.chroot/etc/default/grub.d/zenova-os-prober.cfg"),
     "keep GRUB_DISABLE_OS_PROBER=false in the os-prober configuration")
need("Calamares starts fullscreen",
     branding.get("windowExpanding") == "fullscreen",
     f"set windowExpanding: fullscreen in {branding_path}")

slideshow = text("config/includes.chroot/etc/calamares/branding/zenova/show.qml")
need("Calamares branding loads the Zenova slideshow",
     branding.get("slideshow") == "show.qml" and branding.get("slideshowAPI") == 2,
     f"configure slideshow and slideshowAPI in {branding_path}")
need("Zenova slideshow contains a presentation",
     "Presentation {" in slideshow and "centeredText:" in slideshow,
     "provide a valid Calamares presentation in show.qml")

bootcfg = text("config/auto/config")
need("live-build enables BIOS Syslinux and UEFI GRUB",
     '--bootloaders "syslinux,grub-efi"' in bootcfg,
     "configure both live-build bootloaders in config/auto/config")
need("live ISO requires signed UEFI boot files",
     "--uefi-secure-boot enable" in bootcfg,
     "enable signed Shim/GRUB for the live ISO in config/auto/config")
need("live ISO disables the Debian installer menu",
     "--debian-installer none" in bootcfg
     and "--debian-installer false" not in bootcfg,
     "keep the live-build Debian installer setting at --debian-installer none in config/auto/config")
need("live ISO uses quiet splash",
     "quiet splash" in bootcfg,
     "add quiet splash to --bootappend-live in config/auto/config")

grub_menu = text("config/bootloaders/grub-pc/grub.cfg")
need("GRUB hides the menu after loading live-build defaults",
     "source /boot/grub/config.cfg" in grub_menu
     and grub_menu.index("source /boot/grub/config.cfg") < grub_menu.index("set timeout=0")
     and "set timeout_style=hidden" in grub_menu,
     "source config.cfg before applying hidden zero-timeout settings")
need("GRUB keeps the generated live entry",
     "LINUX_LIVE" in grub_menu,
     "retain the LINUX_LIVE placeholder in config/bootloaders/grub-pc/grub.cfg")

for menu_path in ("config/bootloaders/isolinux/isolinux.cfg",
                  "config/bootloaders/syslinux/syslinux.cfg"):
    menu = text(menu_path)
    need(f"{menu_path} auto-boots quickly with a recovery key window",
         "timeout 1" in menu and "prompt 0" in menu,
         f"set Syslinux timeout 1 and prompt 0 in {menu_path}")

if failures:
    for failure in failures:
        print(f"FAIL: {failure}", file=sys.stderr)
    print(f"Installer checks: {checks}; failures: {len(failures)}", file=sys.stderr)
    raise SystemExit(1)
print(f"PASS: {checks} Calamares/UEFI/free-space configuration checks")
PY
