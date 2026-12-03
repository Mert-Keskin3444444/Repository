from setuptools import setup, find_packages
setup(
    name="mert-engine",
    version="1.0.0",
    packages=find_packages(include=["mert_engine", "mert_engine.*"]),  # tests/ site-packages'a kurulmasın
    python_requires=">=3.10",
    entry_points={"console_scripts": ["mert=mert_engine.cli:main"]},
)
