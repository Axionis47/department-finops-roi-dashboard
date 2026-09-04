import argparse
from pathlib import Path

from finops.adapters.inbound.focus import import_focus
from finops.application import EventConflict
from finops.bootstrap import create_finops
from fixtures.scenario import demo_events


def main():
    parser = argparse.ArgumentParser(
        description="Load data for the AI FinOps dashboard"
    )
    parser.add_argument(
        "--database", type=Path, help="SQLite path, defaults to FINOPS_DB or .data"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("seed", help="Load the reproducible dashboard scenario")
    focus = commands.add_parser("import-focus", help="Load billed USD from a FOCUS CSV")
    focus.add_argument("csv", type=Path)
    focus.add_argument("--department", required=True)
    focus.add_argument("--line-id-column", default="Id")
    args = parser.parse_args()

    try:
        service = create_finops(args.database)
        if args.command == "seed":
            events = demo_events()
        else:
            events = import_focus(args.csv, args.department, args.line_id_column)
        result = service.ingest(events)
    except (EventConflict, ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Inserted {result.inserted} events. Skipped {result.duplicates} duplicates.")


if __name__ == "__main__":
    main()
