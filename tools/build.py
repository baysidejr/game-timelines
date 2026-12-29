#!/usr/bin/env python3
"""Checks every timeline, then writes `index.json` and the files for We Own The Shelf.

With `--check` it only checks. Needs `pip install jsonschema`.
"""

import calendar
import hashlib
import json
import re
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
STORES = ("gog", "steam")
NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*\.json")
MARKUP = re.compile(r"<[A-Za-z/!][^>]*>")
MOST_BYTES = 1_000_000
MOST_EVENTS = 200


def texts(value, path=""):
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from texts(item, f"{path}/{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from texts(item, f"{path}/{index}")


def is_real_day(date):
    year, month, day = (int(part) for part in date.split("-"))
    return year > 0 and day <= calendar.monthrange(year, month)[1]


def problems(document, validator):
    found = [
        f"/{'/'.join(map(str, error.absolute_path))}: {error.message}"
        for error in validator.iter_errors(document)
    ]
    if found:
        return found
    found += [f"{path}: write plain text, without HTML" for path, text in texts(document) if MARKUP.search(text)]
    events = [event for chapter in document["chapters"] for event in chapter["events"]]
    if len(events) > MOST_EVENTS:
        found.append(f"/chapters: more than {MOST_EVENTS} events")
    for what, items in (("chapter", document["chapters"]), ("event", events)):
        names = [item["id"] for item in items]
        found += [f"two {what}s have the ID {name}" for name in sorted({n for n in names if names.count(n) > 1})]
    found += [
        f"event {event['id']}: {event['date']} is no real day"
        for event in events
        if event["precision"] == "day" and not is_real_day(event["date"])
    ]
    return found


def for_we_own_the_shelf(document):
    """What the site's "Import JSON" in the timeline editor takes. It has one source for each event."""
    events = []
    for chapter in document["chapters"]:
        for event in chapter["events"]:
            first, *others = event["sources"]
            body = event["body"]
            if others:
                more = "\n\nMore sources:\n" + "\n".join(f"{other['label']}: {other['url']}" for other in others)
                body = body + more if len(body + more) <= 10_000 else body
            events.append({
                "stableId": event["id"],
                "chapterId": chapter["id"],
                "date": event["date"],
                "datePrecision": event["precision"],
                "displayDate": event["displayDate"],
                "isApproximate": event["approximate"],
                "title": event["title"],
                "summary": event["summary"],
                "body": body,
                "category": event["category"],
                "externalUrl": first["url"],
                "sourceLabel": first["label"],
                "isFeatured": event["featured"],
                "sortOrder": len(events),
            })
    return {
        "title": document["title"],
        "introduction": document["introduction"],
        "chapters": [
            {"id": chapter["id"], "title": chapter["title"], "sortOrder": order}
            for order, chapter in enumerate(document["chapters"])
        ],
        "events": events,
    }


def text_of(value):
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def main():
    validator = Draft202012Validator(json.loads((ROOT / "schema.json").read_text("utf-8")))
    failed = False
    owners = {}
    timelines = []
    pages = {}
    for file in sorted((ROOT / "timelines").iterdir()):
        name = file.relative_to(ROOT).as_posix()
        found = []
        document = None
        if file.is_symlink() or not file.is_file() or not NAME.fullmatch(file.name):
            found.append("name it like some-game-gog-123.json")
        elif file.stat().st_size > MOST_BYTES:
            found.append("this file is too large")
        else:
            try:
                document = json.loads(file.read_bytes())
                found = problems(document, validator)
            except (ValueError, RecursionError) as error:
                found.append(f"this is no JSON: {error}")
        if not found:
            game = document["game"]
            for store in STORES:
                for number in game.get(store, []):
                    other = owners.setdefault((store, number), name)
                    if other != name:
                        found.append(f"{other} is about {store} {number} already")
        if found:
            failed = True
            print(f"{name}\n  " + "\n  ".join(found))
            continue
        timelines.append({
            "file": name,
            "title": game["title"],
            **{store: game.get(store, []) for store in STORES},
            "events": sum(len(chapter["events"]) for chapter in document["chapters"]),
            "sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
        })
        pages[file.name] = for_we_own_the_shelf(document)
    if failed:
        return 1
    print(f"{len(timelines)} timelines are fine")
    if "--check" not in sys.argv:
        timelines.sort(key=lambda one: (one["title"].casefold(), one["file"]))
        index = {"schemaVersion": 1, "timelines": timelines}
        (ROOT / "index.json").write_text(text_of(index), "utf-8")
        shelf = ROOT / "weowntheshelf"
        shelf.mkdir(exist_ok=True)
        for old in shelf.glob("*.json"):
            old.unlink()
        for file_name, page in pages.items():
            (shelf / file_name).write_text(text_of(page), "utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
