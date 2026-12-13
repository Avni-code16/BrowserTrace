import argparse
import json
from pathlib import Path
from urllib.parse import urlparse


def normalize_host(host):
    """Normalize a hostname for domain comparison."""

    if not host:
        return None

    return host.lower().strip().rstrip(".").lstrip(".")


def domain_matches(history_host, cookie_host):
    """Check whether a cookie domain applies to a history hostname."""

    history_host = normalize_host(history_host)
    cookie_host = normalize_host(cookie_host)

    if not history_host or not cookie_host:
        return False

    return (
        history_host == cookie_host
        or history_host.endswith("." + cookie_host)
    )


def correlate(history_path, cookies_path):

    with open(history_path, encoding="utf-8") as file:
        history_data = json.load(file)

    with open(cookies_path, encoding="utf-8") as file:
        cookie_data = json.load(file)

    history_hosts = set()
    cookie_hosts = set()

    for visit in history_data["visits"]:
        hostname = urlparse(visit["url"]).hostname

        if hostname:
            history_hosts.add(normalize_host(hostname))

    for cookie in cookie_data["cookies"]:
        hostname = normalize_host(cookie["host"])

        if hostname:
            cookie_hosts.add(hostname)

    matches = []

    for history_host in sorted(history_hosts):
        for cookie_host in sorted(cookie_hosts):

            if domain_matches(history_host, cookie_host):
                matches.append({
                    "history_host": history_host,
                    "cookie_domain": cookie_host,
                    "relationship": "DOMAIN_MATCH"
                })

    history_without_cookies = [
        host for host in sorted(history_hosts)
        if not any(
            domain_matches(host, cookie_host)
            for cookie_host in cookie_hosts
        )
    ]

    cookies_without_history = [
        host for host in sorted(cookie_hosts)
        if not any(
            domain_matches(history_host, host)
            for history_host in history_hosts
        )
    ]

    return {
        "history_domains": sorted(history_hosts),
        "cookie_domains": sorted(cookie_hosts),
        "matching_domains": matches,
        "history_domains_without_matching_cookies":
            history_without_cookies,
        "cookie_domains_without_matching_history":
            cookies_without_history,
        "interpretation": (
            "Domain matches indicate overlapping browser artifacts. "
            "They do not independently establish direct user navigation "
            "or prove deletion or tampering."
        )
    }

def main():

    parser = argparse.ArgumentParser(
        description="BrowserTrace Cross-Artifact Correlation"
    )

    parser.add_argument(
        "--history",
        required=True,
        help="Path to history JSON report"
    )

    parser.add_argument(
        "--cookies",
        required=True,
        help="Path to cookie JSON report"
    )

    parser.add_argument(
        "--output",
        default="reports/correlation.json",
        help="Output JSON report path"
    )

    args = parser.parse_args()

    results = correlate(args.history, args.cookies)

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    with open(output, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4)

    print("\n===== BrowserTrace Correlation =====")
    print("History domains:", len(results["history_domains"]))
    print("Cookie domains:", len(results["cookie_domains"]))
    print("Domain matches:", len(results["matching_domains"]))

    print("\nHistory domains without matching cookies:")
    for host in results["history_domains_without_matching_cookies"]:
        print(" -", host)

    print("\nCookie domains without matching history:")
    for host in results["cookie_domains_without_matching_history"]:
        print(" -", host)

    print("\nReport:", output.resolve())


if __name__ == "__main__":
    main()
