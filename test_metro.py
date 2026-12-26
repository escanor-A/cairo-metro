import unittest

import metro
import network


class TheNetworkItself(unittest.TestCase):
    def test_there_are_84_distinct_stations(self):
        self.assertEqual(len(network.NAMES), 84)

    def test_every_station_has_an_arabic_name(self):
        for station, arabic in network.NAMES.items():
            self.assertTrue(arabic.strip(), station)

    def test_five_stations_are_interchanges(self):
        lines_at = {}
        for line, stations in network.PATHS:
            for station in stations:
                lines_at.setdefault(station, set()).add(line)
        shared = {station for station, lines in lines_at.items() if len(lines) > 1}
        self.assertEqual(shared, {"Sadat", "Al-Shohadaa", "Nasser", "Attaba", "Cairo University"})

    def test_the_network_is_connected(self):
        neighbours, _ = metro.build()
        seen = {"Helwan"}
        queue = ["Helwan"]
        while queue:
            station = queue.pop()
            for other in neighbours[station]:
                if other not in seen:
                    seen.add(other)
                    queue.append(other)
        self.assertEqual(len(seen), 84)

    def test_line_three_is_a_trunk_and_two_branches(self):
        paths = [stations for line, stations in network.PATHS if line == "Line 3"]
        self.assertEqual(len(paths), 3)
        self.assertEqual(paths[0][-1], "Kit Kat")
        self.assertEqual(paths[1][0], "Kit Kat")
        self.assertEqual(paths[2][0], "Kit Kat")


class ReadingStationNames(unittest.TestCase):
    def test_an_exact_name(self):
        self.assertEqual(metro.resolve("Sadat"), "Sadat")

    def test_an_arabic_name(self):
        self.assertEqual(metro.resolve("العتبة"), "Attaba")

    def test_lower_case_and_a_hyphen(self):
        self.assertEqual(metro.resolve("al-shohadaa"), "Al-Shohadaa")

    def test_an_alias(self):
        self.assertEqual(metro.resolve("giza"), "Giza station")
        self.assertEqual(metro.resolve("kitkat"), "Kit Kat")

    def test_a_partial_name_that_fits_once(self):
        self.assertEqual(metro.resolve("mansour"), "Adly Mansour")

    def test_an_unknown_name_is_refused(self):
        with self.assertRaises(SystemExit):
            metro.resolve("Alexandria")


class Routes(unittest.TestCase):
    def test_the_same_station_is_zero_stops(self):
        result = metro.route("Maadi", "Maadi")
        self.assertEqual((result["stops"], result["changes"]), (0, 0))

    def test_one_stop(self):
        result = metro.route("Helwan", "Ain Helwan")
        self.assertEqual((result["stops"], result["changes"]), (1, 0))

    def test_one_line_no_change(self):
        result = metro.route("Giza station", "Attaba")
        self.assertEqual((result["stops"], result["changes"]), (8, 0))
        self.assertEqual(len(result["segments"]), 1)

    def test_a_change_at_sadat(self):
        result = metro.route("Helwan", "Cairo University")
        self.assertEqual((result["stops"], result["changes"]), (22, 1))
        self.assertEqual([segment["line"] for segment in result["segments"]], ["Line 1", "Line 2"])
        self.assertEqual(result["segments"][0]["stations"][-1], "Sadat")

    def test_a_change_at_al_shohadaa(self):
        result = metro.route("New El-Marg", "Shubra El-Kheima")
        self.assertEqual((result["stops"], result["changes"]), (20, 1))
        self.assertEqual(result["segments"][0]["stations"][-1], "Al-Shohadaa")

    def test_the_two_line_three_branches_meet_at_kit_kat(self):
        result = metro.route("Rod al-Farag Corridor", "Cairo University")
        self.assertEqual((result["stops"], result["changes"]), (11, 0))
        stations = result["segments"][0]["stations"]
        self.assertIn("Kit Kat", stations)
        self.assertIn("Sudan", stations)
        self.assertIn("Tawfikia", stations)

    def test_the_stops_add_up(self):
        result = metro.route("Helwan", "Adly Mansour")
        counted = sum(len(segment["stations"]) - 1 for segment in result["segments"])
        self.assertEqual(counted, result["stops"])

    def test_a_route_written_in_arabic(self):
        result = metro.route("حلوان", "جامعة القاهرة")
        self.assertEqual(result["start"], "Helwan")
        self.assertEqual(result["end"], "Cairo University")

    def test_the_text_says_the_stops_and_the_lines(self):
        text = metro.describe(metro.route("Helwan", "Cairo University"))
        self.assertIn("22 stops, 1 change", text)
        self.assertIn("Line 1: Helwan -> Sadat", text)
        self.assertIn("Line 2: Sadat -> Cairo University", text)


if __name__ == "__main__":
    unittest.main()
