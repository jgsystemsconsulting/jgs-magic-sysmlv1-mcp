#!/usr/bin/env python3
# Copyright (c) 2026 JG Systems Consulting Ltd. All Rights Reserved.
# SPDX-License-Identifier: LicenseRef-JGSystemsConsulting-Proprietary
"""Verify a jgs-sysmlv1 licence file against an Ed25519 public key.

Usage: verify_licence.py [--pub PUBKEY] LICENCE [--lic LICENCE]
"""
import argparse
import base64
import binascii
import sys
from datetime import date
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

# No shipped pubkey: JGS publishes the v1 Ed25519 pubkey out-of-band.
_DEFAULT_PUB = Path(__file__).resolve().parent / "jgs-sysmlv1.pub"


def load_public_key(pub_path: Path) -> Ed25519PublicKey:
    raw = base64.b64decode(pub_path.read_text().strip())
    return Ed25519PublicKey.from_public_bytes(raw)


def verify(pub_path: Path, lic_path: Path) -> dict:
    """Verify licence file. Returns dict with tier, customer, expiry, valid, reason."""
    try:
        content = lic_path.read_text()
    except (OSError, UnicodeDecodeError) as exc:
        return {"valid": False, "reason": f"Cannot read licence file: {exc}"}
    lines = content.strip().split("\n")

    sig_line = [l for l in lines if l.startswith("signature=")]
    if not sig_line:
        return {"valid": False, "reason": "No signature found"}

    sig_b64 = sig_line[0].split("=", 1)[1]
    try:
        signature = base64.b64decode(sig_b64, validate=True)
    except (binascii.Error, ValueError) as exc:
        return {"valid": False, "reason": f"Invalid signature encoding: {exc}"}

    # Payload is everything before the signature line
    sig_idx = content.index("signature=")
    payload = content[:sig_idx]

    try:
        public_key = load_public_key(pub_path)
    except FileNotFoundError as exc:
        return {"valid": False, "reason": f"Public key not found: {pub_path}"}
    except (OSError, UnicodeDecodeError) as exc:
        return {"valid": False, "reason": f"Cannot read public key: {exc}"}
    except (binascii.Error, ValueError) as exc:
        return {"valid": False, "reason": f"Invalid public key: {exc}"}
    try:
        public_key.verify(signature, payload.encode("utf-8"))
    except InvalidSignature:
        return {"valid": False, "reason": "Signature verification failed"}
    except ValueError as exc:
        return {"valid": False, "reason": f"Signature verification failed: {exc}"}

    # Parse fields from the signed payload only. Lines after the signature
    # line are unsigned and must never override signed fields (expiry/tier).
    fields = {}
    for line in payload.splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            fields[k.strip()] = v.strip()

    # Check expiry
    expires = fields.get("expires", "")
    if expires:
        try:
            exp_date = date.fromisoformat(expires)
            if exp_date < date.today():
                return {
                    "valid": False,
                    "reason": f"Licence expired on {expires}",
                    **fields,
                }
        except ValueError:
            return {"valid": False, "reason": f"Invalid expiry date: {expires}"}

    return {"valid": True, "reason": "OK", **fields}


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify a licence file")
    parser.add_argument("licence", nargs="?", type=Path, help="Path to .licence file")
    parser.add_argument("--pub", type=Path, default=None, help="Path to public key (default: jgs-sysmlv1.pub next to this script; obtain from JGS)")
    parser.add_argument("--lic", type=Path, default=None, help="Path to .lic file (alternative to positional)")
    args = parser.parse_args()

    lic_path = args.licence or args.lic
    if lic_path is None:
        parser.error("a licence file is required (positional path or --lic)")
    pub_path = args.pub or _DEFAULT_PUB
    if not pub_path.exists():
        parser.error(f"public key not found: {pub_path} (pass --pub)")

    result = verify(pub_path, lic_path)
    if result["valid"]:
        print(f"VALID — Licence valid: customer={result.get('customer', '?')}, "
              f"tier={result.get('tier', '?')}, "
              f"seats={result.get('seats', '?')}, "
              f"expires={result.get('expires', '?')}")
        sys.exit(0)
    else:
        print(f"INVALID — {result['reason']}")
        sys.exit(1)


if __name__ == "__main__":
    main()
