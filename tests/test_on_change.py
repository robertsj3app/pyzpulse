import json
import tempfile
import unittest
from pathlib import Path

from pyzpulse import Pulse
from pyzpulse.schema import DefaultSchema, NutriSchema


class PulseCallbackTests(unittest.TestCase):
    def test_on_change_fires_for_schema_path_updates(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
            payload = {
                "interval": 1000,
                "info": {
                    "sex": "male",
                    "name": "Test",
                    "profession": "Builder",
                    "professionTex": "",
                    "weight": 70,
                    "weightTrend": "stable",
                    "traits": [],
                    "favWeapon": "",
                    "zombieKills": 0,
                    "timeSurvived": "1 day",
                },
                "encumbrance": {"load": 0.0, "max": 100.0, "ratio": 0.0, "level": 0, "icon": ""},
                "health": {"overall": 0.8, "status": "good", "parts": []},
                "protection": {"parts": []},
                "clothing": {"items": []},
                "weapon": {"items": []},
                "quickload": {"slots": []},
                "bodytemp": {"core": 0, "heat": 0, "parts": []},
                "needs": [],
                "moodles": [],
                "skills": {"order": [], "groups": {}},
            }
            json.dump(payload, handle)
            path = Path(handle.name)

        try:
            pulse = Pulse(DefaultSchema, filepath=path, interval=1000)
            calls = []

            @pulse.on_change(DefaultSchema.health.overall)
            def on_health_change(current_pulse, old_value, new_value):
                calls.append((current_pulse, old_value, new_value))

            payload["health"]["overall"] = 0.9
            with path.open("w", encoding="utf-8") as handle:
                json.dump(payload, handle)

            pulse.read_pulse(path)

            payload["health"]["overall"] = 0.9
            with path.open("w", encoding="utf-8") as handle:
                json.dump(payload, handle)

            pulse.read_pulse(path)

            self.assertEqual(len(calls), 1)
            self.assertIs(calls[0][0], pulse)
            self.assertEqual(calls[0][1], 0.8)
            self.assertEqual(calls[0][2], 0.9)
        finally:
            pulse.stop()
            path.unlink(missing_ok=True)

    def test_on_change_fires_for_nested_schema_object_updates(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
            payload = {
                "interval": 1000,
                "info": {
                    "sex": "male",
                    "name": "Test",
                    "profession": "Builder",
                    "professionTex": "",
                    "weight": 70,
                    "weightTrend": "stable",
                    "traits": [],
                    "favWeapon": "",
                    "zombieKills": 0,
                    "timeSurvived": "1 day",
                },
                "encumbrance": {"load": 0.0, "max": 100.0, "ratio": 0.0, "level": 0, "icon": ""},
                "health": {"overall": 0.8, "status": "good", "parts": []},
                "protection": {"parts": []},
                "clothing": {"items": []},
                "weapon": {"items": []},
                "quickload": {"slots": []},
                "bodytemp": {"core": 0, "heat": 0, "parts": []},
                "needs": [],
                "moodles": [],
                "skills": {"order": [], "groups": {}},
            }
            json.dump(payload, handle)
            path = Path(handle.name)

        try:
            pulse = Pulse(DefaultSchema, filepath=path, interval=1000)
            calls = []

            @pulse.on_change(DefaultSchema.health)
            def on_health_object_change(current_pulse, old_value, new_value):
                calls.append((current_pulse, old_value, new_value))

            payload["health"]["status"] = "injured"
            with path.open("w", encoding="utf-8") as handle:
                json.dump(payload, handle)

            pulse.read_pulse(path)

            self.assertEqual(len(calls), 1)
            self.assertIs(calls[0][0], pulse)
            self.assertEqual(calls[0][1].status, "good")
            self.assertEqual(calls[0][2].status, "injured")
        finally:
            pulse.stop()
            path.unlink(missing_ok=True)

    def test_on_change_rejects_paths_from_the_wrong_schema(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
            payload = {
                "interval": 1000,
                "info": {
                    "sex": "male",
                    "name": "Test",
                    "profession": "Builder",
                    "professionTex": "",
                    "weight": 70,
                    "weightTrend": "stable",
                    "traits": [],
                    "favWeapon": "",
                    "zombieKills": 0,
                    "timeSurvived": "1 day",
                },
                "encumbrance": {"load": 0.0, "max": 100.0, "ratio": 0.0, "level": 0, "icon": ""},
                "health": {"overall": 0.8, "status": "good", "parts": []},
                "protection": {"parts": []},
                "clothing": {"items": []},
                "weapon": {"items": []},
                "quickload": {"slots": []},
                "bodytemp": {"core": 0, "heat": 0, "parts": []},
                "needs": [],
                "moodles": [],
                "skills": {"order": [], "groups": {}},
            }
            json.dump(payload, handle)
            path = Path(handle.name)

        try:
            pulse = Pulse(DefaultSchema, filepath=path, interval=1000)

            with self.assertRaises(TypeError):
                @pulse.on_change(NutriSchema.health)
                def on_wrong_schema_change(current_pulse, old_value, new_value):
                    pass
        finally:
            pulse.stop()
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
