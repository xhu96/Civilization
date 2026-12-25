"""Build, validate, package or serve the AlvaCiv atlas of Albania and Kosovo."""
import argparse
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
import os
import shutil
import subprocess
from tempfile import TemporaryDirectory
import sys
from .core.paths import ROOT


class AtlasServer(ThreadingHTTPServer):
    # A cold browser fetches many JavaScript modules in parallel.
    request_queue_size = 128


def run_builder(name, env=None):
    subprocess.run([sys.executable, "-m", "pipeline.albania." + name], cwd=ROOT, env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description="Build, validate, package or serve AlvaCiv")
    parser.add_argument("command", choices=["serve", "check", "catalog", "build", "all", "package"])
    parser.add_argument("--port", type=int, default=8770)
    args = parser.parse_args()
    if args.command == "serve":
        from .challenge_server import AtlasHandler

        handler = partial(AtlasHandler, directory=ROOT / "web")
        with AtlasServer(("127.0.0.1", args.port), handler) as server:
            print(f"AlvaCiv: http://127.0.0.1:{args.port}/", flush=True)
            server.serve_forever()
        return
    if args.command == "check":
        run_builder("validate")
        return
    if args.command == "catalog":
        run_builder("catalog")
        return
    if args.command == "package":
        from .package import cmd_package

        cmd_package()
        return
    if args.command == "all":
        run_builder("workbooks")
        run_builder("terrain_inputs")
    # Validate the mutually dependent grids and indices before publishing any new JSON.
    target = ROOT / "web/data"
    with TemporaryDirectory(prefix=".atlas-build-", dir=ROOT) as tmp:
        stage = Path(tmp)
        for name in ("military.json", "disasters.json"):
            shutil.copyfile(target / name, stage / name)
        env = {**os.environ, "ALBCIV_DATA_OUTPUT": tmp}
        for builder in (
            "world", "networks", "heritage", "statistics", "gazetteer",
            "admin_2027", "terrain_catalog", "population_density", "challenge", "catalog", "validate",
        ):
            run_builder(builder, env)
        for path in sorted(stage.glob("*.json")):
            path.replace(target / path.name)


if __name__ == "__main__":
    main()
