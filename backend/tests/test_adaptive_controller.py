import unittest

from app.control.adaptive_controller import AdaptiveTrafficController


class FakeClock:
    def __init__(self):
        self.value = 0.0

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += seconds


class AdaptiveTrafficControllerTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.outputs = []
        self.controller = AdaptiveTrafficController(
            min_green_seconds=2,
            max_green_seconds=5,
            yellow_seconds=1,
            all_red_seconds=0.5,
            seconds_per_vehicle=0.5,
            camera_stale_seconds=20,
            ultrasonic_stale_seconds=3,
            output_callback=lambda phases: self.outputs.append(dict(phases)),
            time_fn=self.clock,
        )

    def tearDown(self):
        self.controller.shutdown()

    def test_highest_camera_demand_receives_green(self):
        self.controller.start()
        self.controller.update_camera(1, 8, "camera:0")
        self.controller.update_camera(2, 2, "camera:1")

        self.controller.tick()
        snapshot = self.controller.snapshot()

        self.assertEqual(snapshot["active_channel"], 1)
        self.assertEqual(snapshot["stage"], "GREEN")
        self.assertEqual(snapshot["channels"][0]["signal_phase"], "GREEN")
        self.assertTrue(all(
            channel["signal_phase"] == "RED"
            for channel in snapshot["channels"][1:]
        ))

    def test_competing_lane_is_served_after_yellow_and_all_red(self):
        self.controller.start()
        self.controller.update_camera(1, 10, "camera:0")
        self.controller.update_camera(2, 1, "camera:1")
        self.controller.tick()

        self.clock.advance(5)
        self.controller.tick()
        self.assertEqual(self.controller.snapshot()["stage"], "YELLOW")

        self.clock.advance(1)
        self.controller.tick()
        all_red = self.controller.snapshot()
        self.assertEqual(all_red["stage"], "ALL_RED")
        self.assertTrue(all(
            channel["signal_phase"] == "RED"
            for channel in all_red["channels"]
        ))

        self.clock.advance(0.5)
        self.controller.tick()
        next_phase = self.controller.snapshot()
        self.assertEqual(next_phase["stage"], "GREEN")
        self.assertEqual(next_phase["active_channel"], 2)

    def test_ultrasonic_presence_creates_lane_demand(self):
        self.controller.start()
        self.controller.update_ultrasonic(4, 18.5, True)
        self.controller.tick()

        snapshot = self.controller.snapshot()
        lane = snapshot["channels"][3]
        self.assertEqual(snapshot["active_channel"], 4)
        self.assertTrue(lane["ultrasonic_present"])
        self.assertTrue(lane["has_demand"])

    def test_waiting_age_resets_when_lane_is_served(self):
        self.controller.start()
        self.controller.update_camera(1, 3, "camera:0")
        self.clock.advance(4)

        self.controller.tick()

        lane = self.controller.snapshot()["channels"][0]
        self.assertEqual(lane["waiting_seconds"], 0.0)

    def test_stale_ultrasonic_presence_is_ignored(self):
        self.controller.start()
        self.controller.update_ultrasonic(3, 20, True)
        self.clock.advance(4)
        self.controller.tick()

        lane = self.controller.snapshot()["channels"][2]
        self.assertFalse(lane["ultrasonic_fresh"])
        self.assertFalse(lane["has_demand"])
        self.assertEqual(self.controller.snapshot()["stage"], "IDLE")

    def test_stop_always_commands_all_red(self):
        self.controller.start()
        self.controller.update_camera(1, 5, "camera:0")
        self.controller.tick()
        self.controller.stop("test stop")

        snapshot = self.controller.snapshot()
        self.assertEqual(snapshot["stage"], "STOPPED")
        self.assertFalse(snapshot["running"])
        self.assertTrue(all(
            channel["signal_phase"] == "RED"
            for channel in snapshot["channels"]
        ))


if __name__ == "__main__":
    unittest.main()
