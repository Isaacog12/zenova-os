#!/usr/bin/python3
"""Temporarily allow LocalSend only from the active local IPv4 subnet."""
import ipaddress
import json
import os
import shutil
import subprocess
import sys

PORT = "53317"
TIMEOUT = "3600"

def run(args):
    return subprocess.run(args, capture_output=True, text=True, timeout=12, check=False)

def main():
    if os.geteuid() != 0:
        print("This helper must be started through pkexec.", file=sys.stderr)
        return 2
    for tool in ("ip", "firewall-cmd"):
        if not shutil.which(tool):
            print(f"Required tool not found: {tool}", file=sys.stderr)
            return 2
    route = run(["ip", "-j", "route", "get", "1.1.1.1"])
    try:
        routes = json.loads(route.stdout)
        interface = routes[0]["dev"]
    except (ValueError, IndexError, KeyError, TypeError):
        print("Could not determine the active network interface.", file=sys.stderr)
        return 1
    if interface.startswith(("lo", "docker", "podman", "virbr", "veth", "tun", "tap", "wg", "tailscale", "zt", "ppp")):
        print("The active route uses a virtual or tunnel interface. Refusing to open sharing ports.", file=sys.stderr)
        return 1
    addresses = run(["ip", "-j", "-4", "address", "show", "dev", interface])
    try:
        records = json.loads(addresses.stdout)
        candidates = [ipaddress.ip_interface(a["local"] + "/" + str(a["prefixlen"]))
                      for item in records for a in item.get("addr_info", [])
                      if a.get("family") == "inet" and a.get("scope") == "global"]
        network = next((x.network for x in candidates if not x.ip.is_loopback and not x.ip.is_link_local), None)
    except (ValueError, IndexError, KeyError, TypeError):
        network = None
    if network is None:
        print("No usable local IPv4 subnet was found. No firewall rule was changed.", file=sys.stderr)
        return 1
    if network.prefixlen < 16:
        print(f"Refusing to open sharing on an unusually broad subnet ({network}).", file=sys.stderr)
        return 1
    zone_result = run(["firewall-cmd", f"--get-zone-of-interface={interface}"])
    zone = zone_result.stdout.strip()
    if not zone or zone == "no zone":
        default = run(["firewall-cmd", "--get-default-zone"])
        zone = default.stdout.strip()
    if not zone:
        print("Could not determine the firewalld zone.", file=sys.stderr)
        return 1
    rules = [
        f'rule family="ipv4" source address="{network}" port port="{PORT}" protocol="tcp" accept',
        f'rule family="ipv4" source address="{network}" port port="{PORT}" protocol="udp" accept',
    ]
    added = []
    for rule in rules:
        result = run(["firewall-cmd", f"--zone={zone}", f"--add-rich-rule={rule}", f"--timeout={TIMEOUT}"])
        if result.returncode != 0:
            for previous in added:
                run(["firewall-cmd", f"--zone={zone}", f"--remove-rich-rule={previous}"])
            print((result.stderr or result.stdout or "Could not add temporary firewall rule.").strip(), file=sys.stderr)
            return 1
        added.append(rule)
    print(f"LocalSend TCP/UDP {PORT} is temporarily allowed from {network} on interface {interface} (zone {zone}) for one hour.")
    print("Rules are runtime-only and expire automatically. No router port forwarding is created.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
