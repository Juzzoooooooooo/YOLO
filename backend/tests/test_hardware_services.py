import unittest

from app.hardware.pico_serial import PicoSerialReader
from app.hardware.signal_output import SignalOutput


class HardwareServiceTests(unittest.TestCase):
    def test_pico_payload_dispatches_ten_readings(self):
        received = []
        reader = PicoSerialReader(
            callback=lambda channel, distance, present: received.append(
                (channel, distance, present)
            ),
            presence_threshold_cm=35,
        )
        payload = {
            "sensors": [
                {"channel": channel, "distance_cm": 20 + channel}
                for channel in range(1, 11)
            ]
        }

        accepted = reader.ingest_payload(payload)

        self.assertEqual(accepted, 10)
        self.assertEqual(len(received), 10)
        self.assertTrue(received[0][2])

    def test_virtual_signal_output_rejects_multiple_non_red_channels(self):
        output = SignalOutput(enabled=False)
        phases = {channel: "RED" for channel in range(1, 11)}
        phases[1] = "GREEN"
        phases[2] = "YELLOW"

        with self.assertRaises(ValueError):
            output.apply(phases)

    def test_virtual_signal_output_accepts_one_green_channel(self):
        output = SignalOutput(enabled=False)
        phases = {channel: "RED" for channel in range(1, 11)}
        phases[7] = "GREEN"

        output.apply(phases)

        self.assertEqual(output.last_phases[7], "GREEN")
        self.assertEqual(output.last_phases[6], "RED")


if __name__ == "__main__":
    unittest.main()
