#!/usr/bin/env python3
"""
Test script to verify package configuration for mqtt-ssr-control.

This script tests that the package is properly configured with correct
author information, repository URLs, and dependencies.
"""

import json
import os
import sys
from pathlib import Path

import tomllib


def test_setup_py():
    """Test setup.py configuration."""
    print("Testing setup.py...")

    # Read setup.py
    setup_path = Path("setup.py")
    if not setup_path.exists():
        print("❌ setup.py not found")
        return False

    with open(setup_path, "r") as f:
        content = f.read()

    # Check for required fields
    checks = [
        ("name", "mqtt-ssr-control"),
        ("author", "Evgeny Cherkashin"),
        ("author_email", "eugeneai@irnok.net"),
        ("url", "https://github.com/eugeneai/mqtt-ssr-control"),
    ]

    all_passed = True
    for field, expected in checks:
        if f'{field}="{expected}"' in content or f"{field}='{expected}'" in content:
            print(f"  ✓ {field}: {expected}")
        else:
            print(f"  ❌ {field}: Expected '{expected}' not found")
            all_passed = False

    return all_passed


def test_pyproject_toml():
    """Test pyproject.toml configuration."""
    print("\nTesting pyproject.toml...")

    # Read pyproject.toml
    toml_path = Path("pyproject.toml")
    if not toml_path.exists():
        print("❌ pyproject.toml not found")
        return False

    with open(toml_path, "rb") as f:
        config = tomllib.load(f)

    # Check project section
    project = config.get("project", {})

    checks = [
        ("name", "mqtt-ssr-control"),
        ("description", "MQTT-based control system for SimpleScreenRecorder"),
    ]

    all_passed = True
    for field, expected in checks:
        if project.get(field) == expected:
            print(f"  ✓ project.{field}: {expected}")
        else:
            print(
                f"  ❌ project.{field}: Expected '{expected}', got '{project.get(field)}'"
            )
            all_passed = False

    # Check authors
    authors = project.get("authors", [])
    if len(authors) > 0:
        author = authors[0]
        if (
            author.get("name") == "Evgeny Cherkashin"
            and author.get("email") == "eugeneai@irnok.net"
        ):
            print("  ✓ authors: Evgeny Cherkashin <eugeneai@irnok.net>")
        else:
            print(
                f"  ❌ authors: Expected Evgeny Cherkashin <eugeneai@irnok.net>, got {author}"
            )
            all_passed = False
    else:
        print("  ❌ authors: No authors found")
        all_passed = False

    # Check URLs
    urls = project.get("urls", {})
    expected_urls = {
        "Homepage": "https://github.com/eugeneai/mqtt-ssr-control",
        "Bug-Tracker": "https://github.com/eugeneai/mqtt-ssr-control/issues",
        "Documentation": "https://github.com/eugeneai/mqtt-ssr-control/wiki",
    }

    for url_name, expected_url in expected_urls.items():
        if urls.get(url_name) == expected_url:
            print(f"  ✓ urls.{url_name}: {expected_url}")
        else:
            print(
                f"  ❌ urls.{url_name}: Expected '{expected_url}', got '{urls.get(url_name)}'"
            )
            all_passed = False

    return all_passed


def test_requirements():
    """Test requirements.txt."""
    print("\nTesting requirements.txt...")

    req_path = Path("requirements.txt")
    if not req_path.exists():
        print("❌ requirements.txt not found")
        return False

    with open(req_path, "r") as f:
        lines = f.readlines()

    # Check for required dependencies
    required_deps = ["paho-mqtt", "python-dotenv"]
    found_deps = []

    for line in lines:
        line = line.strip()
        if line and not line.startswith("#"):
            for dep in required_deps:
                if dep in line:
                    found_deps.append(dep)

    all_passed = True
    for dep in required_deps:
        if dep in found_deps:
            print(f"  ✓ dependency: {dep}")
        else:
            print(f"  ❌ dependency: {dep} not found")
            all_passed = False

    return all_passed


def test_directory_structure():
    """Test project directory structure."""
    print("\nTesting directory structure...")

    required_dirs = [
        "src",
        "src/simplescreenrecorder_integration",
        "examples",
        "docs",
        "tests",
    ]

    required_files = [
        "README.md",
        "LICENSE",
        "CHANGELOG.md",
        "INSTALL.md",
        "setup.py",
        "pyproject.toml",
        "requirements.txt",
        "MANIFEST.in",
        "src/simplescreenrecorder_integration/__init__.py",
        "src/simplescreenrecorder_integration/cli.py",
    ]

    all_passed = True

    for dir_path in required_dirs:
        if Path(dir_path).exists():
            print(f"  ✓ directory: {dir_path}")
        else:
            print(f"  ❌ directory: {dir_path} not found")
            all_passed = False

    for file_path in required_files:
        if Path(file_path).exists():
            print(f"  ✓ file: {file_path}")
        else:
            print(f"  ❌ file: {file_path} not found")
            all_passed = False

    return all_passed


def test_install_check():
    """Test if package can be installed."""
    print("\nTesting package installation check...")

    try:
        # Try to import the package
        sys.path.insert(0, str(Path("src").absolute()))
        import simplescreenrecorder_integration

        print("  ✓ Package can be imported")

        # Check version
        if hasattr(simplescreenrecorder_integration, "__version__"):
            print(
                f"  ✓ Package version: {simplescreenrecorder_integration.__version__}"
            )
        else:
            print("  ⚠ Package has no __version__ attribute")

        return True
    except ImportError as e:
        print(f"  ❌ Failed to import package: {e}")
        return False
    except Exception as e:
        print(f"  ❌ Unexpected error: {e}")
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("Testing mqtt-ssr-control package configuration")
    print("=" * 60)

    tests = [
        ("Directory Structure", test_directory_structure),
        ("setup.py", test_setup_py),
        ("pyproject.toml", test_pyproject_toml),
        ("Requirements", test_requirements),
        ("Install Check", test_install_check),
    ]

    results = []
    for test_name, test_func in tests:
        print(f"\n{'=' * 40}")
        print(f"Test: {test_name}")
        print(f"{'=' * 40}")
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

    passed = 0
    total = len(results)

    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        symbol = "✓" if result else "❌"
        print(f"{symbol} {test_name}: {status}")
        if result:
            passed += 1

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n✅ All tests passed! Package is properly configured.")
        return 0
    else:
        print(f"\n❌ {total - passed} test(s) failed. Please fix the issues.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
