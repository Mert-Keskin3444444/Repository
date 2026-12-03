from setuptools import setup, find_packages
setup(
    name="mert-engine",
    version="1.0.0",
    packages=find_packages(),
    python_requires=">=3.10",
    entry_points={"console_scripts": ["mert=mert_engine.cli:main"]},
)
