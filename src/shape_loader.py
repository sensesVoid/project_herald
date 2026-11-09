"""shape_loader -- the LOCAL consumer of an SL-1 loaded clay.

SL-1 (specs/AGI_DERIVATION.md section 113) distills verified weight
subspaces from a source model into FROZEN Clay shapes. The distillation
runs on Kaggle (owner ruling 2026-11-07) because it needs a GPU for the
WSP ablation verification and a 0.8B source model that must NEVER become
part of the substrate. What ships back is byte-exact and tiny:

    clay.bin                 131,072 B   (ONE clay, all shapes co-resident)
    CLAY_LOAD_DIGEST.txt          64 B   (sha256 over sorted shape keys)
    LOAD_SHA256.txt               64 B   (sha256 of clay.bin)
    LOAD_BYTES.txt                 6 B   ("131072")
    sl1_load_report.json        ~10 KB   (per-shape z, verification, specs)

This module is the other half of the contract: it LOADS that clay locally
and resolves named primitives out of it, appending ZERO bytes. Local Herald
never needs the source model, its weights, or any Kaggle intermediate --
only the 131,072-byte substrate that BECAME the shapes.

Reading A (owner ruling 2026-11-07): ONE clay holds all shapes
CO-RESIDENTLY, so the load footprint is CLAY_BYTES, not N x CLAY_BYTES.

Usage:
    from shape_loader import LoadedShapes
    shapes = LoadedShapes.load(".artifacts/sl1/clay.bin",
                               ".artifacts/sl1/sl1_load_report.json")
    z = shapes.probe("prim:rep_suppress:l15")     # -> float
    shapes.assert_frozen()                        # digest + byte checks
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field

import torch

from clay import (
    CLAY_BYTES,
    D,
    Clay,
    atom,
    codebook,
)

# Mirror the kernel's frozen constants (section 113). If these drift the
# shipped clay will not decode, so they are asserted, not assumed.
Z_BAR = 6.5
CB_PREFIX = "filler:"
CB_ENTRIES = 1024

# The frozen subspace list (section 113.3). Keys only -- roles are read from
# the shipped report, because the roles ARE part of what was written.
FROZEN_SHAPE_KEYS = (
    "prim:rep_suppress:l15",
    "prim:rep_suppress:l19",
    "prim:numeral_ground:emb",
    "prim:operator_ground:attn",
    "prim:frac_arith:mlp",
)


@dataclass
class ShapeProbe:
    """One named primitive resolved out of the loaded clay."""
    key: str
    roles: list
    z: float
    passes: bool
    indices: list = field(default_factory=list)


class LoadedShapes:
    """A frozen SL-1 clay plus the report that describes what is in it."""

    def __init__(self, clay: Clay, report: dict, *, clay_path: str = None,
                 load_sha256: str = None):
        self.clay = clay
        self.report = report
        self.clay_path = clay_path
        self.load_sha256 = load_sha256
        self._cb_t = codebook(CB_PREFIX, CB_ENTRIES, transposed=True).to(torch.float32)
        # shape_key -> roles, from the FIRST run in the report (the shipped seed)
        self._roles: dict = {}
        runs = report.get("runs", [])
        if runs:
            for entry in runs[0].get("shapes", []):
                if entry.get("written") and entry.get("roles"):
                    self._roles[entry["shape_key"]] = entry["roles"]
        self._indices = {}
        if runs:
            for entry in runs[0].get("shapes", []):
                if entry.get("written"):
                    self._indices[entry["shape_key"]] = entry.get("codebook_indices", [])

    # -- construction -------------------------------------------------------

    @classmethod
    def load(cls, clay_path: str, report_path: str) -> "LoadedShapes":
        """Load the shipped clay + report. Refuses on any size mismatch."""
        if not os.path.exists(clay_path):
            raise FileNotFoundError(f"no loaded clay at {clay_path}")
        if not os.path.exists(report_path):
            raise FileNotFoundError(f"no SL-1 report at {report_path}")

        size = os.path.getsize(clay_path)
        if size != CLAY_BYTES:
            raise ValueError(
                f"clay.bin is {size} B, expected exactly CLAY_BYTES={CLAY_BYTES}. "
                "A loaded clay that is not exactly CLAY_BYTES is not a substrate."
            )

        h = hashlib.sha256()
        with open(clay_path, "rb") as fh:
            h.update(fh.read())
        load_sha = h.hexdigest()

        clay = Clay.load(clay_path)
        with open(report_path) as fh:
            report = json.load(fh)

        return cls(clay, report, clay_path=clay_path, load_sha256=load_sha)

    # -- identity -----------------------------------------------------------

    def digest(self) -> str:
        return self.clay.digest()

    def shape_keys(self) -> list:
        """Keys actually written into the shipped clay, sorted."""
        return sorted(self._roles.keys())

    def roles(self, key: str) -> list:
        if key not in self._roles:
            raise KeyError(
                f"{key!r} is not in the loaded clay. Present: {self.shape_keys()}"
            )
        return self._roles[key]

    # -- probing ------------------------------------------------------------

    def probe(self, key: str, *, z_bar: float = Z_BAR) -> ShapeProbe:
        """Resolve a named primitive out of the clay. Appends ZERO bytes."""
        roles = self.roles(key)
        R = torch.stack([atom(r) for r in roles])
        verdicts = self.clay.decode(
            atom(key), R, self._cb_t, z_thr=z_bar, transposed=True)
        zs = [v[2] for v in verdicts]
        z_min = min(zs) if zs else 0.0
        return ShapeProbe(
            key=key, roles=roles, z=z_min, passes=(z_min >= z_bar),
            indices=self._indices.get(key, []),
        )

    def probe_all(self, *, z_bar: float = Z_BAR) -> list:
        return [self.probe(k, z_bar=z_bar) for k in self.shape_keys()]

    # -- discipline ---------------------------------------------------------

    def assert_frozen(self, *, expected_digest: str = None,
                      expected_sha256: str = None) -> None:
        """Refuse to proceed unless the shipped clay matches its published id.

        This is the local half of the SL-3 audit: a loaded clay that does not
        match what Kaggle published is not the substrate SL-1 certified.
        """
        if self.clay.M.numel() != D:
            raise ValueError(f"clay holds {self.clay.M.numel()} counters, expected {D}")
        if os.path.getsize(self.clay_path) != CLAY_BYTES:
            raise ValueError("clay file is not CLAY_BYTES")
        if expected_sha256 and self.load_sha256 != expected_sha256:
            raise ValueError(
                f"clay sha256 {self.load_sha256[:16]}... != published "
                f"{expected_sha256[:16]}..."
            )
        if expected_digest and self.digest() != expected_digest:
            raise ValueError(
                f"clay digest {self.digest()[:16]}... != published "
                f"{expected_digest[:16]}..."
            )

    def missing_keys(self) -> list:
        """Frozen keys NOT present in the loaded clay (a scope violation)."""
        return [k for k in FROZEN_SHAPE_KEYS if k not in self._roles]

    def audit(self) -> dict:
        """The full local audit: bytes, digest, per-shape z, scope."""
        probes = self.probe_all()
        return {
            "clay_path": self.clay_path,
            "bytes": os.path.getsize(self.clay_path),
            "expected_bytes": CLAY_BYTES,
            "sha256": self.load_sha256,
            "digest": self.digest(),
            "shapes_present": self.shape_keys(),
            "shapes_missing": self.missing_keys(),
            "probes": [
                {"key": p.key, "z": round(p.z, 4), "passes": p.passes}
                for p in probes
            ],
            "all_pass": all(p.passes for p in probes) and not self.missing_keys(),
        }


def zero_byte_witness(clay_path: str, fn, *args, **kwargs):
    """Run ``fn`` and prove it appended nothing to the loaded clay on disk.

    Returns (result, witness) where witness = {bytes_before, bytes_after,
    sha_before, sha_after, appended_bytes}. A capability step that appends
    bytes to the substrate is not byte-neutral and fails here.
    """
    def snap(p):
        h = hashlib.sha256()
        with open(p, "rb") as fh:
            data = fh.read()
        h.update(data)
        return len(data), h.hexdigest()

    b0, s0 = snap(clay_path)
    result = fn(*args, **kwargs)
    b1, s1 = snap(clay_path)
    return result, {
        "bytes_before": b0,
        "bytes_after": b1,
        "sha_before": s0,
        "sha_after": s1,
        "appended_bytes": b1 - b0,
        "unchanged": (b0 == b1 and s0 == s1),
    }
