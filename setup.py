from setuptools import setup

setup(
    name="simplupd",
    version="1.0.0",
    py_modules=["supd"],
    entry_points={
        "console_scripts": [
            "supd=supd:main",
        ],
    },
    install_requires=[],
    author="Kozosvyst Stas",
    author_email="",
    description="Universal CLI for publishing and updating packages in PyPI, NPM, Docker, Conda, Poetry, Yarn, pnpm, RubyGems, Cargo, Maven, Gradle, NuGet, Go, CRAN, GitHub, Artifact Registry and more.",
    url="https://github.com/StasX-Official/simplupd",
    license="MIT",
    platforms=["any"],
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    include_package_data=True,
)
