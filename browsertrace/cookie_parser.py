
import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from collections import Counter


def convert_timestamp(timestamp, unit):
    """Convert a Unix timestamp into UTC."""

    if timestamp is None:
        return None

    try:
        if unit == "microseconds":
            timestamp = timestamp / 1_000_000

        return datetime.fromtimestamp(
            timestamp,
            tz=timezone.utc
        ).isoformat()

    except (ValueError, OverflowError, OSError):
        return None


def extract_cookies(database_path):

    database_path = Path(database_path).resolve()

    if not database_path.is_file():
        raise FileNotFoundError(database_path)

    connection = sqlite3.connect(
        database_path.as_uri() + "?mode=ro",
        uri=True
    )

    connection.row_factory = sqlite3.Row

    try:
        query = """
            SELECT
                id,
                name,
                host,
                path,
                expiry,
                creationTime,
                lastAccessed,
                isSecure,
                isHttpOnly,
                sameSite,
                isPartitionedAttributeSet

            FROM moz_cookies

            ORDER BY host, name
        """

        rows = connection.execute(query).fetchall()

        cookies = []

        for row in rows:

            cookies.append({
                "cookie_id": row["id"],
                "name": row["name"],
                "host": row["host"],
                "path": row["path"],

                "expiry_raw": row["expiry"],
                "expiry_utc": convert_timestamp(
                    row["expiry"], "seconds"
                ),

                "creation_time_raw": row["creationTime"],
                "creation_time_utc": convert_timestamp(
                    row["creationTime"], "microseconds"
                ),

                "last_accessed_raw": row["lastAccessed"],
                "last_accessed_utc": convert_timestamp(
                    row["lastAccessed"], "microseconds"
                ),

                "is_secure": bool(row["isSecure"]),
                "is_http_only": bool(row["isHttpOnly"]),
                "same_site_raw": row["sameSite"],
                "is_partitioned": bool(
                    row["isPartitionedAttributeSet"]
                )
            })

        host_counts = Counter(
            cookie["host"] for cookie in cookies
        )

        return {
            "source": database_path.name,
            "total_cookies": len(cookies),
            "unique_hosts": len(host_counts),
            "host_summary": [
                {
                    "host": host,
                    "cookie_count": count
                }
                for host, count in sorted(host_counts.items())
            ],
            "cookies": cookies
        }

    finally:
        connection.close()


def main():

    parser = argparse.ArgumentParser(
        description="BrowserTrace Firefox Cookie Parser"
    )

    parser.add_argument(
        "--database",
        default="evidence/baseline/cookies.sqlite"
    )

    parser.add_argument(
        "--output",
        default="reports/cookies.json"
    )

    args = parser.parse_args()

    results = extract_cookies(args.database)

    output_path = Path(args.output)
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(
            results,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n===== BrowserTrace Cookie Analysis =====")
    print(f"Total cookies: {results['total_cookies']}")
    print(f"Unique hosts: {results['unique_hosts']}")
    print(f"Report: {output_path.resolve()}")


if __name__ == "__main__":
    main()
