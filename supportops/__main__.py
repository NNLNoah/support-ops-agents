"""Command line used by the agents. Plain code owns state; agents only make judgements."""
import argparse
import json
import sys
from pathlib import Path

from . import publish, scoring, store


def main(argv=None, root=None):
    root = Path(root or Path(__file__).resolve().parent.parent)
    parser = argparse.ArgumentParser(prog="supportops")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("start", help="open a shift and write its tickets to state/pending.json")
    record = sub.add_parser("record", help="validate and save triage decisions")
    record.add_argument("file")
    sub.add_parser("report", help="write the report for the current shift")
    sub.add_parser("publish", help="commit state/ and push it to main")
    sub.add_parser("status", help="show progress")
    sub.add_parser("score", help="compare saved decisions with the answer key")
    sub.add_parser("reset", help="delete all saved state and start again")
    args = parser.parse_args(argv)

    try:
        if args.command == "start":
            shift = store.start_shift(root)
            print(json.dumps({"shift": shift["shift"], "waiting": [t["id"] for t in shift["tickets"]],
                              "tickets_file": "state/pending.json"}))
        elif args.command == "record":
            print(f"Saved {store.record(root, args.file)} decisions.")
        elif args.command == "report":
            print(store.write_report(root))
        elif args.command == "publish":
            print(f"Pushed {publish.publish(root)} to {publish.BRANCH}.")
        elif args.command == "status":
            print(json.dumps(store.status(root)))
        elif args.command == "score":
            print(scoring.render(scoring.score(root)))
        elif args.command == "reset":
            store.reset(root)
            print("State cleared.")
    except (store.StateError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
