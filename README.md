# simplupd

Universal CLI for publishing and updating packages in PyPI, NPM, Docker, Conda, Poetry, Yarn, pnpm, RubyGems, Cargo, Maven, Gradle, NuGet, Go, CRAN, GitHub, Artifact Registry and more.

- **Platforms:** macOS, Windows, Linux

## Installation

```bash
pip install .
```

Or from GitHub:

```bash
pip install git+https://github.com/StasX-Official/simplupd
```

## Usage

```bash
supd <platform> <publish|update> [options]
```

### Global Flags

- `--dry-run` — Show command without executing
- `--verbose` — Show command details
- `--version` — Show CLI version

### Examples

#### PyPI

```bash
supd pypi publish --token <PYPI_TOKEN> [--dry-run] [--verbose]
supd pypi update mypackage [--dry-run] [--verbose]
```

#### NPM

```bash
supd npm publish --tag beta --bump patch [--dry-run] [--verbose]
supd npm update mypackage [--dry-run] [--verbose]
```

#### Docker

```bash
supd docker publish --image myrepo/myimg:latest [--dry-run] [--verbose]
supd docker update myrepo/myimg:latest [--dry-run] [--verbose]
```

#### Conda

```bash
supd conda publish --user myanaconda [--dry-run] [--verbose]
supd conda update mypackage [--dry-run] [--verbose]
```

#### Poetry

```bash
supd poetry publish [--dry-run] [--verbose]
supd poetry update requests [--dry-run] [--verbose]
```

#### Yarn

```bash
supd yarn publish [--dry-run] [--verbose]
supd yarn update lodash [--dry-run] [--verbose]
```

#### pnpm

```bash
supd pnpm publish [--dry-run] [--verbose]
supd pnpm update lodash [--dry-run] [--verbose]
```

#### RubyGems

```bash
supd rubygems publish --gemspec my.gemspec --gemfile my-0.1.0.gem [--dry-run] [--verbose]
supd rubygems update mygem [--dry-run] [--verbose]
```

#### Cargo

```bash
supd cargo publish [--dry-run] [--verbose]
supd cargo update mycrate [--dry-run] [--verbose]
```

#### Maven

```bash
supd maven publish [--dry-run] [--verbose]
supd maven update mygroup:myartifact [--dry-run] [--verbose]
```

#### Gradle

```bash
supd gradle publish [--dry-run] [--verbose]
supd gradle update mydependency [--dry-run] [--verbose]
```

#### NuGet

```bash
supd nuget publish --nupkg my.nupkg [--dry-run] [--verbose]
supd nuget update My.Package [--dry-run] [--verbose]
```

#### Go

```bash
supd go publish --tag v1.2.3 [--dry-run] [--verbose]
supd go update github.com/user/repo [--dry-run] [--verbose]
```

#### CRAN

```bash
supd cran publish --tarball mypkg_0.1.0.tar.gz [--dry-run] [--verbose]
supd cran update dplyr [--dry-run] [--verbose]
```

#### GitHub Releases

```bash
supd github publish --tag v1.0.0 --title "Release 1.0.0" --notes "Initial release" [--dry-run] [--verbose]
supd github update --tag v1.0.0 --notes "Bugfixes" [--dry-run] [--verbose]
```

#### Artifact Registry (GCP/AWS)

```bash
supd artifact publish --image myimg:latest --repo gcr.io/myproj/myimg:latest [--dry-run] [--verbose]
supd artifact update gcr.io/myproj/myimg:latest [--dry-run] [--verbose]
```

## Features

- Cross-platform: macOS, Windows, Linux
- Dry-run and verbose modes
- Colorful output
- Command history (`~/.supd_history`)
- Auto-version bump for Python
- Git clean check before publish
- Unit tests before publish (if present)
- Progress bar for uploads
- Secure token handling (env or CLI)
- Extensible for new platforms

## Changelog

### 1.0.0

- Initial release
- PyPI, NPM, Docker, Conda, Poetry, Yarn, pnpm, RubyGems, Cargo, Maven, Gradle, NuGet, Go, CRAN, GitHub, Artifact Registry support
- Dry-run, verbose, color, command history, auto-version bump, git clean check, unit tests, progress bar

## License

MIT
