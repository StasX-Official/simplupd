import argparse
import subprocess
import sys
import os
import time
import shutil

VERSION = "1.0.0"
HISTORY_FILE = os.path.expanduser("~/.supd_history")

def color(text, c):
    codes = {"green": "\033[92m", "red": "\033[91m", "yellow": "\033[93m", "reset": "\033[0m"}
    return f"{codes.get(c, '')}{text}{codes['reset']}"

def log_history(cmd):
    try:
        with open(HISTORY_FILE, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(map(str, cmd))}\n")
    except Exception:
        pass

def check_cli_exists(cli):
    if shutil.which(cli) is None:
        print(color(f"❌ Required CLI '{cli}' not found in PATH.", "red"))
        sys.exit(1)

def check_git_clean():
    check_cli_exists("git")
    try:
        res = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True)
        if res.stdout.strip():
            print(color("❌ Git working directory is not clean. Commit or stash changes before publishing.", "red"))
            sys.exit(1)
    except Exception:
        pass

def run_tests():
    if os.path.exists("pytest.ini") or os.path.exists("tests"):
        print(color("Running unit tests...", "yellow"))
        try:
            subprocess.run([sys.executable, "-m", "pytest"], check=True)
        except subprocess.CalledProcessError:
            print(color("❌ Tests failed. Aborting publish.", "red"))
            sys.exit(1)

