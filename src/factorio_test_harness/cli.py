#!/usr/bin/env python3
"""
Factorio Test Harness - Automated test runner for Factorio mods.

Launches Factorio with test mods enabled, monitors stdout for test results,
and exits with appropriate status code.

Usage:
    factorio-test --factorio /path/to/factorio --mod-dir /path/to/mods --test-mod my-mod
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


class TestRunner:
    def __init__(self, factorio_path: str, mod_dir: str, test_mods: list, timeout: int = 60, verbose: bool = False):
        self.factorio_path = Path(factorio_path)
        self.mod_dir = Path(mod_dir)
        self.test_mods = test_mods
        self.timeout = timeout
        self.verbose = verbose
        self.harness_mod_name = "factorio-test-harness"
        self.mod_list_path = self.mod_dir / "mod-list.json"
        self.original_mod_list = None
        self.results = {
            "passed": 0,
            "failed": 0,
            "errors": [],
        }

    def log(self, message: str):
        """Print a message if verbose mode is enabled."""
        if self.verbose:
            print(f"[runner] {message}")

    def install_harness(self):
        """Copy harness mod to mod directory if not already there."""
        harness_source = Path(__file__).parent / "harness"
        harness_dest = self.mod_dir / self.harness_mod_name

        if harness_dest.exists():
            shutil.rmtree(harness_dest)

        shutil.copytree(harness_source, harness_dest)
        self.log(f"Installed harness to {harness_dest}")

    def backup_mod_list(self):
        """Backup the original mod-list.json."""
        if self.mod_list_path.exists():
            with open(self.mod_list_path, "r") as f:
                self.original_mod_list = json.load(f)
            self.log("Backed up mod-list.json")

    def restore_mod_list(self):
        """Restore the original mod-list.json."""
        if self.original_mod_list is not None:
            with open(self.mod_list_path, "w") as f:
                json.dump(self.original_mod_list, f, indent=4)
            self.log("Restored mod-list.json")

    def configure_mod_list(self):
        """Enable harness and test mods in mod-list.json."""
        if self.mod_list_path.exists():
            with open(self.mod_list_path, "r") as f:
                mod_list = json.load(f)
        else:
            mod_list = {"mods": []}

        mods = {m["name"]: m for m in mod_list.get("mods", [])}

        # Ensure base is enabled
        mods["base"] = {"name": "base", "enabled": True}

        # Enable harness
        mods[self.harness_mod_name] = {"name": self.harness_mod_name, "enabled": True}

        # Enable test mods
        for mod_name in self.test_mods:
            mods[mod_name] = {"name": mod_name, "enabled": True}

        mod_list["mods"] = list(mods.values())

        with open(self.mod_list_path, "w") as f:
            json.dump(mod_list, f, indent=4)

        self.log(f"Configured mod-list.json with {len(self.test_mods)} test mod(s)")

    def run_factorio(self) -> int:
        """Launch Factorio and monitor stdout for test results."""
        # Tests run during --create via on_init()
        # This keeps everything in a single Factorio process
        test_map = self.mod_dir.parent / "test-map.zip"

        cmd = [
            str(self.factorio_path),
            "--create", str(test_map),
            "--mod-directory", str(self.mod_dir),
        ]

        self.log(f"Running tests: {' '.join(cmd)}")
        print(f"Running tests...")

        # Run --create which triggers on_init() where tests run
        # Parse stdout for HARNESS: messages (log() output appears in stdout)
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )

        except subprocess.TimeoutExpired:
            print(f"\nTimeout after {self.timeout} seconds")
            return 1

        # Parse stdout and stderr for HARNESS: messages
        completed = False
        all_output = (result.stdout or "") + "\n" + (result.stderr or "")

        for line in all_output.split('\n'):
            line = line.strip()
            if self.verbose and line:
                print(f"[factorio] {line}")

            # Look for HARNESS: messages in log output
            # Log format: "  12.345 Script @__mod__/file.lua:line: HARNESS: message"
            if "HARNESS:" in line:
                # Extract just the HARNESS: part
                harness_idx = line.find("HARNESS:")
                harness_msg = line[harness_idx:]
                parse_result = self.process_output_line(harness_msg)
                if parse_result == "complete":
                    completed = True

        if not completed:
            # Check if there was an error
            if "Error" in all_output:
                print("\nFactorio encountered an error. Run with --verbose for details.")
            else:
                print("\nNo test output found. The harness may not have run.")
            return 1

        return 0 if self.results["failed"] == 0 else 1

    def process_output_line(self, line: str) -> str:
        """Process a line from the output file."""
        # Output file lines are clean HARNESS: messages
        if line.startswith("HARNESS: "):
            return self.parse_harness_line(line[9:])
        elif self.verbose and line:
            print(f"[harness] {line}")
        return "continue"

    def parse_harness_line(self, content: str) -> str:
        """Parse a HARNESS: line and update results."""
        if content.startswith("INIT"):
            self.log("Test harness initialized")
            return "continue"

        elif content.startswith("START "):
            mod_name = content[6:]
            print(f"\nRunning tests for: {mod_name}")
            return "continue"

        elif content.startswith("FOUND "):
            self.log(content)
            return "continue"

        elif content.startswith("NO_TESTS"):
            print("No test mods found")
            return "continue"

        elif content.startswith("PASS "):
            test_name = content[5:]
            self.results["passed"] += 1
            print(f"  \u2713 {test_name}")
            return "continue"

        elif content.startswith("FAIL "):
            # Format: "FAIL test name: error message"
            parts = content[5:].split(": ", 1)
            test_name = parts[0]
            error_msg = parts[1] if len(parts) > 1 else "unknown error"
            self.results["failed"] += 1
            self.results["errors"].append({"name": test_name, "error": error_msg})
            print(f"  \u2717 {test_name}")
            print(f"    {error_msg}")
            return "continue"

        elif content.startswith("SUMMARY "):
            # Print our own formatted summary
            return "continue"

        elif content.startswith("COMPLETE"):
            print(f"\n{self.results['passed']} passed, {self.results['failed']} failed")
            if self.results["failed"] == 0:
                print("\nTests completed successfully!")
            else:
                print("\nSome tests failed.")
            return "complete"

        return "continue"

    def run(self) -> int:
        """Run the full test cycle."""
        try:
            self.install_harness()
            self.backup_mod_list()
            self.configure_mod_list()
            return self.run_factorio()
        finally:
            self.restore_mod_list()
            # Clean up harness mod
            harness_dest = self.mod_dir / self.harness_mod_name
            if harness_dest.exists():
                shutil.rmtree(harness_dest)
                self.log("Removed harness mod")
            # Clean up test map
            test_map = self.mod_dir.parent / "test-map.zip"
            if test_map.exists():
                test_map.unlink()
                self.log("Removed test map")


def main():
    parser = argparse.ArgumentParser(
        description="Run Factorio mod tests automatically"
    )
    parser.add_argument(
        "--factorio", "-f",
        required=True,
        help="Path to Factorio executable"
    )
    parser.add_argument(
        "--mod-dir", "-m",
        required=True,
        help="Path to Factorio mods directory"
    )
    parser.add_argument(
        "--test-mod", "-t",
        action="append",
        dest="test_mods",
        required=True,
        help="Mod to test (can be specified multiple times)"
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=60,
        help="Timeout in seconds (default: 60)"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose output"
    )

    args = parser.parse_args()

    # Validate paths
    factorio_path = Path(args.factorio)
    if not factorio_path.exists():
        print(f"Error: Factorio not found at {factorio_path}")
        sys.exit(1)

    mod_dir = Path(args.mod_dir)
    if not mod_dir.exists():
        print(f"Error: Mod directory not found at {mod_dir}")
        sys.exit(1)

    runner = TestRunner(
        factorio_path=str(factorio_path),
        mod_dir=str(mod_dir),
        test_mods=args.test_mods,
        timeout=args.timeout,
        verbose=args.verbose,
    )

    sys.exit(runner.run())


if __name__ == "__main__":
    main()
