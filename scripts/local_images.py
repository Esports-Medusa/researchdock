"""Immutable inputs for the single-node ARM64 demo and Service checks."""
import json
import re

from verify_api import DOCKER
from verify_worker import BASE

POSTGRES = "postgres@sha256:cd0e9518bda5f2ea667ff84d22795d089720c883f288e215d97ce57437e8ef37"
PLATFORM = "linux/arm64"


def resolve(run, reference):
    """Resolve only a registered digest, pulling it when the local cache is empty."""
    if reference not in (BASE, POSTGRES):
        raise ValueError("unregistered base image")
    inspect = DOCKER + ["image", "inspect", reference, "--format",
                        "{{.Id}} {{.Os}}/{{.Architecture}} {{json .RepoDigests}}"]
    code, out, err = run.command(inspect, expected=None)
    if code:
        if "no such image" not in err.lower() and "no such object" not in err.lower():
            raise RuntimeError("cannot inspect registered base image")
        run.command(DOCKER + ["pull", "--platform", PLATFORM, reference], timeout=600)
        _, out, _ = run.command(inspect)
    identity, platform, digests = out.strip().split(" ", 2)
    if (not re.fullmatch(r"sha256:[0-9a-f]{64}", identity)
            or platform != PLATFORM or reference not in json.loads(digests)):
        raise RuntimeError("base image digest or platform mismatch")
    run.data.setdefault("base_images", {})[reference] = dict(id=identity, platform=platform)
    run.save()
    return identity


def build(run, suffix, directory):
    tag = run.image_tag(suffix)
    run.command(DOCKER + ["build", "--pull=false", "--network", "none", "--platform", PLATFORM,
                          "--build-arg", "BASE_IMAGE=" + run.fault_base, "-t", tag, directory], timeout=180)
    _, out, _ = run.command(DOCKER + ["image", "inspect", tag, "--format",
                                     "{{.Id}} {{.Os}}/{{.Architecture}} {{.Config.User}}"])
    identity, platform, user = out.strip().split()
    if (not re.fullmatch(r"sha256:[0-9a-f]{64}", identity)
            or platform != PLATFORM or user != "10001:10001"):
        raise RuntimeError("unexpected workload image identity, platform or user")
    return dict(id=identity, platform=platform, user=user, base=BASE, context=directory)
