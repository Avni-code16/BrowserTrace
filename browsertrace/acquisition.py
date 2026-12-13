
import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path


DATABASES = [
    "places.sqlite",
    "cookies.sqlite",
    "favicons.sqlite",
]

SIDECARS = ["-wal", "-shm", "-journal"]


def calculate_sha256(file_path):
    """Calculate the SHA-256 hash of a file."""

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def acquire_evidence(source, destination):

    source = Path(source).expanduser().resolve()
    destination = Path(destination).expanduser().resolve()

    if not source.is_dir():
        raise FileNotFoundError(
            f"Firefox profile not found: {source}"
        )

    if source == destination or source in destination.parents:
        raise ValueError(
            "Destination must not be inside the source profile."
        )

    destination.mkdir(parents=True, exist_ok=True)

    manifest = {
        "tool": "BrowserTrace",
        "acquisition_time": datetime.now(
            timezone.utc
        ).isoformat(),
        "source_profile": str(source),
        "evidence": []
    }

    for database in DATABASES:

        files_to_copy = [database]

        for suffix in SIDECARS:
            files_to_copy.append(database + suffix)

        for filename in files_to_copy:

            source_file = source / filename

            if not source_file.is_file():
                continue

            original_hash_before = calculate_sha256(source_file)

            destination_file = destination / filename

            shutil.copy2(source_file, destination_file)

            original_hash_after = calculate_sha256(source_file)
            acquired_hash = calculate_sha256(destination_file)

            entry = {
                "filename": filename,
                "original_sha256_before": original_hash_before,
                "original_sha256_after": original_hash_after,
                "acquired_sha256": acquired_hash,
                "integrity_match": (
                    original_hash_before == acquired_hash
                ),
                "source_stable_during_copy": (
                    original_hash_before == original_hash_after
                )
            }

            manifest["evidence"].append(entry)

            print(f"\nFile: {filename}")
            print(f"SHA-256: {acquired_hash}")
            print(f"Integrity match: {entry['integrity_match']}")

            if not entry["source_stable_during_copy"]:
                print("WARNING: Source changed during acquisition!")

    manifest_path = destination / "manifest.json"

    with open(manifest_path, "w") as file:
        json.dump(manifest, file, indent=4)

    print("\nAcquisition completed.")
    print(f"Manifest saved to: {manifest_path}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="BrowserTrace Firefox evidence acquisition"
    )

    parser.add_argument(
        "--source",
        required=True,
        help="Firefox profile directory"
    )

    parser.add_argument(
        "--destination",
        required=True,
        help="Evidence acquisition destination"
    )

    args = parser.parse_args()

    acquire_evidence(args.source, args.destination)
