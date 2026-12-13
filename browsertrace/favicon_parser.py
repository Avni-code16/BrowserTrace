
import sqlite3
import json
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse


def convert_expiry(timestamp_ms):
    """Convert Firefox millisecond Unix timestamp to UTC."""
    if not timestamp_ms:
        return None

    return datetime.fromtimestamp(
        timestamp_ms / 1000,
        tz=timezone.utc
    ).isoformat()


def parse_favicons(database_path):
    database_uri = Path(database_path).resolve().as_uri() + "?mode=ro"

    conn = sqlite3.connect(database_uri, uri=True)
    conn.row_factory = sqlite3.Row

    query = """
    SELECT
        p.id AS page_id,
        p.page_url,
        i.id AS icon_id,
        i.icon_url,
        i.width,
        i.root,
        i.expire_ms AS icon_expiry_raw,
        m.expire_ms AS mapping_expiry_raw,
        i.flags
    FROM moz_pages_w_icons AS p
    JOIN moz_icons_to_pages AS m
        ON p.id = m.page_id
    JOIN moz_icons AS i
        ON m.icon_id = i.id
    ORDER BY p.id, i.id
    """

    rows = conn.execute(query).fetchall()

    results = []

    for row in rows:
        page_url = row["page_url"]
        page_host = urlparse(page_url).hostname

        results.append({
            "page_id": row["page_id"],
            "page_url": page_url,
            "page_host": page_host,
            "icon_id": row["icon_id"],
            "icon_url": row["icon_url"],
            "width": row["width"],
            "root": row["root"],
            "icon_expiry_raw": row["icon_expiry_raw"],
            "icon_expiry_utc": convert_expiry(
                row["icon_expiry_raw"]
            ),
            "mapping_expiry_raw": row["mapping_expiry_raw"],
            "mapping_expiry_utc": convert_expiry(
                row["mapping_expiry_raw"]
            ),
            "flags": row["flags"]
        })

    conn.close()

    return results



def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Analyse Firefox favicon records."
    )

    parser.add_argument(
        "--database",
        required=True,
        help="Path to Firefox favicons.sqlite"
    )

    parser.add_argument(
        "--output",
        required=True,
        help="Path for the JSON report"
    )

    args = parser.parse_args()

    database = args.database
    output = Path(args.output)

    favicons = parse_favicons(database)

    report = {
        "total_page_icon_relationships": len(favicons),
        "unique_pages": len({
            item["page_url"] for item in favicons
        }),
        "unique_icons": len({
            item["icon_id"] for item in favicons
        }),
        "favicons": favicons,
        "interpretation": (
            "Favicon records indicate stored page-icon associations. "
            "They do not independently establish direct user navigation "
            "or prove history deletion or tampering."
        )
    }

    output.parent.mkdir(parents=True, exist_ok=True)

    with open(output, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\n===== BrowserTrace Favicon Analysis =====")
    print("Page-icon relationships:", report["total_page_icon_relationships"])
    print("Unique pages:", report["unique_pages"])
    print("Unique icons:", report["unique_icons"])
    print("\nReport:", output.resolve())


if __name__ == "__main__":
    main()
