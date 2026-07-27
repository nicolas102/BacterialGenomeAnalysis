from setuptools import setup, find_packages

setup(
    name="bga_pipeline",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "pyyaml",
        "biopython",
        "pandas",
        "jinja2",
        "numpy",
        "requests",
    ],
    entry_points={
        "console_scripts": [
            "bga=bga_pipeline.main:main",
        ],
    },
)


