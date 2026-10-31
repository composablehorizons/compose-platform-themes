import os
from pathlib import Path
import re
import subprocess
import sys


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def prepare(version):
    if not re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", version):
        raise ValueError("Use a release version such as 2.10.2, without a v prefix.")
    if git("status", "--porcelain"):
        raise ValueError("Commit or remove working tree changes before preparing a release.")

    tag = f"v{version}"
    exists = subprocess.run(
        ["git", "show-ref", "--verify", "--quiet", f"refs/tags/{tag}"], check=False
    ).returncode == 0
    if exists:
        manifest = git("show", f"{tag}:package.yml")
        if not re.search(rf"^version: {re.escape(version)}$", manifest, re.MULTILINE):
            raise ValueError(f"The immutable tag {tag} has a different package version.")
        subprocess.run(["git", "checkout", "--detach", tag], check=True)
    else:
        readme = Path("README.md")
        updated_readme, replacements = re.subn(
            r"com\.composables:composeunstyled-platformtheme:[0-9]+\.[0-9]+\.[0-9]+",
            f"com.composables:composeunstyled-platformtheme:{version}",
            readme.read_text(),
        )
        if replacements == 0:
            raise ValueError("The README is missing the platform-theme installation dependency.")
        subprocess.run(
            ["kpm", "version", version, "--no-git-tag-version", "--allow-same-version"],
            check=True,
        )
        readme.write_text(updated_readme)
        subprocess.run(["git", "add", "package.yml", "README.md"], check=True)
        subprocess.run(["git", "commit", "--allow-empty", "-m", f"Release {version}"], check=True)
        subprocess.run(["git", "tag", "-a", tag, "-m", f"Release {version}"], check=True)

    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with Path(output).open("a") as stream:
            stream.write(f"new_tag={str(not exists).lower()}\n")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("Provide the release version as the only argument.")
        prepare(sys.argv[1])
    except (ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
