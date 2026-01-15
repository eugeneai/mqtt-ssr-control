#!/usr/bin/env python3
"""
Setup script for SimpleScreenRecorder MQTT Integration package.

This package provides MQTT-based control for SimpleScreenRecorder,
allowing remote management of screen recording sessions.
"""

import os

from setuptools import find_packages, setup

# Read the contents of README.md
with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

# Read requirements from requirements.txt
with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [
        line.strip() for line in fh if line.strip() and not line.startswith("#")
    ]

# Filter out development dependencies
install_requires = []
for req in requirements:
    # Skip development dependencies and comments
    if req.startswith("#") or any(
        dev_keyword in req.lower()
        for dev_keyword in ["pytest", "black", "flake8", "mypy"]
    ):
        continue
    install_requires.append(req)

setup(
    name="simplescreenrecorder-mqtt-integration",
    version="1.0.0",
    author="MQTT Screen Recording Controller Team",
    author_email="",
    description="MQTT-based control system for SimpleScreenRecorder",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/simplescreenrecorder-mqtt-integration",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: System Administrators",
        "Topic :: Multimedia :: Video :: Capture",
        "Topic :: Communications",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Operating System :: POSIX :: Linux",
        "Operating System :: Unix",
    ],
    python_requires=">=3.8",
    install_requires=install_requires,
    extras_require={
        "dev": [
            "pytest>=7.4.3",
            "pytest-asyncio>=0.21.1",
            "black>=23.11.0",
            "flake8>=6.1.0",
            "mypy>=1.7.1",
        ],
        "web": [
            "fastapi>=0.104.1",
            "uvicorn[standard]>=0.24.0",
            "websockets>=12.0",
        ],
        "notifications": [
            "requests>=2.31.0",
        ],
        "full": [
            "fastapi>=0.104.1",
            "uvicorn[standard]>=0.24.0",
            "websockets>=12.0",
            "requests>=2.31.0",
            "pyyaml>=6.0.1",
        ],
    },
    entry_points={
        "console_scripts": [
            "ssr-mqtt-controller=simplescreenrecorder_integration.cli:main",
        ],
    },
    include_package_data=True,
    package_data={
        "simplescreenrecorder_integration": [
            "config/*.yaml",
            "config/*.json",
            "docs/*.md",
        ],
    },
    data_files=[
        (
            "share/doc/simplescreenrecorder-mqtt-integration",
            [
                "README.md",
                "LICENSE",
                "CHANGELOG.md",
            ],
        ),
        (
            "share/examples/simplescreenrecorder-mqtt-integration",
            [
                "examples/basic_config.yaml",
                "examples/mqtt_config.json",
            ],
        ),
    ],
    project_urls={
        "Bug Reports": "https://github.com/yourusername/simplescreenrecorder-mqtt-integration/issues",
        "Source": "https://github.com/yourusername/simplescreenrecorder-mqtt-integration",
        "Documentation": "https://github.com/yourusername/simplescreenrecorder-mqtt-integration/wiki",
    },
    keywords=[
        "mqtt",
        "simplescreenrecorder",
        "screen-recording",
        "automation",
        "remote-control",
        "video-capture",
    ],
    license="MIT",
)
