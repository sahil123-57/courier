import unittest

from courier.calc import calc_amount, haversine_km, lane_type, nearest_hub


class TestLanes(unittest.TestCase):
    def test_same_city_is_local(self):
        self.assertEqual(lane_type("IN", "MH", "Pune", "IN", "MH", "pune"), "Local")

    def test_same_state_is_regional(self):
        self.assertEqual(lane_type("IN", "MH", "Pune", "IN", "MH", "Mumbai"), "Regional")

    def test_other_state_is_national(self):
        self.assertEqual(lane_type("IN", "DL", "Delhi", "IN", "MH", "Pune"), "National")

    def test_other_country_is_international(self):
        self.assertEqual(lane_type("IN", "DL", "Delhi", "US", "NY", "New York"), "International")

    def test_a_new_country_needs_no_setup(self):
        self.assertEqual(lane_type("NP", "P3", "Kathmandu", "NP", "P3", "Lalitpur"), "Regional")


class TestAmount(unittest.TestCase):
    def test_base_plus_weight(self):
        self.assertEqual(calc_amount(50, 12, 2), 74)

    def test_distance_is_charged(self):
        self.assertEqual(calc_amount(80, 18, 2, per_km=0.03, distance=1000), 146)

    def test_minimum_charge_applies(self):
        self.assertEqual(calc_amount(10, 1, 1, minimum=60), 60)

    def test_heavier_parcels_cost_more(self):
        self.assertGreater(calc_amount(50, 12, 10), calc_amount(50, 12, 1))


class TestDistance(unittest.TestCase):
    def test_delhi_to_pune(self):
        km = haversine_km((28.6139, 77.2090), (18.5204, 73.8567))
        self.assertTrue(1100 < km < 1250)

    def test_missing_coordinates_give_zero(self):
        self.assertEqual(haversine_km(None, (1, 1)), 0)


class TestNearestHub(unittest.TestCase):
    HUBS = [("Delhi Hub", (28.61, 77.21)), ("Pune Hub", (18.52, 73.86)), ("No Coords", None)]

    def test_picks_the_closest_hub(self):
        self.assertEqual(nearest_hub((19.99, 73.79), self.HUBS), "Pune Hub")  # Nashik

    def test_works_across_countries(self):
        self.assertEqual(nearest_hub((27.71, 85.32), self.HUBS), "Delhi Hub")  # Kathmandu

    def test_unknown_place_gives_none(self):
        self.assertIsNone(nearest_hub(None, self.HUBS))
