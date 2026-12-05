#!/usr/bin/env python3
"""Publish and retrieve a split, encrypted stream in Amazon S3."""

import argparse
import base64
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


MIB = 1024 * 1024
MANIFEST = "manifest.json.gpg"
DEEP_ARCHIVE = "DEEP_ARCHIVE"


def s3(args, operation, name, *options, missing_ok=False):
    command = [
        args.aws, "--no-cli-pager", "--output", "json", "--profile", args.profile,
        "--region", args.region, "s3api", operation, "--bucket", args.bucket,
        "--key", f"{args.prefix}/{name}", *options,
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if missing_ok and result.returncode and "(404)" in result.stderr:
        return None
    if result.returncode:
        raise ValueError(f"{operation} {name}: {result.stderr.strip()}")
    return json.loads(result.stdout or "{}")


def gpg(args, *options):
    return [
        "gpg", "--no-options", "--batch", "--no-tty", "--no-symkey-cache", "--pinentry-mode", "loopback",
        "--passphrase-file", str(args.key_file), *options,
    ]


def copy_part(source, size, target=None):
    digest = hashlib.sha256()
    remaining = size
    while remaining:
        block = source.read(min(remaining, MIB))
        if not block:
            break
        if target is not None:
            target.write(block)
        digest.update(block)
        remaining -= len(block)
    return {"size": size - remaining, "sha256": digest.hexdigest()}


def encrypt_part(args, source, payload):
    with payload.open("wb") as output, subprocess.Popen(
        gpg(args, "--compress-algo", "none", "--cipher-algo", "AES256", "--symmetric"),
        stdin=subprocess.PIPE, stdout=output,
    ) as encrypt, subprocess.Popen(
        ["zstd", "-q", "-c"], stdin=subprocess.PIPE, stdout=encrypt.stdin,
    ) as compress:
        encrypt.stdin.close()
        with compress.stdin:
            part = copy_part(source, args.part_mib * MIB, compress.stdin)
        if compress.wait() or encrypt.wait():
            raise ValueError("Part compression or encryption failed")
        output.flush()
        os.fsync(output.fileno())
    return part


def ciphertext(path):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").digest()
    return {"length": path.stat().st_size, "checksum": base64.b64encode(digest).decode()}


def save_state(path, state):
    temporary = path.with_suffix(".tmp")
    with temporary.open("w") as stream:
        json.dump(state, stream)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def publish(args, name, payload, expected, storage):
    head = s3(args, "head-object", name, "--checksum-mode", "ENABLED", missing_ok=True)
    if head is None:
        if not payload.is_file() or ciphertext(payload) != expected:
            raise ValueError(f"{name}: recorded payload is missing or damaged; use a new prefix")
        s3(
            args, "put-object", name, "--body", str(payload), "--storage-class", storage,
            "--checksum-sha256", expected["checksum"], "--if-none-match", "*",
        )
        head = s3(args, "head-object", name, "--checksum-mode", "ENABLED")
    if (
        head.get("ChecksumSHA256") != expected["checksum"]
        or head.get("ContentLength") != expected["length"]
        or head.get("StorageClass", "STANDARD") != storage
    ):
        raise ValueError(f"{name}: S3 object does not match the recorded payload")
    print(f"Verified S3 object: {name}", file=sys.stderr)


def part_name(number):
    return f"part-{number:06d}.tar.zst.gpg"


def identity(args):
    return [args.bucket, args.region, args.prefix], hashlib.sha256(args.key_file.read_bytes()).hexdigest()


def verify_or_publish(args, path, expected, storage):
    if args.stage_only:
        if not path.is_file() or ciphertext(path) != expected:
            raise ValueError(f"{path.name}: staged payload is missing or damaged")
        print(f"Verified staged object: {path.name}", file=sys.stderr)
        return
    publish(args, path.name, path, expected, storage)
    path.unlink(missing_ok=True)


def upload(args, work):
    state_path = work / "state.json"
    destination, key_digest = identity(args)
    manifest = {"version": 1, "source": args.source, "part_mib": args.part_mib, "parts": []}
    state = {
        "destination": destination, "manifest": manifest, "key_digest": key_digest,
        "storage": args.storage, "staged": args.stage_only,
    }
    if state_path.exists():
        state = json.loads(state_path.read_text())
        manifest = state["manifest"]
        if (
            (state["destination"], state["key_digest"], state["storage"], state["staged"])
            != (destination, key_digest, args.storage, args.stage_only)
        ) or (
            manifest["source"], manifest["part_mib"]
        ) != (args.source, args.part_mib):
            raise ValueError("Workspace belongs to a different key, source or destination")
    else:
        if not args.stage_only and s3(args, "head-object", MANIFEST, missing_ok=True) is not None:
            raise ValueError("Use an unused prefix for a new workspace")
        save_state(state_path, state)

    parts = manifest["parts"]
    with subprocess.Popen(args.producer, stdout=subprocess.PIPE) as producer:
        try:
            for number, part in enumerate(parts, 1):
                actual = copy_part(producer.stdout, args.part_mib * MIB)
                if actual != part["plaintext"]:
                    raise ValueError(f"{part_name(number)}: export changed since the previous run")
                verify_or_publish(args, work / part_name(number), part["ciphertext"], args.storage)
            while producer.stdout.peek(1):
                last_part_was_short = parts and parts[-1]["plaintext"]["size"] < args.part_mib * MIB
                if "completion" in state or last_part_was_short:
                    raise ValueError("Export grew since the previous run")
                required = (args.reserve_gib * 1024 + args.part_mib + 16) * MIB
                if shutil.disk_usage(work).free < required:
                    raise ValueError("Insufficient workspace space for another part and the disk reserve")
                payload = work / part_name(len(parts) + 1)
                plaintext = encrypt_part(args, producer.stdout, payload)
                if plaintext["size"] < args.part_mib * MIB and producer.wait():
                    payload.unlink()
                    raise ValueError("Export failed; the incomplete final part was not published")
                part = {"plaintext": plaintext, "ciphertext": ciphertext(payload)}
                parts.append(part)
                save_state(state_path, state)
                verify_or_publish(args, payload, part["ciphertext"], args.storage)
            if producer.wait() or not parts:
                raise ValueError("Export failed or returned no data; completion manifest was not published")
        finally:
            if producer.poll() is None:
                producer.terminate()

    payload = work / MANIFEST
    if "completion" not in state:
        subprocess.run(
            gpg(args, "--yes", "--cipher-algo", "AES256", "--output", str(payload), "--symmetric"),
            input=json.dumps(manifest).encode(), check=True,
        )
        with payload.open("rb") as stream:
            os.fsync(stream.fileno())
        state["completion"] = ciphertext(payload)
        save_state(state_path, state)
    verify_or_publish(args, payload, state["completion"], "STANDARD")


def publish_staged(args, work):
    state = json.loads((work / "state.json").read_text())
    if (state["destination"], state["key_digest"]) != identity(args):
        raise ValueError("Workspace belongs to a different key or destination")
    if not state["staged"] or "completion" not in state:
        raise ValueError("The source export has not finished staging")
    for number, part in enumerate(state["manifest"]["parts"], 1):
        name = part_name(number)
        publish(args, name, work / name, part["ciphertext"], state["storage"])
        (work / name).unlink(missing_ok=True)
    publish(args, MANIFEST, work / MANIFEST, state["completion"], "STANDARD")
    (work / MANIFEST).unlink(missing_ok=True)


def get(args, name, path):
    s3(args, "get-object", name, "--checksum-mode", "ENABLED", str(path))


def read_manifest(args, work):
    path = work / MANIFEST
    get(args, MANIFEST, path)
    decoded = subprocess.check_output(gpg(args, "--decrypt", str(path)))
    manifest = json.loads(decoded)
    if manifest["version"] != 1 or not manifest["parts"] or not 1 <= manifest["part_mib"] <= 1024:
        raise ValueError("Invalid archive manifest")
    print(f"Archive source: {manifest['source']}", file=sys.stderr)
    return manifest


def request(args, manifest):
    for number in range(1, len(manifest["parts"]) + 1):
        name = part_name(number)
        head = s3(args, "head-object", name)
        restore = head.get("Restore")
        if head.get("StorageClass") == DEEP_ARCHIVE and not restore:
            s3(
                args, "restore-object", name, "--restore-request",
                json.dumps({"Days": args.days, "GlacierJobParameters": {"Tier": args.tier}}),
            )
            restore = "requested"
        print(f"{name}: {restore or 'available'}")


def download(args, manifest, work):
    encrypted = work / "part.gpg"
    for number, part in enumerate(manifest["parts"], 1):
        name = part_name(number)
        get(args, name, encrypted)
        if ciphertext(encrypted) != part["ciphertext"]:
            raise ValueError(f"{name}: encrypted checksum does not match")
        with tempfile.TemporaryFile(dir=work) as plaintext, subprocess.Popen(
            gpg(args, "--decrypt", str(encrypted)), stdout=subprocess.PIPE,
        ) as decrypt, subprocess.Popen(
            ["zstd", "-q", "-d", "-c"], stdin=decrypt.stdout, stdout=subprocess.PIPE,
        ) as decompress:
            decrypt.stdout.close()
            actual = copy_part(decompress.stdout, manifest["part_mib"] * MIB + 1, plaintext)
            if actual != part["plaintext"]:
                decompress.kill()
                raise ValueError(f"{name}: decrypted checksum or length does not match")
            if decompress.wait() or decrypt.wait():
                raise ValueError(f"{name}: decryption or decompression failed")
            plaintext.seek(0)
            shutil.copyfileobj(plaintext, sys.stdout.buffer, MIB)
            sys.stdout.buffer.flush()
        print(f"Restored and verified {name}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aws", default="aws")
    parser.add_argument("--profile", required=True)
    parser.add_argument("--region", default="eu-north-1")
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--prefix", required=True)
    parser.add_argument("--key-file", type=Path, required=True)
    commands = parser.add_subparsers(dest="action", required=True)
    create = commands.add_parser("upload")
    create.add_argument("--workspace", type=Path, required=True)
    create.add_argument("--source", required=True, help="Name of the immutable source snapshot")
    create.add_argument("--part-mib", type=int, default=1024, choices=range(1, 1025), metavar="1..1024")
    create.add_argument("--reserve-gib", type=int, default=0, help="Free space to preserve on the workspace filesystem")
    create.add_argument("--storage", default=DEEP_ARCHIVE, choices=[DEEP_ARCHIVE, "STANDARD"])
    create.add_argument("--stage-only", action="store_true", help="Stage encrypted parts without contacting AWS")
    create.add_argument("producer", nargs=argparse.REMAINDER)
    publish_command = commands.add_parser("publish")
    publish_command.add_argument("--workspace", type=Path, required=True)
    retrieve = commands.add_parser("request")
    retrieve.add_argument("--days", type=int, default=7)
    retrieve.add_argument("--tier", choices=["Bulk", "Standard"], default="Bulk")
    commands.add_parser("download")
    args = parser.parse_args()
    os.umask(0o077)
    if not re.fullmatch(r"[a-zA-Z0-9._/-]+", args.prefix) or args.prefix.startswith("/") or any(
        segment in {"", ".", ".."} for segment in args.prefix.split("/")
    ):
        parser.error("Use a nonempty S3 prefix with ordinary path segments")
    if not args.key_file.is_file() or args.key_file.stat().st_mode & 0o077 or not args.key_file.stat().st_size:
        parser.error("The key file must be a nonempty private regular file (chmod 600)")
    if args.action == "upload":
        if args.reserve_gib < 0:
            parser.error("--reserve-gib must be nonnegative")
        if args.producer[:1] == ["--"]:
            args.producer.pop(0)
        if not args.producer:
            parser.error("Supply the export command after --")
        args.workspace.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.action in {"upload", "publish"}:
        if args.workspace.stat().st_mode & 0o077:
            parser.error("The workspace must be private (chmod 700)")
        with (args.workspace / "lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if args.action == "upload":
                upload(args, args.workspace)
            else:
                publish_staged(args, args.workspace)
    else:
        with tempfile.TemporaryDirectory(prefix="offsite-restore-") as directory:
            work = Path(directory)
            manifest = read_manifest(args, work)
            if args.action == "request":
                request(args, manifest)
            else:
                download(args, manifest, work)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f"Offsite archive: {error}")
