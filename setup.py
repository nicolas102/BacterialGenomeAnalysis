from setuptools import setup, find_packages

setup(
    name="bga_pipeline",
    version="0.1.0",
    packages=find_packages(where="modules"),
    package_dir={"": "modules"},
    include_package_data=True,
    install_requires=[
        "biopython",
        "requests"
    ],
    entry_points={
        "console_scripts": [
            "bga_pipeline=main:main",
        ],
    },
)
