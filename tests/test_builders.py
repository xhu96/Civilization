"""Check the retained builder registry and the AlvaCiv CLI entry point."""

import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

import pipeline.__main__ as cli
from pipeline.build import BUILDERS


class RealRegistryTest(unittest.TestCase):
    def test_discovered_builders(self):
        self.assertIn("world", BUILDERS)
        self.assertIn("catalog", BUILDERS)
        self.assertNotIn("yields", BUILDERS, "helpers without build() are not builders")
        for name, mod in BUILDERS.items():
            self.assertTrue(callable(mod.build), name)
            self.assertIsInstance(mod.PRODUCES, list, name)

    def test_real_order_respects_requires(self):
        names = list(BUILDERS)
        producer = {out: n for n, m in BUILDERS.items() for out in m.PRODUCES}
        for n, m in BUILDERS.items():
            for req in m.REQUIRES:
                if req in producer and producer[req] != n:
                    self.assertLess(names.index(producer[req]), names.index(n), f"{producer[req]} before {n}")
        last = [n for n, m in BUILDERS.items() if getattr(m, "RUN_LAST", False)]
        self.assertEqual(names[len(names) - len(last):], last)


class AlbCivCliTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.target = self.root / "web" / "data"
        self.target.mkdir(parents=True)
        self.existing = {
            "world.json": '{"world":"published"}',
            "sources.json": '{"catalog":"published"}',
            "military.json": 'null',
            "disasters.json": 'null',
        }
        for file, content in self.existing.items():
            (self.target / file).write_text(content)
        self.enterContext(mock.patch.object(cli, "ROOT", self.root))
        self.calls = []
        self.stage = None
        self.fail_on = None
        self.enterContext(mock.patch.object(cli, "run_builder", side_effect=self.builder))

    def invoke(self, *arguments):
        with mock.patch.object(sys, "argv", ["pipeline", *arguments]):
            cli.main()

    def builder(self, name, env=None):
        self.calls.append(name)
        if env is not None:
            stage = Path(env["ALBCIV_DATA_OUTPUT"])
            if self.stage is None:
                self.stage = stage
            self.assertEqual(stage, self.stage)
            self.assertNotEqual(stage, self.target)
            self.assertEqual((stage / "military.json").read_text(), self.existing["military.json"])
            self.assertEqual((stage / "disasters.json").read_text(), self.existing["disasters.json"])
        if name == self.fail_on:
            raise subprocess.CalledProcessError(1, name)
        if name == "world":
            (stage / "world.json").write_text('{"world":"rebuilt"}')
        elif name == "catalog":
            target = stage if env is not None else self.target
            (target / "sources.json").write_text('{"catalog":"rebuilt"}')
        elif name == "validate" and env is not None:
            self.assertEqual((stage / "world.json").read_text(), '{"world":"rebuilt"}')
            self.assertEqual((stage / "sources.json").read_text(), '{"catalog":"rebuilt"}')
            self.assert_published(self.existing)

    def assert_published(self, expected):
        self.assertEqual({path.name: path.read_text() for path in self.target.iterdir()}, expected)

    def test_build_validates_a_complete_stage_before_publishing(self):
        self.invoke("build")
        self.assertEqual(self.calls, [
            "world", "networks", "heritage", "statistics", "gazetteer",
            "admin_2027", "terrain_catalog", "population_density", "challenge", "catalog", "validate",
        ])
        self.assert_published(self.existing | {"world.json": '{"world":"rebuilt"}', "sources.json": '{"catalog":"rebuilt"}'})
        self.assertFalse(self.stage.exists())

    def test_failed_validator_keeps_the_previous_publication(self):
        self.fail_on = "validate"
        with self.assertRaises(subprocess.CalledProcessError):
            self.invoke("build")
        self.assertEqual(self.calls[-1], "validate")
        self.assert_published(self.existing)
        self.assertFalse(self.stage.exists())

    def test_failed_builder_stops_before_catalog_and_validation(self):
        self.fail_on = "statistics"
        with self.assertRaises(subprocess.CalledProcessError):
            self.invoke("build")
        self.assertEqual(self.calls, ["world", "networks", "heritage", "statistics"])
        self.assert_published(self.existing)
        self.assertFalse(self.stage.exists())

    def test_all_prepares_pinned_inputs_before_building(self):
        self.invoke("all")
        self.assertEqual(self.calls[:3], ["workbooks", "terrain_inputs", "world"])
        self.assertEqual((self.target / "world.json").read_text(), '{"world":"rebuilt"}')

    def test_all_stops_if_terrain_input_check_fails(self):
        self.fail_on = "terrain_inputs"
        with self.assertRaises(subprocess.CalledProcessError):
            self.invoke("all")
        self.assertEqual(self.calls, ["workbooks", "terrain_inputs"])
        self.assertIsNone(self.stage)
        self.assert_published(self.existing)

    def test_all_stops_if_workbooks_cannot_be_verified(self):
        self.fail_on = "workbooks"
        with self.assertRaises(subprocess.CalledProcessError):
            self.invoke("all")
        self.assertEqual(self.calls, ["workbooks"])
        self.assertIsNone(self.stage)
        self.assert_published(self.existing)

    def test_check_uses_published_data(self):
        self.invoke("check")
        self.assertEqual(self.calls, ["validate"])
        self.assertIsNone(self.stage)
        self.assert_published(self.existing)

    def test_catalog_updates_only_the_published_catalog(self):
        self.invoke("catalog")
        self.assertEqual(self.calls, ["catalog"])
        self.assertIsNone(self.stage)
        self.assert_published(self.existing | {"sources.json": '{"catalog":"rebuilt"}'})

    def test_serve_exposes_web_directory_on_requested_loopback_port(self):
        server = self.enterContext(mock.patch.object(cli, "AtlasServer"))
        with mock.patch("builtins.print"):
            self.invoke("serve", "--port", "8780")
        address, handler = server.call_args.args
        self.assertEqual(address, ("127.0.0.1", 8780))
        self.assertEqual(handler.keywords["directory"], self.root / "web")
        server.return_value.__enter__.return_value.serve_forever.assert_called_once_with()
        self.assertEqual(self.calls, [])


if __name__ == "__main__":
    unittest.main()
