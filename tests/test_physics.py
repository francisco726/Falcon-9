import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from physics import atmosphere, gravity


class TestPhysics(unittest.TestCase):
    def test_atmosphere_at_5000_m(self):
        height = 5000.0

        self.assertAlmostEqual(
            atmosphere.get_air_temperature(height),
            255.676,
            places=3,
        )
        self.assertAlmostEqual(
            atmosphere.get_air_density(height),
            0.73643,
            places=5,
        )

    def test_gravity_at_5000_m(self):
        acceleration = gravity.get_gravitic_acceleration(5000.0)

        self.assertGreater(acceleration, 9.0)
        self.assertLess(acceleration, 10.0)


if __name__ == "__main__":
    unittest.main()
