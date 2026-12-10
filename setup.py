from setuptools import setup, find_packages

with open("README.md", "r") as f:
    long_description = f.read()

setup(
    name="ecowater-softener-test",
    version="2.6.0",
    author="figorr",
    description="This a forked version only for testing purposes. The original code is property of barleybobs, you can find it at ecowater-softener. A small package to pull data from Ecowater water softeners",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/figorr/ecowater-softener",
    install_requires=[
        "ayla-iot-unofficial>=1.5.2,<2"
    ],
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ]
)
