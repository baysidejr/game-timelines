# Game timelines

Histories of video games as JSON files, free for everybody to use. Each one tells how a game was made, came out and
lived on, event by event, with a source for every event.

They exist so that nobody pays an AI twice for the same research. Many of them are written by Claude from what it found
on the web, and read by a person before they came here. They can still be wrong. If you find a mistake, please
correct it.

## Use them

| File | What it is |
|---|---|
| [`index.json`](index.json) | Every timeline, with the game's product IDs at GOG and app IDs at Steam |
| [`timelines/`](timelines) | The timelines. [`schema.json`](schema.json) describes them |
| [`weowntheshelf/`](weowntheshelf) | The same ones for **Import JSON** in the timeline editor of We Own The Shelf |

A program reads the index first, finds its game by the ID, and then gets that one file:

```text
https://raw.githubusercontent.com/baysidejr/game-timelines/main/index.json
```

`sha256` in the index changes whenever a timeline does.

Media Center does all of this by itself.

## Add or correct one

In Media Center, open Settings, then **Timelines**, and choose **Share**. That makes a pull request here for you.

By hand, add a file to `timelines/` and open a pull request:

- Name it after the game, a store and the ID there: `beneath-a-steel-sky-gog-1207658695.json`.
- There is one file for each game. Put its IDs at all stores into that one.
- Every event needs a source that says so. Give a date only as exactly as the source does.
- Write in your own words, as plain text.

`python tools/build.py --check` finds most mistakes. Leave `index.json` and `weowntheshelf/` alone, because they are
made from the timelines after each change.

## License

[CC0](LICENSE): no rights reserved. By adding a timeline you agree to that. The pages behind the sources belong to
their owners.
