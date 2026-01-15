#!/usr/bin/env python3
"""
Simple configuration test script for mqtt-ssr-control package.

This script checks that the package configuration is valid and can be parsed.
"""

import sys
from pathlib import Path

import tomllib


def check_pyproject_toml():
    """Check that pyproject.toml can be parsed and has required fields."""
    print("Checking pyproject.toml...")

    try:
        # Try to find pyproject.toml in current or parent directory
        pyproject_path = Path("pyproject.toml")
        if not pyproject_path.exists():
            # Try parent directory (mqtt-py-test)
            pyproject_path = Path(__file__).parent / "pyproject.toml"
            if not pyproject_path.exists():
                # Try current directory's mqtt-py-test subdirectory
                pyproject_path = Path("mqtt-py-test/pyproject.toml")

        if not pyproject_path.exists():
            print(f"  ❌ pyproject.toml not found at: {pyproject_path}")
            return False

        with open(pyproject_path, "rb") as f:
            config = tomllib.load(f)

        print(f"  ✓ File parsed successfully: {pyproject_path}")

        # Check required sections
        if "project" not in config:
            print("  ❌ Missing [project] section")
            return False

        project = config["project"]

        # Check required fields
        required_fields = ["name", "version", "description", "authors", "dependencies"]
        for field in required_fields:
            if field not in project:
                print(f"  ❌ Missing project.{field}")
                return False
            else:
                print(f"  ✓ project.{field}: {project[field]}")

        # Check author info
        authors = project["authors"]
        if len(authors) > 0:
            author = authors[0]
            if "name" in author and "email" in author:
                print(f"  ✓ Author: {author['name']} <{author['email']}>")
            else:
                print(f"  ⚠ Author missing name or email: {author}")

        # Check URLs
        if "urls" in project:
            urls = project["urls"]
            expected_urls = ["Homepage", "Bug-Tracker", "Documentation"]
            for url in expected_urls:
                if url in urls:
                    print(f"  ✓ URL {url}: {urls[url]}")
                else:
                    print(f"  ⚠ Missing URL: {url}")

        # Check setuptools configuration
        if "tool" in config and "setuptools" in config["tool"]:
            setuptools = config["tool"]["setuptools"]
            if "package-dir" in setuptools:
                print(f"  ✓ package-dir: {setuptools['package-dir']}")
            if "packages" in setuptools:
                print(f"  ✓ packages: {setuptools['packages']}")

        return True

    except Exception as e:
        print(f"  ❌ Error parsing pyproject.toml: {e}")
        return False


def check_setup_py():
    """Check that setup.py exists and is minimal."""
    print("\nChecking setup.py...")

    try:
        # Try to find setup.py in current or parent directory
        setup_path = Path("setup.py")
        if not setup_path.exists():
            # Try parent directory (mqtt-py-test)
            setup_path = Path(__file__).parent / "setup.py"
            if not setup_path.exists():
                # Try current directory's mqtt-py-test subdirectory
                setup_path = Path("mqtt-py-test/setup.py")

        if not setup_path.exists():
            print(f"  ❌ setup.py not found at: {setup_path}")
            return False

        with open(setup_path, "r") as f:
            content = f.read()

        print(f"  ✓ File exists: {setup_path}")

        # Check that it's minimal (just calls setup())
        if "setup()" in content:
            print("  ✓ Minimal setup.py (calls setup())")
        else:
            print("  ⚠ setup.py may not be minimal")

        return True

    except Exception as e:
        print(f"  ❌ Error reading setup.py: {e}")
        return False


def check_directory_structure():
    """Check that required directories exist."""
    print("\nChecking directory structure...")

    required_dirs = [
        "src",
        "src/simplescreenrecorder_integration",
        "examples",
        "tests",
    ]

    all_ok = True
    for dir_path in required_dirs:
        # Try multiple locations
        path = Path(dir_path)
        if not path.exists():
            # Try relative to script location
            path = Path(__file__).parent / dir_path
            if not path.exists():
                # Try in mqtt-py-test subdirectory
                path = Path("mqtt-py-test") / dir_path

        if path.exists():
            print(f"  ✓ Directory exists: {path}")
        else:
            print(f"  ❌ Missing directory: {dir_path} (tried: {path})")
            all_ok = False

    return all_ok


def check_python_files():
    """Check that key Python files exist."""
    print("\nChecking Python files...")

    required_files = [
        "src/simplescreenrecorder_integration/__init__.py",
        "src/simplescreenrecorder_integration/cli.py",
        "src/event_logger.py",
        "src/mqtt_recording_controller.py",
        "src/recording_manager.py",
    ]

    all_ok = True
    for file_path in required_files:
        # Try multiple locations
        path = Path(file_path)
        if not path.exists():
            # Try relative to script location
            path = Path(__file__).parent / file_path
            if not path.exists():
                # Try in mqtt-py-test subdirectory
                path = Path("mqtt-py-test") / file_path

        if path.exists():
            print(f"  ✓ File exists: {path}")
        else:
            print(f"  ❌ Missing file: {file_path} (tried: {path})")
            all_ok = False

    return all_ok


def check_imports():
    """Test that modules can be imported."""
    print("\nTesting imports...")

    # Add src to path - try multiple locations
    src_paths = [
        Path("src").absolute(),
        Path(__file__).parent / "src",
        Path("mqtt-py-test/src").absolute(),
    ]

    for src_path in src_paths:
        if src_path.exists() and src_path not in sys.path:
            sys.path.insert(0, str(src_path))
            print(f"  Added to path: {src_path}")

    modules_to_test = [
        "simplescreenrecorder_integration",
        "simplescreenrecorder_integration.cli",
        "event_logger",
        "mqtt_recording_controller",
        "recording_manager",
    ]

    all_ok = True
    for module_name in modules_to_test:
        try:
            __import__(module_name)
            print(f"  ✓ Import successful: {module_name}")
        except ImportError as e:
            print(f"  ❌ Import failed for {module_name}: {e}")
            all_ok = False

    return all_ok


def main():
    """Run all checks."""
    print("=" * 60)
    print("MQTT-SSR-CONTROL CONFIGURATION CHECK")
    print("=" * 60)

    checks = [
        ("pyproject.toml", check_pyproject_toml),
        ("setup.py", check_setup_py),
        ("Directory Structure", check_directory_structure),
        ("Python Files", check_python_files),
        ("Imports", check_imports),
    ]

    results = []
    for check_name, check_func in checks:
        print(f"\n{'-' * 40}")
        print(f"Check: {check_name}")
        print(f"{'-' * 40}")
        try:
            result = check_func()
            results.append((check_name, result))
        except Exception as e:
            print(f"  ❌ Check failed with error: {e}")
            results.append((check_name, False))

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for check_name, result in results:
        status = "PASS" if result else "FAIL"
        symbol = "✓" if result else "❌"
        print(f"{symbol} {check_name}: {status}")

    print(f"\nTotal: {passed}/{total} checks passed")

    if passed == total:
        print("\n✅ All checks passed! Configuration looks good.")
        return 0
    else:
        print(f"\n❌ {total - passed} check(s) failed.")
        print("\nNext steps:")
        print("1. Fix the issues identified above")
        print("2. Run this check again")
        print("3. Try installing with: pip install -e .")
        return 1


if __name__ == "__main__":
    sys.exit(main())
