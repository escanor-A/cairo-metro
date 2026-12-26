#!/usr/bin/env python3
"""Find a Cairo Metro route: which line, where to change, how many stops.

    python metro.py Helwan "Cairo University"
    python metro.py --list "Line 3"

The network itself is in network.py, transcribed from Wikipedia on 2026-12-26.
"""

import argparse
import heapq
import sys

import network

HARAKAT = "ًٌٍَُِّْـ"
YAA = "ى"


def normalize(text):
    """One spelling for matching: no harakat, no alef forms, no spaces, lower case."""
    text = text.strip().lower()
    text = "".join(ch for ch in text if ch not in HARAKAT)
    text = text.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ٱ", "ا")
    text = text.replace(YAA, "ي").replace("ة", "ه")
    for junk in ("-", "_", ".", "'", "’"):
        text = text.replace(junk, " ")
    return " ".join(text.split())


def squeeze(text):
    return normalize(text).replace(" ", "")


def resolve(text):
    """Turn what the user typed into a published station name."""
    if text in network.NAMES:
        return text

    wanted = normalize(text)
    for station in network.NAMES:
        if normalize(station) == wanted:
            return station
    for station, arabic in network.NAMES.items():
        if normalize(arabic) == wanted:
            return station

    for alias, station in network.ALIASES.items():
        if normalize(alias) == wanted:
            return station

    if len(squeeze(text)) >= 3:
        hits = [station for station in network.NAMES
                if squeeze(text) in squeeze(station) or squeeze(text) in squeeze(network.NAMES[station])]
        if len(hits) == 1:
            return hits[0]
        if len(hits) > 1:
            raise SystemExit("%r matches %d stations: %s"
                             % (text, len(hits), ", ".join(sorted(hits)[:8])))

    raise SystemExit("no station called %r. Try --list to see the names." % text)


def build():
    """Neighbours one stop away, and which lines call at each station."""
    neighbours = {station: set() for station in network.NAMES}
    lines_at = {station: set() for station in network.NAMES}
    for line, stations in network.PATHS:
        for station in stations:
            lines_at[station].add(line)
        for here, there in zip(stations, stations[1:]):
            neighbours[here].add(there)
            neighbours[there].add(here)
    return neighbours, lines_at


def route(start, end):
    """Fewest stops first, then fewest changes. A change costs no stop."""
    neighbours, lines_at = build()
    start, end = resolve(start), resolve(end)

    if start == end:
        return {"start": start, "end": end, "stops": 0, "changes": 0, "segments": []}

    best = {}
    came_from = {}
    heap = []
    for line in sorted(lines_at[start]):
        state = (start, line)
        best[state] = (0, 0)
        heapq.heappush(heap, (0, 0, start, line))

    goal = None
    while heap:
        stops, changes, station, line = heapq.heappop(heap)
        state = (station, line)
        if best.get(state, (10 ** 9, 10 ** 9)) < (stops, changes):
            continue
        if station == end:
            goal = state
            break
        for other in sorted(lines_at[station]):
            if other == line:
                continue
            nxt = (station, other)
            cost = (stops, changes + 1)
            if cost < best.get(nxt, (10 ** 9, 10 ** 9)):
                best[nxt] = cost
                came_from[nxt] = state
                heapq.heappush(heap, (cost[0], cost[1], station, other))
        for other in sorted(neighbours[station]):
            if line not in lines_at[other]:
                continue
            nxt = (other, line)
            cost = (stops + 1, changes)
            if cost < best.get(nxt, (10 ** 9, 10 ** 9)):
                best[nxt] = cost
                came_from[nxt] = state
                heapq.heappush(heap, (cost[0], cost[1], other, line))

    if goal is None:
        raise SystemExit("no route from %s to %s" % (start, end))

    steps = [goal]
    while steps[-1] in came_from:
        steps.append(came_from[steps[-1]])
    steps.reverse()

    segments = []
    for station, line in steps:
        if segments and segments[-1]["line"] == line:
            segments[-1]["stations"].append(station)
        else:
            segments.append({"line": line, "stations": [station]})

    return {"start": start, "end": end,
            "stops": best[goal][0], "changes": best[goal][1], "segments": segments}


def describe(result):
    start, end = result["start"], result["end"]
    lines = ["%s (%s) -> %s (%s)"
             % (start, network.NAMES[start], end, network.NAMES[end])]
    stops, changes = result["stops"], result["changes"]
    lines.append("  %d stop%s, %d change%s"
                 % (stops, "" if stops == 1 else "s", changes, "" if changes == 1 else "s"))
    for segment in result["segments"]:
        stations = segment["stations"]
        if len(stations) == 1:
            continue
        lines.append("  %s: %s -> %s (%d stop%s)"
                     % (segment["line"], stations[0], stations[-1], len(stations) - 1,
                        "" if len(stations) == 2 else "s"))
    return "\n".join(lines)


def list_line(which):
    wanted = normalize(which)
    printed = 0
    for line, stations in network.PATHS:
        if normalize(line) != wanted:
            continue
        printed += 1
        print("%s (%d stations):" % (line, len(stations)))
        for station in stations:
            print("  %-30s %s" % (station, network.NAMES[station]))
    if not printed:
        raise SystemExit("no line called %r. Lines are: %s"
                         % (which, ", ".join(sorted({line for line, _ in network.PATHS}))))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Plan a Cairo Metro route.")
    parser.add_argument("start", nargs="?", help="station you start at")
    parser.add_argument("end", nargs="?", help="station you want")
    parser.add_argument("--list", metavar="LINE", help="print the stations of a line")
    args = parser.parse_args(argv)

    if args.list:
        list_line(args.list)
        return 0

    if not args.start or not args.end:
        parser.error("give a start and an end station, or --list LINE")

    print(describe(route(args.start, args.end)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
