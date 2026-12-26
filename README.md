# cairo-metro

Which line to take, where to change, and how many stops, for a trip on the Cairo Metro.

```bash
python metro.py Helwan "Cairo University"
```

```
Helwan (حلوان) -> Cairo University (جامعة القاهرة)
  22 stops, 1 change
  Line 1: Helwan -> Sadat (18 stops)
  Line 2: Sadat -> Cairo University (4 stops)
```

```bash
python metro.py "Rod al-Farag Corridor" "Cairo University"
```

```
Rod al-Farag Corridor (محور روض الفرج) -> Cairo University (جامعة القاهرة)
  11 stops, 0 changes
  Line 3: Rod al-Farag Corridor -> Cairo University (11 stops)
```

Station names work in English or Arabic, in any case, with or without hyphens: `python metro.py "العتبة" "المنيب"`.

## The problem

The Cairo Metro is three lines and five interchanges. The interchanges are the whole difficulty: a trip that looks short on the map can need two changes, and the change has to happen at the one station where both lines call (Sadat, Al-Shohadaa, Nasser, Attaba or Cairo University).

Line 3 adds a trap. It is not one straight line: it runs from Adly Mansour to Kit Kat and then **splits**, one branch to Rod al-Farag Corridor and one to Cairo University. Any list that treats Line 3 as a single chain of stations will happily send you from Rod al-Farag Corridor to Cairo University in six stops, through a link that does not exist. The real trip goes back through Kit Kat.

## What it does

- Builds the network as a graph: one edge between neighbouring stations, and a change of line at a shared station.
- Finds the route with the fewest stops, and among those the fewest changes. A change does not count as a stop.
- Prints the route line by line, with the station where you change and the number of stops on each leg.
- Reads station names in English or Arabic, and forgives case, hyphens and the alef forms in Arabic spelling.
- Lists a line's stations in order with `--list "Line 3"`.

## The data, and where it comes from

`network.py` holds the network: 84 distinct stations and 89 station entries across three lines, with the Arabic name of each station.

It was transcribed on 2026-12-26 from the station tables on
`https://en.wikipedia.org/wiki/List_of_Cairo_Metro_stations`, keeping the published station order. The two branches of Line 3 come from the Line 3 phase descriptions on `https://en.wikipedia.org/wiki/Cairo_Metro`: phase 3B runs from Kit Kat to Rod al-Farag Corridor, and phase 3C runs from Kit Kat to Cairo University.

The five interchanges are Sadat (Lines 1 and 2), Al-Shohadaa (Lines 1 and 2), Nasser (Lines 1 and 3), Attaba (Lines 2 and 3) and Cairo University (Lines 2 and 3). A test checks that the data has exactly these five and no others, that every station has a neighbour, and that the whole network is connected.

## What it does not do

- No fares. The ticket price depends on the number of stations and changes by decree, and there is no official machine-readable tariff to point at, so this tool does not print a price.
- No travel times, no timetable, no service hours, no live disruption or closure information.
- No Cairo LRT, monorail, bus or microbus. Metro lines 1, 2 and 3 only.
- The network is a snapshot of the source page on 2026-12-26. New stations and extensions will not appear until `network.py` is updated.

## Files

- `metro.py` - the routing tool, standard library only.
- `network.py` - the station data and the line order.
- `test_metro.py` - 20 tests, no network.

## Run the tests

```bash
python -m unittest -q test_metro
```
