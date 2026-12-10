import json
from pathlib import Path
import unittest

from incident_trace import analyse


class TraceTests(unittest.TestCase):
    def setUp(self):
        self.trace = json.loads((Path(__file__).parent / "examples/boundary-case.json").read_text())

    def test_margin(self):
        result = analyse(self.trace)
        self.assertEqual(result["remaining_clearance_mm"], [-6, 10])
        self.assertEqual(result["clearance_result"], "boundary_within_uncertainty")
        self.assertEqual(result["stage_bounds_ms"]["stop_accepted_to_zero_tx"], [2, 6])

    def test_missing_observation(self):
        del self.trace["events"]["zero_received"]
        self.assertEqual(analyse(self.trace)["clearance_result"], "insufficient_evidence")

    def test_order(self):
        self.trace["events"]["zero_received"]["time_ms"] = 5
        with self.assertRaises(ValueError):
            analyse(self.trace)

    def test_outcomes(self):
        for travel, outcome in [(170, "inside_for_this_trace"), (220, "overrun_for_this_trace")]:
            self.trace["distance"]["travel_mm"] = travel
            self.assertEqual(analyse(self.trace)["clearance_result"], outcome)

    def test_invalid_uncertainty(self):
        self.trace["distance"]["travel_error_mm"] = -1
        with self.assertRaises(ValueError):
            analyse(self.trace)
