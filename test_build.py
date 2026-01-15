#!/usr/bin/env python3
"""
Build test script for mqtt-ssr-control package.

This script tests that the package can be built and installed correctly.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run_command(cmd, cwd=None):
    """Run a shell command and return output."""
    print(f"Running: {cmd}")
    try:
        result = subprocess.run(
            cmd, shell=True, cwd=cwd, capture_output=True, text=True, check=True
        )
        print(f"Output: {result.stdout}")
        if result.stderr:
            print(f"Stderr: {result.stderr}")
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"Command failed with exit code {e.returncode}")
        print(f"Output: {e.stdout}")
        print(f"Error: {e.stderr}")
        raise


def test_build():
    """Test building the package."""
    print("\n" + "=" * 60)
    print("Testing package build")
    print("=" * 60)

    # Clean up previous builds
    build_dir = Path("build")
    dist_dir = Path("dist")
    egg_info = Path("mqtt_ssr_control.egg-info")

    for dir_path in [build_dir, dist_dir, egg_info]:
        if dir_path.exists():
            print(f"Cleaning up {dir_path}")
            shutil.rmtree(dir_path)

    # Build the package
    print("\nBuilding package...")
    run_command("python -m build")

    # Check build artifacts
    print("\nChecking build artifacts...")

    # Check for wheel file
    wheel_files = list(dist_dir.glob("*.whl"))
    if wheel_files:
        print(f"✓ Wheel file created: {wheel_files[0].name}")
    else:
        print("❌ No wheel file found")
        return False

    # Check for source distribution
    tar_files = list(dist_dir.glob("*.tar.gz"))
    if tar_files:
        print(f"✓ Source distribution created: {tar_files[0].name}")
    else:
        print("❌ No source distribution found")
        return False

    return True


def test_install():
    """Test installing the package in a temporary environment."""
    print("\n" + "=" * 60)
    print("Testing package installation")
    print("=" * 60)

    # Create temporary directory for testing
    with tempfile.TemporaryDirectory() as temp_dir:
        print(f"Created temporary directory: {temp_dir}")

        # Copy wheel file to temp directory
        dist_dir = Path("dist")
        wheel_files = list(dist_dir.glob("*.whl"))
        if not wheel_files:
            print("❌ No wheel file found for installation")
            return False

        wheel_file = wheel_files[0]
        temp_wheel = Path(temp_dir) / wheel_file.name
        shutil.copy2(wheel_file, temp_wheel)

        # Create virtual environment
        venv_dir = Path(temp_dir) / "venv"
        print(f"\nCreating virtual environment at {venv_dir}")
        run_command(f"python -m venv {venv_dir}")

        # Get pip path
        pip_path = venv_dir / "bin" / "pip"
        if sys.platform == "win32":
            pip_path = venv_dir / "Scripts" / "pip.exe"

        # Install the package
        print("\nInstalling package...")
        run_command(f"{pip_path} install {temp_wheel}")

        # Check installation
        print("\nChecking installation...")
        output = run_command(f"{pip_path} list")
        if "mqtt-ssr-control" in output:
            print("✓ Package installed successfully")
        else:
            print("❌ Package not found in installed packages")
            return False

        # Show package info
        print("\nPackage information:")
        run_command(f"{pip_path} show mqtt-ssr-control")

        # Test importing the package
        print("\nTesting package import...")
        python_path = venv_dir / "bin" / "python"
        if sys.platform == "win32":
            python_path = venv_dir / "Scripts" / "python.exe"

        test_script = Path(temp_dir) / "test_import.py"
        test_script.write_text("""
import sys
try:
    import simplescreenrecorder_integration
    print("✓ Successfully imported simplescreenrecorder_integration")

    # Check for main classes
    from simplescreenrecorder_integration import SimpleScreenRecorderIntegration
    print("✓ SimpleScreenRecorderIntegration class available")

    # Check CLI entry point
    import simplescreenrecorder_integration.cli
    print("✓ CLI module available")

    print("\\nAll imports successful!")

except ImportError as e:
    print(f"❌ Import failed: {e}")
    sys.exit(1)
except Exception as e:
    print(f"❌ Unexpected error: {e}")
    sys.exit(1)
""")

        run_command(f"{python_path} {test_script}")

    return True


def test_cli():
    """Test CLI entry point."""
    print("\n" + "=" * 60)
    print("Testing CLI entry point")
    print("=" * 60)

    # Check if CLI script is created
    print("\nChecking CLI entry point...")

    # Build the package first
    dist_dir = Path("dist")
    if not dist_dir.exists():
        print("Building package first...")
        run_command("python -m build")

    # Install in development mode to test CLI
    print("\nInstalling in development mode...")
    run_command("pip install -e .")

    # Test CLI help
    print("\nTesting CLI help command...")
    try:
        output = run_command("ssr-mqtt-controller --help")
        if "usage:" in output.lower():
            print("✓ CLI help command works")

            # Check for available commands
            commands_to_check = [
                "start",
                "stop",
                "pause",
                "resume",
                "status",
                "list",
                "cleanup",
                "disk",
                "monitor",
            ]

            for cmd in commands_to_check:
                if cmd in output.lower():
                    print(f"  ✓ Command '{cmd}' found in help")
                else:
                    print(f"  ⚠ Command '{cmd}' not found in help")

            return True
        else:
            print("❌ CLI help not showing usage information")
            return False
    except subprocess.CalledProcessError:
        print("❌ CLI command failed")
        return False


def main():
    """Run all build tests."""
    print("=" * 60)
    print("MQTT-SSR-CONTROL BUILD TEST SUITE")
    print("=" * 60)

    # Store current directory
    original_dir = os.getcwd()
    project_dir = Path(__file__).parent

    try:
        os.chdir(project_dir)

        tests = [
            ("Package Build", test_build),
            ("Package Installation", test_install),
            ("CLI Entry Point", test_cli),
        ]

        results = []
        for test_name, test_func in tests:
            print(f"\n{'=' * 40}")
            print(f"Test: {test_name}")
            print(f"{'=' * 40}")
            try:
                result = test_func()
                results.append((test_name, result))
                if result:
                    print(f"\n✅ {test_name}: PASSED")
                else:
                    print(f"\n❌ {test_name}: FAILED")
            except Exception as e:
                print(f"\n❌ {test_name}: ERROR - {e}")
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
            print("\n✅ All build tests passed! Package is ready for distribution.")
            print("\nNext steps:")
            print("1. Commit changes to git")
            print("2. Push to GitHub: git push origin main")
            print("3. Tag release: git tag v1.0.0")
            print("4. Push tags: git push origin --tags")
            print("5. Upload to PyPI: python -m twine upload dist/*")
            return 0
        else:
            print(f"\n❌ {total - passed} test(s) failed.")
            print("Please fix the issues before distribution.")
            return 1

    finally:
        os.chdir(original_dir)


if __name__ == "__main__":
    sys.exit(main())
