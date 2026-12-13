
import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


# Firefox visit type constants
VISIT_TYPES = {
    1: "LINK",
    2: "TYPED",
    3: "BOOKMARK",
    4: "EMBED",
    5: "REDIRECT_PERMANENT",
    6: "REDIRECT_TEMPORARY",
    7: "DOWNLOAD",
    8: "FRAMED_LINK",
    9: "RELOAD"
}


def convert_timestamp(timestamp):
    """Convert Firefox microseconds since Unix epoch to UTC."""

    if timestamp is None:
        return None

    try:
        seconds = timestamp / 1_000_000

        return datetime.fromtimestamp(
            seconds,
            tz=timezone.utc
        ).isoformat()

    except (ValueError, OverflowError, OSError):
        return None


def build_navigation_chains(visits):
    """
    Group Firefox visits using their from_visit relationships.

    Each chain represents recorded navigation relationships,
    not necessarily deliberate user actions.
    """

    # Create a lookup: visit ID -> visit record
    visit_lookup = {
        visit["visit_id"]: visit
        for visit in visits
    }

    chains = {}

    for visit in visits:

        path = []
        positions = {}
        current_id = visit["visit_id"]

        unresolved_parent = None
        status = "complete"
        root_id = None

        # Follow parent relationships until we reach a root,
        # a missing parent, or a cycle.
        while True:

            if current_id in positions:
                # A cycle exists in the recorded relationships.
                cycle_nodes = path[positions[current_id]:]
                root_id = min(cycle_nodes)
                status = "cycle_detected"
                break

            positions[current_id] = len(path)
            path.append(current_id)

            current_visit = visit_lookup[current_id]
            parent_id = current_visit["from_visit"]

            # No parent means we reached the root visit.
            if parent_id in (None, 0):
                root_id = current_id
                break

            # The referenced parent is absent from the database.
            if parent_id not in visit_lookup:
                root_id = current_id
                unresolved_parent = parent_id
                status = "unresolved_parent"
                break

            current_id = parent_id

        # Use the root and relationship status to group visits.
        chain_key = (status, root_id, unresolved_parent)

        if chain_key not in chains:
            chains[chain_key] = {
                "root_visit_id": root_id,
                "status": status,
                "unresolved_parent_id": unresolved_parent,
                "visits": []
            }

        chains[chain_key]["visits"].append(visit)

    # Prepare the final JSON-friendly output.
    results = []

    for chain in chains.values():

        chain_visits = sorted(
            chain["visits"],
            key=lambda item: item["visit_date_raw"]
        )

        results.append({
             "root_visit_id": chain["root_visit_id"],
             "status": chain["status"],
             "unresolved_parent_id": chain["unresolved_parent_id"],
             "visit_count": len(chain_visits),

             "visits": [
                 {
                     "visit_id": item["visit_id"],
                     "url": item["url"],
                     "title": item["title"],
                     "visit_type": item["visit_type"],
                     "visit_type_name": item["visit_type_name"],
                     "from_visit": item["from_visit"],
                     "timestamp_utc": item["visit_time_utc"]
                  }
                  for item in chain_visits
               ]
       })
    return sorted(
        results,
        key=lambda item: item["root_visit_id"]
    )

def extract_history(database_path):

    database_path = Path(database_path).resolve()

    if not database_path.is_file():
        raise FileNotFoundError(database_path)

    # Open the acquired database in read-only mode.
    connection = sqlite3.connect(
        database_path.as_uri() + "?mode=ro",
        uri=True
    )

    connection.row_factory = sqlite3.Row

    try:
        query = """
            SELECT
                h.id AS visit_id,
                p.id AS place_id,
                p.url,
                p.title,
                h.visit_date,
                h.visit_type,
                h.from_visit,
                h.session,
                h.source

            FROM moz_historyvisits AS h

            JOIN moz_places AS p
                ON h.place_id = p.id

            ORDER BY h.visit_date ASC
        """

        rows = connection.execute(query).fetchall()

        visits = []

        for row in rows:

            raw_timestamp = row["visit_date"]
            raw_type = row["visit_type"]

            visits.append({
                "visit_id": row["visit_id"],
                "place_id": row["place_id"],
                "url": row["url"],
                "title": row["title"],
                "visit_date_raw": raw_timestamp,
                "visit_time_utc": convert_timestamp(
                    raw_timestamp
                ),
                "visit_type": raw_type,
                "visit_type_name": VISIT_TYPES.get(
                    raw_type,
                    "UNKNOWN"
                ),
                "from_visit": row["from_visit"],
                "session": row["session"],
                "source": row["source"]
            })

        unique_urls = len({
            visit["url"] for visit in visits
        })
        navigation_chains = build_navigation_chains(visits)
        return {
            "source": database_path.name,
            "total_visits": len(visits),
            "unique_urls": unique_urls,
            "total_navigation_chains": len(navigation_chains),
            "navigation_chains": navigation_chains,
            "visits": visits
        }


    finally:
        connection.close()


def main():

    parser = argparse.ArgumentParser(
        description="BrowserTrace Firefox History Parser"
    )

    parser.add_argument(
        "--database",
        default="evidence/baseline/places.sqlite"
    )

    parser.add_argument(
        "--output",
        default="reports/history.json"
    )

    args = parser.parse_args()

    results = extract_history(args.database)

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

    print("\n===== BrowserTrace History Analysis =====")
    print(f"Total visits: {results['total_visits']}")
    print(f"Unique URLs: {results['unique_urls']}")
    print(f"Report: {output_path.resolve()}")


if __name__ == "__main__":
    main()