def progress_bar(total, desc="Uploading"):
    for i in range(total + 1):
        percent = int(100 * i / total)
        bar = "#" * (percent // 5) + "-" * (20 - percent // 5)
        print(f"\r{desc}: [{bar}] {percent}%", end="", flush=True)
        time.sleep(0.01)
    print()

def auto_bump_version_py():
    if os.path.exists("pyproject.toml"):
        import re
        with open("pyproject.toml", "r+", encoding="utf-8") as f:
            content = f.read()
            m = re.search(r'version\s*=\s*"(\d+)\.(\d+)\.(\d+)"', content)
            if m:
                major, minor, patch = map(int, m.groups())
                patch += 1
                new_ver = f'{major}.{minor}.{patch}'
                content = re.sub(r'version\s*=\s*"\d+\.\d+\.\d+"', f'version = "{new_ver}"', content)
                f.seek(0)
                f.write(content)
                f.truncate()
                print(color(f"Auto-bumped version to {new_ver} in pyproject.toml", "yellow"))
    elif os.path.exists("setup.py"):
        import re
        with open("setup.py", "r+", encoding="utf-8") as f:
            content = f.read()
            m = re.search(r'version\s*=\s*"(\d+)\.(\d+)\.(\d+)"', content)
            if m:
                major, minor, patch = map(int, m.groups())
                patch += 1
                new_ver = f'{major}.{minor}.{patch}'
                content = re.sub(r'version\s*=\s*"\d+\.\d+\.\d+"', f'version="{new_ver}"', content)
                f.seek(0)
                f.write(content)
                f.truncate()
                print(color(f"Auto-bumped version to {new_ver} in setup.py", "yellow"))

def run_cmd(cmd, dry_run=False, verbose=False, success_msg=None, show_progress=False):
    if verbose or dry_run:
        print(color(f"[CMD] {' '.join(map(str, cmd))}", "yellow"))
    log_history(cmd)
    if dry_run:
        print(color("Dry-run mode: command not executed.", "yellow"))
        return
    try:
        if show_progress:
            progress_bar(50)
        subprocess.run(cmd, check=True)
        if success_msg:
            print(color(f"✅ {success_msg}", "green"))
    except subprocess.CalledProcessError as e:
        print(color(f"❌ Error: {e}", "red"))
        sys.exit(1)

def publish_pypi(args):
    check_cli_exists("twine")
    check_cli_exists("build")
    check_git_clean()
    run_tests()
    auto_bump_version_py()
    if not os.path.isdir("dist") or not os.listdir("dist"):
        print(color("❌ dist/ directory is missing or empty. Run build first.", "red"))
        sys.exit(1)
    print(color("Running twine check...", "yellow"))
    run_cmd([sys.executable, "-m", "twine", "check", "dist/*"], dry_run=args.dry_run, verbose=args.verbose)
    token = args.token or os.environ.get("PYPI_TOKEN")
    if not token:
        print(color("❌ PyPI token not provided. Use --token or set PYPI_TOKEN env variable.", "red"))
        sys.exit(1)
    if not any(f.endswith(".whl") for f in os.listdir("dist")) or not any(f.endswith(".tar.gz") for f in os.listdir("dist")):
        print(color("Building wheel and sdist...", "yellow"))
        run_cmd([sys.executable, "-m", "build"], dry_run=args.dry_run, verbose=args.verbose)
    cmd = [
        sys.executable, "-m", "twine", "upload", "dist/*",
        "-u", "__token__", "-p", token
    ]
    run_cmd(cmd, dry_run=args.dry_run, verbose=args.verbose, success_msg="PyPI package published!")

def update_pypi(args):
    run_cmd(
        [sys.executable, "-m", "pip", "install", "--upgrade", args.package],
        dry_run=args.dry_run, verbose=args.verbose, success_msg=f"PyPI package '{args.package}' updated!"
    )

def publish_npm(args):
    check_cli_exists("npm")
    check_git_clean()
    run_tests()
    if args.bump:
        bump_type = args.bump
        run_cmd(["npm", "version", bump_type], dry_run=args.dry_run, verbose=args.verbose)
    if args.login:
        run_cmd(["npm", "login"], dry_run=args.dry_run, verbose=args.verbose)
    cmd = ["npm", "publish"]
    if args.tag:
        cmd += ["--tag", args.tag]
    run_cmd(cmd, dry_run=args.dry_run, verbose=args.verbose, success_msg="NPM package published!", show_progress=True)
    if args.release_notes:
        try:
            notes = subprocess.check_output(["git", "log", "-1", "--pretty=%B"], text=True).strip()
            print(color(f"Release notes:\n{notes}", "yellow"))
        except Exception:
            pass

def update_npm(args):
    check_cli_exists("npm")
    run_cmd(
        ["npm", "update", args.package],
        dry_run=args.dry_run, verbose=args.verbose, success_msg=f"NPM package '{args.package}' updated!"
    )

def publish_conda(args):
    check_cli_exists("conda")
    check_cli_exists("anaconda")
    run_cmd(["conda", "build", "."], dry_run=args.dry_run, verbose=args.verbose)
    if not os.path.isdir("output") or not any(f.endswith(".tar.bz2") for f in os.listdir("output")):
        print(color("❌ No built conda package found in output/.", "red"))
        sys.exit(1)
    run_cmd(["anaconda", "upload", "--user", args.user, "output/*.tar.bz2"], dry_run=args.dry_run, verbose=args.verbose, success_msg="Conda package published!")

def update_conda(args):
    check_cli_exists("conda")
    run_cmd(["conda", "update", args.package], dry_run=args.dry_run, verbose=args.verbose, success_msg=f"Conda package '{args.package}' updated!")

def publish_poetry(args):
    check_cli_exists("poetry")
    run_cmd(["poetry", "build"], dry_run=args.dry_run, verbose=args.verbose)
    run_cmd(["poetry", "publish"], dry_run=args.dry_run, verbose=args.verbose, success_msg="Poetry package published!")

def update_poetry(args):
    check_cli_exists("poetry")
    run_cmd(["poetry", "update", args.package], dry_run=args.dry_run, verbose=args.verbose, success_msg=f"Poetry dep '{args.package}' updated!")

def publish_hatch(args):
    check_cli_exists("hatch")
    run_cmd(["hatch", "build"], dry_run=args.dry_run, verbose=args.verbose)
    run_cmd(["hatch", "publish"], dry_run=args.dry_run, verbose=args.verbose, success_msg="Hatch package published!")

def update_hatch(args):
    check_cli_exists("hatch")
    run_cmd(["hatch", "dep", "update", args.package], dry_run=args.dry_run, verbose=args.verbose, success_msg=f"Hatch dep '{args.package}' updated!")

def publish_yarn(args):
    check_cli_exists("yarn")
    run_cmd(["yarn", "publish"], dry_run=args.dry_run, verbose=args.verbose, success_msg="Yarn package published!")

def update_yarn(args):
    check_cli_exists("yarn")
    run_cmd(["yarn", "upgrade", args.package], dry_run=args.dry_run, verbose=args.verbose, success_msg=f"Yarn package '{args.package}' updated!")

def publish_pnpm(args):
    check_cli_exists("pnpm")
    run_cmd(["pnpm", "publish"], dry_run=args.dry_run, verbose=args.verbose, success_msg="pnpm package published!")

def update_pnpm(args):
    check_cli_exists("pnpm")
    run_cmd(["pnpm", "update", args.package], dry_run=args.dry_run, verbose=args.verbose, success_msg=f"pnpm package '{args.package}' updated!")

def publish_rubygems(args):
    check_cli_exists("gem")
    if not os.path.isfile(args.gemspec):
        print(color(f"❌ gemspec file '{args.gemspec}' not found.", "red"))
        sys.exit(1)
    run_cmd(["gem", "build", args.gemspec], dry_run=args.dry_run, verbose=args.verbose)
    if not os.path.isfile(args.gemfile):
        print(color(f"❌ gem file '{args.gemfile}' not found.", "red"))
        sys.exit(1)
    run_cmd(["gem", "push", args.gemfile], dry_run=args.dry_run, verbose=args.verbose, success_msg="RubyGem published!")

def update_rubygems(args):
    check_cli_exists("gem")
    run_cmd(["gem", "update", args.package], dry_run=args.dry_run, verbose=args.verbose, success_msg=f"Gem '{args.package}' updated!")

def publish_cargo(args):
    check_cli_exists("cargo")
    run_cmd(["cargo", "publish"], dry_run=args.dry_run, verbose=args.verbose, success_msg="Cargo crate published!")

def update_cargo(args):
    check_cli_exists("cargo")
    run_cmd(["cargo", "update", "-p", args.package], dry_run=args.dry_run, verbose=args.verbose, success_msg=f"Cargo crate '{args.package}' updated!")

def publish_maven(args):
    check_cli_exists("mvn")
    run_cmd(["mvn", "deploy"], dry_run=args.dry_run, verbose=args.verbose, success_msg="Maven artifact published!")

def update_maven(args):
    check_cli_exists("mvn")
    run_cmd(["mvn", "versions:use-latest-versions", "-Dincludes=" + args.package], dry_run=args.dry_run, verbose=args.verbose, success_msg=f"Maven dep '{args.package}' updated!")

def publish_gradle(args):
    check_cli_exists("gradle")
    run_cmd(["gradle", "publish"], dry_run=args.dry_run, verbose=args.verbose, success_msg="Gradle artifact published!")

def update_gradle(args):
    check_cli_exists("gradle")
    run_cmd(["gradle", "dependencies", "--update-locks", args.package], dry_run=args.dry_run, verbose=args.verbose, success_msg=f"Gradle dep '{args.package}' updated!")

def publish_nuget(args):
    check_cli_exists("dotnet")
    if not os.path.isfile(args.nupkg):
        print(color(f"❌ nupkg file '{args.nupkg}' not found.", "red"))
        sys.exit(1)
    run_cmd(["dotnet", "pack"], dry_run=args.dry_run, verbose=args.verbose)
    run_cmd(["dotnet", "nuget", "push", args.nupkg], dry_run=args.dry_run, verbose=args.verbose, success_msg="NuGet package published!")

def update_nuget(args):
    check_cli_exists("dotnet")
    run_cmd(["dotnet", "add", "package", args.package], dry_run=args.dry_run, verbose=args.verbose, success_msg=f"NuGet package '{args.package}' updated!")

def publish_go(args):
    check_cli_exists("go")
    check_git_clean()
    run_cmd(["go", "mod", "tidy"], dry_run=args.dry_run, verbose=args.verbose)
    run_cmd(["git", "tag", args.tag], dry_run=args.dry_run, verbose=args.verbose)
    run_cmd(["git", "push", "origin", args.tag], dry_run=args.dry_run, verbose=args.verbose, success_msg="Go module published!")

def update_go(args):
    check_cli_exists("go")
    run_cmd(["go", "get", "-u", args.package], dry_run=args.dry_run, verbose=args.verbose, success_msg=f"Go module '{args.package}' updated!")

def publish_cran(args):
    check_cli_exists("R")
    if not os.path.isfile(args.tarball):
        print(color(f"❌ tarball '{args.tarball}' not found.", "red"))
        sys.exit(1)
    run_cmd(["R", "CMD", "build", "."], dry_run=args.dry_run, verbose=args.verbose)
    run_cmd(["R", "CMD", "check", args.tarball], dry_run=args.dry_run, verbose=args.verbose)
    print(color("Submit to CRAN via web interface or email.", "yellow"))

def update_cran(args):
    check_cli_exists("R")
    run_cmd(["R", "-e", f"install.packages('{args.package}')"], dry_run=args.dry_run, verbose=args.verbose, success_msg=f"R package '{args.package}' updated!")

def publish_docker(args):
    check_cli_exists("docker")
    if not os.path.isfile("Dockerfile"):
        print(color("❌ Dockerfile not found in current directory.", "red"))
        sys.exit(1)
    run_cmd(["docker", "build", "-t", args.image, "."], dry_run=args.dry_run, verbose=args.verbose)
    run_cmd(["docker", "push", args.image], dry_run=args.dry_run, verbose=args.verbose, success_msg="Docker image published!")

def update_docker(args):
    check_cli_exists("docker")
    run_cmd(["docker", "pull", args.image], dry_run=args.dry_run, verbose=args.verbose, success_msg=f"Docker image '{args.image}' updated!")

def publish_github(args):
    check_cli_exists("gh")
    run_cmd(["gh", "release", "create", args.tag, "--title", args.title, "--notes", args.notes], dry_run=args.dry_run, verbose=args.verbose, success_msg="GitHub release published!")

def update_github(args):
    check_cli_exists("gh")
    run_cmd(["gh", "release", "edit", args.tag, "--notes", args.notes], dry_run=args.dry_run, verbose=args.verbose, success_msg=f"GitHub release '{args.tag}' updated!")

def publish_artifact(args):
    check_cli_exists("docker")
    if not os.path.isfile("Dockerfile"):
        print(color("❌ Dockerfile not found in current directory.", "red"))
        sys.exit(1)
    run_cmd(["docker", "build", "-t", args.image, "."], dry_run=args.dry_run, verbose=args.verbose)
    run_cmd(["docker", "tag", args.image, args.repo], dry_run=args.dry_run, verbose=args.verbose)
    run_cmd(["docker", "push", args.repo], dry_run=args.dry_run, verbose=args.verbose, success_msg="Artifact Registry image published!")

def update_artifact(args):
    check_cli_exists("docker")
    run_cmd(["docker", "pull", args.repo], dry_run=args.dry_run, verbose=args.verbose, success_msg=f"Artifact Registry image '{args.repo}' updated!")

def add_common_flags(parser):
    parser.add_argument("--dry-run", action="store_true", help="Show command without executing")
    parser.add_argument("--verbose", action="store_true", help="Show command details")

def main():
    if sys.version_info < (3, 7):
        print(color("❌ Python 3.7+ required.", "red"))
        sys.exit(1)
    parser = argparse.ArgumentParser(prog="supd", description="simplupd CLI tool")
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")

    subparsers = parser.add_subparsers(dest="command")
    
    pypi = subparsers.add_parser("pypi", help="PyPI operations")
    pypi_sub = pypi.add_subparsers(dest="action")

    pypi_pub = pypi_sub.add_parser("publish", help="Publish to PyPI")
    pypi_pub.add_argument("--token", help="PyPI API token (or use PYPI_TOKEN env)")
    add_common_flags(pypi_pub)
    pypi_pub.set_defaults(func=publish_pypi)

    pypi_upd = pypi_sub.add_parser("update", help="Update PyPI package")
    pypi_upd.add_argument("package", help="Package name to update")
    add_common_flags(pypi_upd)
    pypi_upd.set_defaults(func=update_pypi)

    npm = subparsers.add_parser("npm", help="NPM operations")
    npm_sub = npm.add_subparsers(dest="action")

    npm_pub = npm_sub.add_parser("publish", help="Publish to NPM")
    npm_pub.add_argument("--tag", help="NPM tag")
    npm_pub.add_argument("--bump", choices=["patch", "minor", "major"], help="Auto bump version")
    npm_pub.add_argument("--login", action="store_true", help="Run npm login before publish")
    npm_pub.add_argument("--release-notes", action="store_true", help="Show release notes from last git commit")
    add_common_flags(npm_pub)
    npm_pub.set_defaults(func=publish_npm)

    npm_upd = npm_sub.add_parser("update", help="Update NPM package")
    npm_upd.add_argument("package", help="Package name to update")
    add_common_flags(npm_upd)
    npm_upd.set_defaults(func=update_npm)

    conda = subparsers.add_parser("conda", help="Conda operations")
    conda_sub = conda.add_subparsers(dest="action")
    conda_pub = conda_sub.add_parser("publish", help="Publish to Conda")
    conda_pub.add_argument("--user", required=True, help="Anaconda username")
    add_common_flags(conda_pub)
    conda_pub.set_defaults(func=publish_conda)
    conda_upd = conda_sub.add_parser("update", help="Update Conda package")
    conda_upd.add_argument("package", help="Package name to update")
    add_common_flags(conda_upd)
    conda_upd.set_defaults(func=update_conda)

    poetry = subparsers.add_parser("poetry", help="Poetry operations")
    poetry_sub = poetry.add_subparsers(dest="action")
    poetry_pub = poetry_sub.add_parser("publish", help="Publish with Poetry")
    add_common_flags(poetry_pub)
    poetry_pub.set_defaults(func=publish_poetry)
    poetry_upd = poetry_sub.add_parser("update", help="Update Poetry dependency")
    poetry_upd.add_argument("package", help="Dependency to update")
    add_common_flags(poetry_upd)
    poetry_upd.set_defaults(func=update_poetry)

    hatch = subparsers.add_parser("hatch", help="Hatch operations")
    hatch_sub = hatch.add_subparsers(dest="action")
    hatch_pub = hatch_sub.add_parser("publish", help="Publish with Hatch")
    add_common_flags(hatch_pub)
    hatch_pub.set_defaults(func=publish_hatch)
    hatch_upd = hatch_sub.add_parser("update", help="Update Hatch dependency")
    hatch_upd.add_argument("package", help="Dependency to update")
    add_common_flags(hatch_upd)
    hatch_upd.set_defaults(func=update_hatch)

    yarn = subparsers.add_parser("yarn", help="Yarn operations")
    yarn_sub = yarn.add_subparsers(dest="action")
    yarn_pub = yarn_sub.add_parser("publish", help="Publish with Yarn")
    add_common_flags(yarn_pub)
    yarn_pub.set_defaults(func=publish_yarn)
    yarn_upd = yarn_sub.add_parser("update", help="Update Yarn package")
    yarn_upd.add_argument("package", help="Package to update")
    add_common_flags(yarn_upd)
    yarn_upd.set_defaults(func=update_yarn)

    pnpm = subparsers.add_parser("pnpm", help="pnpm operations")
    pnpm_sub = pnpm.add_subparsers(dest="action")
    pnpm_pub = pnpm_sub.add_parser("publish", help="Publish with pnpm")
    add_common_flags(pnpm_pub)
    pnpm_pub.set_defaults(func=publish_pnpm)
    pnpm_upd = pnpm_sub.add_parser("update", help="Update pnpm package")
    pnpm_upd.add_argument("package", help="Package to update")
    add_common_flags(pnpm_upd)
    pnpm_upd.set_defaults(func=update_pnpm)

    rubygems = subparsers.add_parser("rubygems", help="RubyGems operations")
    rubygems_sub = rubygems.add_subparsers(dest="action")
    rubygems_pub = rubygems_sub.add_parser("publish", help="Publish to RubyGems")
    rubygems_pub.add_argument("--gemspec", required=True, help="Gem spec file")
    rubygems_pub.add_argument("--gemfile", required=True, help="Built gem file")
    add_common_flags(rubygems_pub)
    rubygems_pub.set_defaults(func=publish_rubygems)
    rubygems_upd = rubygems_sub.add_parser("update", help="Update gem")
    rubygems_upd.add_argument("package", help="Gem to update")
    add_common_flags(rubygems_upd)
    rubygems_upd.set_defaults(func=update_rubygems)

    cargo = subparsers.add_parser("cargo", help="Cargo operations")
    cargo_sub = cargo.add_subparsers(dest="action")
    cargo_pub = cargo_sub.add_parser("publish", help="Publish to crates.io")
    add_common_flags(cargo_pub)
    cargo_pub.set_defaults(func=publish_cargo)
    cargo_upd = cargo_sub.add_parser("update", help="Update crate")
    cargo_upd.add_argument("package", help="Crate to update")
    add_common_flags(cargo_upd)
    cargo_upd.set_defaults(func=update_cargo)

    maven = subparsers.add_parser("maven", help="Maven operations")
    maven_sub = maven.add_subparsers(dest="action")
    maven_pub = maven_sub.add_parser("publish", help="Publish with Maven")
    add_common_flags(maven_pub)
    maven_pub.set_defaults(func=publish_maven)
    maven_upd = maven_sub.add_parser("update", help="Update Maven dependency")
    maven_upd.add_argument("package", help="Dependency to update")
    add_common_flags(maven_upd)
    maven_upd.set_defaults(func=update_maven)

    gradle = subparsers.add_parser("gradle", help="Gradle operations")
    gradle_sub = gradle.add_subparsers(dest="action")
    gradle_pub = gradle_sub.add_parser("publish", help="Publish with Gradle")
    add_common_flags(gradle_pub)
    gradle_pub.set_defaults(func=publish_gradle)
    gradle_upd = gradle_sub.add_parser("update", help="Update Gradle dependency")
    gradle_upd.add_argument("package", help="Dependency to update")
    add_common_flags(gradle_upd)
    gradle_upd.set_defaults(func=update_gradle)

    nuget = subparsers.add_parser("nuget", help="NuGet operations")
    nuget_sub = nuget.add_subparsers(dest="action")
    nuget_pub = nuget_sub.add_parser("publish", help="Publish to NuGet")
    nuget_pub.add_argument("--nupkg", required=True, help="NuGet package file")
    add_common_flags(nuget_pub)
    nuget_pub.set_defaults(func=publish_nuget)
    nuget_upd = nuget_sub.add_parser("update", help="Update NuGet package")
    nuget_upd.add_argument("package", help="Package to update")
    add_common_flags(nuget_upd)
    nuget_upd.set_defaults(func=update_nuget)

    go = subparsers.add_parser("go", help="Go modules operations")
    go_sub = go.add_subparsers(dest="action")
    go_pub = go_sub.add_parser("publish", help="Publish Go module")
    go_pub.add_argument("--tag", required=True, help="Git tag for release")
    add_common_flags(go_pub)
    go_pub.set_defaults(func=publish_go)
    go_upd = go_sub.add_parser("update", help="Update Go module")
    go_upd.add_argument("package", help="Module to update")
    add_common_flags(go_upd)
    go_upd.set_defaults(func=update_go)

    cran = subparsers.add_parser("cran", help="CRAN operations")
    cran_sub = cran.add_subparsers(dest="action")
    cran_pub = cran_sub.add_parser("publish", help="Publish to CRAN")
    cran_pub.add_argument("--tarball", required=True, help="Built tar.gz file")
    add_common_flags(cran_pub)
    cran_pub.set_defaults(func=publish_cran)
    cran_upd = cran_sub.add_parser("update", help="Update R package")
    cran_upd.add_argument("package", help="R package to update")
    add_common_flags(cran_upd)
    cran_upd.set_defaults(func=update_cran)

    docker = subparsers.add_parser("docker", help="Docker operations")
    docker_sub = docker.add_subparsers(dest="action")
    docker_pub = docker_sub.add_parser("publish", help="Publish Docker image")
    docker_pub.add_argument("--image", required=True, help="Docker image name:tag")
    add_common_flags(docker_pub)
    docker_pub.set_defaults(func=publish_docker)
    docker_upd = docker_sub.add_parser("update", help="Update Docker image")
    docker_upd.add_argument("image", help="Docker image name:tag")
    add_common_flags(docker_upd)
    docker_upd.set_defaults(func=update_docker)

    github = subparsers.add_parser("github", help="GitHub Packages/Release")
    github_sub = github.add_subparsers(dest="action")
    github_pub = github_sub.add_parser("publish", help="Publish GitHub release")
    github_pub.add_argument("--tag", required=True, help="Release tag")
    github_pub.add_argument("--title", required=True, help="Release title")
    github_pub.add_argument("--notes", required=True, help="Release notes")
    add_common_flags(github_pub)
    github_pub.set_defaults(func=publish_github)
    github_upd = github_sub.add_parser("update", help="Update GitHub release")
    github_upd.add_argument("--tag", required=True, help="Release tag")
    github_upd.add_argument("--notes", required=True, help="Release notes")
    add_common_flags(github_upd)
    github_upd.set_defaults(func=update_github)

    artifact = subparsers.add_parser("artifact", help="Artifact Registry (GCP/AWS) Docker")
    artifact_sub = artifact.add_subparsers(dest="action")
    artifact_pub = artifact_sub.add_parser("publish", help="Publish Docker image to Artifact Registry")
    artifact_pub.add_argument("--image", required=True, help="Local Docker image")
    artifact_pub.add_argument("--repo", required=True, help="Remote repo (gcr.io/... or aws...)")
    add_common_flags(artifact_pub)
    artifact_pub.set_defaults(func=publish_artifact)
    artifact_upd = artifact_sub.add_parser("update", help="Update Artifact Registry image")
    artifact_upd.add_argument("repo", help="Remote repo (gcr.io/... or aws...)")
    add_common_flags(artifact_upd)
    artifact_upd.set_defaults(func=update_artifact)

    args = parser.parse_args()
    if hasattr(args, "func"):
        args.func(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
