# setup.py
from setuptools import setup, find_packages

setup(
    name="sentinel2-processor",
    version="1.0.0",
    author="Your Research Team",
    description="Advanced Sentinel-2 Data Processing System for Research Applications",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/sentinel2-processor",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Topic :: Scientific/Engineering :: GIS",
        "Topic :: Scientific/Engineering :: Image Processing",
    ],
    python_requires=">=3.8",
    install_requires=[
        "numpy>=1.21.0",
        "xarray>=0.19.0",
        "rioxarray>=0.9.0",
        "rasterio>=1.2.0",
        "geopandas>=0.10.0",
        "shapely>=1.8.0",
        "matplotlib>=3.4.0",
        "seaborn>=0.11.0",
        "scikit-learn>=0.24.0",
        "scipy>=1.7.0",
        "pandas>=1.3.0",
        "cartopy>=0.20.0",
        "earthpy>=0.9.0",
        "pyyaml>=5.4.0",
    ],
    entry_points={
        "console_scripts": [
            "sentinel2-process=main:main",
        ],
    },
)