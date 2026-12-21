"""Feed the verified Zenova free-space layout into Calamares global storage."""
import sys
from pathlib import Path

import libcalamares

sys.path.insert(0, "/usr/local/lib/zenova")
from zenova_storage import StorageError, load_verified_plan

def pretty_name():
    return "Verify Zenova disk layout"

def run():
    try:
        plan = load_verified_plan(Path(libcalamares.job.configuration.get("planPath", "/run/zenova/partition-plan.json")))
        root = plan["root"]
        efi = plan["efi"]
        partitions = [
            {
                "device": root["device"], "fs": "ext4", "mountPoint": "/",
                "uuid": root["uuid"], "claimed": True, "format": False,
            },
            {
                "device": efi["device"], "fs": "fat32", "mountPoint": "/boot/efi",
                "uuid": efi["uuid"], "claimed": True, "format": False,
            },
        ]
        # These are the same global-storage contracts consumed by Calamares'
        # mount, fstab and bootloader modules.
        libcalamares.globalstorage.insert("partitions", partitions)
        libcalamares.globalstorage.insert("efiSystemPartition", "/boot/efi")
        libcalamares.globalstorage.insert("firmwareType", "efi")
        libcalamares.globalstorage.insert("bootLoader", {"installPath": plan["disk"]})
        libcalamares.globalstorage.insert("zenovaDiskPlan", plan)
        libcalamares.utils.debug(
            "Zenova verified root={} and reused EFI={} without formatting.".format(
                root["device"], efi["device"]
            )
        )
        return None
    except (StorageError, OSError, ValueError, KeyError) as exc:
        return ("Disk safety check failed", str(exc))
