#!/usr/bin/env python3
"""
Simple installation test script for mqtt-ssr-control package.

This script tests the basic installation and configuration of the package
without requiring actual installation (to avoid the externally-managed-environment
error on Arch Linux).
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def test_pyproject_toml_syntax():
    """Test that pyproject.toml has correct syntax."""
    print("Testing pyproject.toml syntax...")

    try:
        import tomllib

        # Find pyproject.toml
        pyproject_path = Path("pyproject.toml")
        if not pyproject_path.exists():
            # Try to find it relative to this script
            script_dir = Path(__file__).parent
            pyproject_path = script_dir / "pyproject.toml"

        if not pyproject_path.exists():
            print(f"  ❌ pyproject.toml not found at: {pyproject_path}")
            return False

        with open(pyproject_path, "rb") as f:
            config = tomllib.load(f)

        # Check required fields
        required = ["name", "version", "description", "authors", "dependencies"]
        project = config.get("project", {})

        for field in required:
            if field not in project:
                print(f"  ❌ Missing project.{field}")
                return False

        print(f"  ✓ Package name: {project['name']}")
        print(f"  ✓ Version: {project['version']}")
        print(f"  ✓ Author: {project['authors'][0].get('name', 'Unknown')}")

        # Check setuptools configuration
        if "tool" in config and "setuptools" in config["tool"]:
            setuptools = config["tool"]["setuptools"]
            if "packages" in setuptools:
                print(f"  ✓ Packages config: {setuptools['packages']}")

        return True

    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False


def test_build_system():
    """Test that the package can be built."""
    print("\nTesting build system...")

    # Clean previous builds
    base_dir = Path(".")
    if (
        not (base_dir / "pyproject.toml").exists()
        and not (base_dir / "setup.py").exists()
    ):
        # Try to find project directory relative to this script
        script_dir = Path(__file__).parent
        base_dir = script_dir

    for dir_name in ["build", "dist", "*.egg-info"]:
        for path in base_dir.glob(dir_name):
            if path.is_dir():
                shutil.rmtree(path)

    try:
        # Try to build the package
        result = subprocess.run(
            [sys.executable, "-m", "build", "--no-isolation"],
            capture_output=True,
            text=True,
            timeout=30,
            cwd=str(base_dir),
        )

        if result.returncode == 0:
            print("  ✓ Package built successfully")

            # Check build artifacts
            wheel_files = list((base_dir / "dist").glob("*.whl"))
            tar_files = list((base_dir / "dist").glob("*.tar.gz"))

            if wheel_files:
                print(f"  ✓ Wheel file: {wheel_files[0].name}")
            if tar_files:
                print(f"  ✓ Source distribution: {tar_files[0].name}")

            return True
        else:
            print(f"  ❌ Build failed: {result.stderr[:200]}")
            return False

    except subprocess.TimeoutExpired:
        print("  ❌ Build timed out")
        return False
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False


def test_module_structure():
    """Test that all modules can be imported."""
    print("\nTesting module structure...")

    # Add src to path
    src_dir = Path("src")
    if not src_dir.exists():
        # Try to find src relative to this script
        script_dir = Path(__file__).parent
        src_dir = script_dir / "src"

    if src_dir.exists():
        sys.path.insert(0, str(src_dir.absolute()))
        print(f"  Added to path: {src_dir}")
    else:
        print(f"  ❌ src directory not found at: {src_dir}")
        return False

    modules_to_test = [
        "simplescreenrecorder_integration",
        "event_logger",
        "recording_manager",
    ]

    all_ok = True
    for module_name in modules_to_test:
        try:
            __import__(module_name)
            print(f"  ✓ Module imported: {module_name}")
        except ImportError as e:
            # Check if it's just missing dependencies
            error_msg = str(e)
            if "paho" in error_msg or "dotenv" in error_msg:
                print(f"  ⚠ Module {module_name}: Missing dependencies (expected)")
            else:
                print(f"  ❌ Module {module_name}: {error_msg}")
                all_ok = False

    return all_ok


def test_cli_entry_point():
    """Test that CLI entry point is properly configured."""
    print("\nTesting CLI entry point configuration...")

    try:
        import tomllib

        # Find pyproject.toml
        pyproject_path = Path("pyproject.toml")
        if not pyproject_path.exists():
            # Try to find it relative to this script
            script_dir = Path(__file__).parent
            pyproject_path = script_dir / "pyproject.toml"

        if not pyproject_path.exists():
            print(f"  ❌ pyproject.toml not found at: {pyproject_path}")
            return False

        with open(pyproject_path, "rb") as f:
            config = tomllib.load(f)

        project = config.get("project", {})

        # Check for scripts section
        if "scripts" in project:
            scripts = project["scripts"]
            if "ssr-mqtt-controller" in scripts:
                print(f"  ✓ CLI entry point: {scripts['ssr-mqtt-controller']}")
                return True
            else:
                print("  ❌ Missing ssr-mqtt-controller in scripts")
                return False
        else:
            print("  ❌ No scripts section in pyproject.toml")
            return False

    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False


def test_metadata():
    """Test package metadata."""
    print("\nTesting package metadata...")

    try:
        import tomllib

        # Find pyproject.toml
        pyproject_path = Path("pyproject.toml")
        if not pyproject_path.exists():
            # Try to find it relative to this script
            script_dir = Path(__file__).parent
            pyproject_path = script_dir / "pyproject.toml"

        if not pyproject_path.exists():
            print(f"  ❌ pyproject.toml not found at: {pyproject_path}")
            return False

        with open(pyproject_path, "rb") as f:
            config = tomllib.load(f)

        project = config.get("project", {})

        # Check URLs
        if "urls" in project:
            urls = project["urls"]
            expected = [
                ("Homepage", "https://github.com/eugeneai/mqtt-ssr-control"),
                ("Bug-Tracker", "https://github.com/eugeneai/mqtt-ssr-control/issues"),
            ]

            for key, expected_url in expected:
                if key in urls:
                    actual_url = urls[key]
                    if actual_url == expected_url:
                        print(f"  ✓ URL {key}: {actual_url}")
                    else:
                        print(
                            f"  ❌ URL {key}: Expected {expected_url}, got {actual_url}"
                        )
                        return False
                else:
                    print(f"  ❌ Missing URL: {key}")
                    return False
        else:
            print("  ❌ No URLs section")
            return False

        return True

    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("MQTT-SSR-CONTROL INSTALLATION TEST")
    print("=" * 60)

    # Get current directory
    current_dir = Path.cwd()
    print(f"Testing directory: {current_dir}")

    # Check if we're in the right directory
    if not (current_dir / "pyproject.toml").exists():
        script_dir = Path(__file__).parent
        if (script_dir / "pyproject.toml").exists():
            print(f"Note: Running from script directory: {script_dir}")
            os.chdir(script_dir)

    tests = [
        ("pyproject.toml syntax", test_pyproject_toml_syntax),
        ("Package metadata", test_metadata),
        ("CLI entry point", test_cli_entry_point),
        ("Module structure", test_module_structure),
        ("Build system", test_build_system),
    ]

    results = []
    for test_name, test_func in tests:
        print(f"\n{'-' * 40}")
        print(f"Test: {test_name}")
        print(f"{'-' * 40}")
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"  ❌ Test failed with error: {e}")
            results.append((test_name, False))

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        symbol = "✓" if result else "❌"
        print(f"{symbol} {test_name}: {status}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n✅ All tests passed! Package is correctly configured.")
        print("\nTo install in development mode (in a virtual environment):")
        print("  python -m venv venv")
        print("  source venv/bin/activate  # or venv\\Scripts\\activate on Windows")
        print("  pip install -e .")
        return 0
    else:
        print(f"\n❌ {total - passed} test(s) failed.")
        print("\nCommon issues and solutions:")
        print("1. If build fails, check pyproject.toml syntax")
        print("2. If imports fail, check module structure in src/")
        print("3. If metadata is wrong, update pyproject.toml")
        return 1


if __name__ == "__main__":
    sys.exit(main())
