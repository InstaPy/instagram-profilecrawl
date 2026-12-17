#!/usr/bin/env python3
"""Create a local inventory from your own Instagram data export."""

import argparse
import json

from util.instagram_export_audit import build_audit


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Audit records in your own Instagram account export. "
            "No Instagram login, scraping, or network access is used."
        )
    )
    parser.add_argument(
        "export",
        help="path to the extracted Instagram export directory or its ZIP file",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="instagram_audit.json",
        help="report path (default: instagram_audit.json)",
    )
    arguments = parser.parse_args()

    report = build_audit(arguments.export)
    with open(arguments.output, "w", encoding="utf-8") as destination:
        json.dump(report, destination, indent=2, ensure_ascii=False)
        destination.write("\n")

    print("Instagram account export audit: {}".format(arguments.output))
    for category, result in report["categories"].items():
        print(
            "  {:10} {:18} {:>6} records".format(
                category, result["status"], len(result["records"])
            )
        )
    overlap = report["relationships"]["mutual_followers_following"]
    print(
        "  mutual followers/following: {}".format(
            overlap["count"] if overlap["count"] is not None else "not in export"
        )
    )
    print("  profile visitors: unavailable from Instagram export")


if __name__ == "__main__":
    main()
