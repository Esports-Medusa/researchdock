"""Fail-closed checks shared by the local verification harnesses."""
import ipaddress
import json
import re

if not __debug__:
    raise SystemExit("Verification requires Python assertions enabled. Disable optimized execution.")


def owned_container(command, docker, reference, label, owner):
    """Resolve a name once. Mutating callers must use the returned full ID."""
    if not owner or not reference or reference.startswith("-"):
        raise RuntimeError("missing container identity")
    fmt = '{{.Id}} {{index .Config.Labels "' + label + '"}} {{.State.Running}} {{.State.Status}}'
    _, text, _ = command(docker + ["container", "inspect", "--format", fmt, reference])
    fields = text.strip().split()
    if len(fields) != 4 or fields[1] != owner or not re.fullmatch("[0-9a-f]{64}", fields[0]):
        raise RuntimeError("container identity or ownership mismatch")
    identity, _, running, state = fields
    if re.fullmatch("[0-9a-f]{64}", reference) and identity != reference:
        raise RuntimeError("container ID changed")
    if (running, state) not in {("true", "running"), ("false", "exited"), ("false", "created")}:
        raise RuntimeError("container state uncertain")
    return identity, running == "true"


def stop_owned_container(command, docker, reference, label, owner, *, timeout=2, remove=False):
    """Recheck ownership and exit before optional removal. Never force-remove."""
    identity, running = owned_container(command, docker, reference, label, owner)
    if running:
        command(docker + ["stop", "--time", str(timeout), identity], timeout=timeout + 20)
    _, still_running = owned_container(command, docker, identity, label, owner)
    if still_running:
        raise RuntimeError("container stop not confirmed")
    if remove:
        command(docker + ["rm", identity])
    return identity


def used_ipv4_networks(command, docker):
    """Read only IPAM subnets. Do not persist unrelated network details."""
    _, listing, _ = command(docker + ["network", "ls", "--format", "{{.ID}}"], private=True)
    networks = listing.split()
    if not networks or not all(re.fullmatch("[0-9a-f]{12,64}", item) for item in networks):
        raise RuntimeError("network inventory unavailable")
    fmt = '{{range .IPAM.Config}}{{if .Subnet}}{{json .Subnet}}{{println}}{{end}}{{end}}'
    _, raw, _ = command(docker + ["network", "inspect", "--format", fmt, *networks], private=True)
    subnets = [ipaddress.ip_network(json.loads(line)) for line in raw.splitlines() if line.strip()]
    return [network for network in subnets if network.version == 4]
