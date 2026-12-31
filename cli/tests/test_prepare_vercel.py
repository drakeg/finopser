import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "prepare_vercel", Path(__file__).resolve().parents[1] / "prepare_vercel.py"
)
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class PrepareVercelTests(unittest.TestCase):
    def test_api_rewrite_precedes_spa_fallback(self):
        config = module.build_config("https://api.example.test/")
        self.assertEqual(config["rewrites"][0], {
            "source": "/api/:path*", "destination": "https://api.example.test/api/:path*",
        })
        self.assertEqual(config["rewrites"][1]["destination"], "/index.html")
        self.assertEqual(config["outputDirectory"], "dist")

    def test_invalid_origins(self):
        for origin in ("http://api.example.test", "https://user:secret@api.example.test",
                       "https://api.example.test/path", "https://api.example.test/?key=secret",
                       "https://*.example.test", "https://api.example.test:8443"):
            with self.subTest(origin=origin):
                with self.assertRaises(ValueError):
                    module.build_config(origin)

    def test_existing_configuration_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "vercel.json"
            args = ["https://api.example.test", "--output", str(path)]
            self.assertEqual(module.main(args), 0)
            original = json.loads(path.read_text())
            self.assertEqual(module.main(["https://other.example.test", "--output", str(path)]), 1)
            self.assertEqual(json.loads(path.read_text()), original)
