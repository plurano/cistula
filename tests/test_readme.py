# SPDX-FileCopyrightText: 2026 Lusoris <lusoris@proton.me>
# SPDX-License-Identifier: EUPL-1.2
"""Run the usage examples of the README and the documentation against the installed package.

Each Python block of the pages in PAGES runs here as written. A renamed function or
argument then fails a test instead of leaving the first thing a new user
copies wrong.
"""

from __future__ import annotations

import hashlib
import json
import os
import runpy
import shutil
import subprocess
import textwrap
import tomllib
from html.parser import HTMLParser
from typing import TYPE_CHECKING

import pytest

from cistula import child_env, open_text_atomic, read_json, run, staged_path
from tool_loader import REPOSITORY

if TYPE_CHECKING:
    from pathlib import Path

FENCE = "```"
RAW_MAIN = "https://raw.githubusercontent.com/plurano/cistula/main/"
BANNER = ("docs/assets/readme-phone.png", "docs/assets/readme.png")
# The pages whose Python blocks a reader copies, in the order they are read.
PAGES = ("README.md", os.path.join("docs", "guarantees.md"), os.path.join("docs", "index.md"))
# The first example runs git; without it the test fails, it is not skipped.
GIT = shutil.which("git")
SH = shutil.which("sh")
# Run only this reviewed setup. A changed README must match it before a shell starts.
DEMO_SETUP = r"""demo=$(mktemp -d) && cd "$demo" &&
git init -q &&
git -c user.name=Example -c user.email=example@example.org \
  commit -q --no-gpg-sign --allow-empty -m "First build" &&
printf '{}\n' > record.json &&
printf 'sample build\n' > artifact.bin
"""


class BannerParser(HTMLParser):
    """Read the source and fallback of the first picture, ignoring other images."""

    def __init__(self) -> None:
        super().__init__()
        self.images: list[tuple[str, str | None]] = []
        self.in_picture = False
        self.finished = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "picture" and not self.finished:
            self.in_picture = True
        elif self.in_picture and tag in {"source", "img"}:
            url = dict(attrs).get("srcset" if tag == "source" else "src")
            self.images.append((tag, url))

    def handle_endtag(self, tag: str) -> None:
        if tag == "picture":
            self.in_picture = False
            self.finished = True


def assert_banner(text: str, root: str) -> None:
    parser = BannerParser()
    parser.feed(text)
    parser.close()
    phone, fallback = BANNER
    assert parser.images == [("source", RAW_MAIN + phone), ("img", RAW_MAIN + fallback)], "incorrect PyPI banner URLs"
    for path in BANNER:
        assert os.path.isfile(os.path.join(root, path)), f"missing banner file {path}"


def test_readme_banner_has_absolute_urls_for_existing_files() -> None:
    with open(os.path.join(REPOSITORY, PAGES[0]), encoding="utf-8") as file:
        assert_banner(file.read(), REPOSITORY)


@pytest.mark.parametrize("path", BANNER)
def test_banner_rejects_relative_or_missing_images(path: str, tmp_path: Path) -> None:
    phone, fallback = BANNER
    source = f'<source srcset="{RAW_MAIN}{phone}">'
    image = f'<img src="{RAW_MAIN}{fallback}">'
    picture = f"<picture>{source}{image}</picture>"
    with pytest.raises(AssertionError, match="incorrect PyPI banner URLs"):
        assert_banner(picture.replace(RAW_MAIN + path, path), REPOSITORY)
    with pytest.raises(AssertionError, match="incorrect PyPI banner URLs"):
        assert_banner(picture.replace(source if path == phone else image, ""), REPOSITORY)

    other = tmp_path / (fallback if path == phone else phone)
    other.parent.mkdir(parents=True)
    other.touch()
    with pytest.raises(AssertionError, match="missing banner file"):
        assert_banner(picture, str(tmp_path))


def python_blocks() -> list[str]:
    """Return the Python blocks of PAGES in their order, indentation removed."""
    lines: list[str] = []
    for page in PAGES:
        with open(os.path.join(REPOSITORY, page), encoding="utf-8") as file:
            lines.extend(file.read().splitlines(keepends=True))
    blocks: list[str] = []
    current: list[str] | None = None
    for line in lines:
        fence = line.strip()
        if current is None:
            if fence == f"{FENCE}python":
                current = []
        elif fence == FENCE:
            blocks.append(textwrap.dedent("".join(current)))
            current = None
        else:
            current.append(line)
    assert current is None, "a Python block of the pages is not closed"
    return blocks


def run_block(block: str, directory: Path, names: dict[str, object] | None = None) -> None:
    """Run one block as a script in `directory`, with `names` already defined."""
    path = directory / "example.py"
    path.write_text(block, encoding="utf-8")
    runpy.run_path(str(path), init_globals=names, run_name="__main__")


def git_environment(config: str = os.devnull) -> dict[str, str]:
    """Keep inherited Git settings and repository paths out of the examples."""
    return child_env(
        drop=["GIT_*"],
        overrides={"GIT_CONFIG_GLOBAL": config, "GIT_CONFIG_NOSYSTEM": "1"},
    )


def git(directory: Path, *arguments: str) -> str:
    # No configuration of the host: no signing, no hooks, a fixed identity.
    assert GIT is not None, "git is not on PATH"
    done = subprocess.run(
        [GIT, "-c", "user.name=Test", "-c", "user.email=test@example.org", *arguments],
        cwd=directory,
        env=git_environment(),
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    return done.stdout.strip()


def test_the_pages_hold_the_examples_this_file_runs() -> None:
    """The pages contain the five expected Python examples in order."""
    # A new example fails here until a test below runs it.
    blocks = python_blocks()

    assert len(blocks) == 5
    assert blocks[0].startswith("from cistula import ")
    assert blocks[1].startswith("from cistula import read_json_lines, write_json_lines")
    assert blocks[2].startswith("with open_text_atomic(")
    assert blocks[3].startswith("from cistula import DuplicateKeyError, loads_json")
    assert blocks[4] == blocks[1]


@pytest.mark.skipif(SH is None, reason="the README setup needs a POSIX shell")
def test_demo_works_with_signing_enabled(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A throwaway example must never request the reader's signing key."""
    with open(os.path.join(REPOSITORY, "README.md"), encoding="utf-8") as file:
        example = file.read().split("### Quick example", 1)[1]
    setup = example.split(f"{FENCE}sh\n", 1)[1].split(FENCE, 1)[0]
    assert setup == DEMO_SETUP
    # A caller such as a Git hook can export the location of another repository.
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "unrelated.git"))
    config = tmp_path / "gitconfig"
    config.write_text("[commit]\n\tgpgSign = true\n[gpg]\n\tprogram = missing-demo-signer\n", encoding="utf-8")
    env = git_environment(str(config))
    env["TMPDIR"] = str(tmp_path)
    assert SH is not None
    run([SH, "-e"], input=DEMO_SETUP, cwd=tmp_path, env=env, timeout=30, check=True)
    (artifact,) = tmp_path.glob("*/artifact.bin")
    assert artifact.read_bytes() == b"sample build\n"
    assert read_json(artifact.parent / "record.json") == {}
    assert git(artifact.parent, "rev-parse", "HEAD")


def test_the_first_example_records_the_commit_and_the_digest(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    git(tmp_path, "init", "--quiet")
    git(tmp_path, "commit", "--quiet", "--allow-empty", "--message=start")
    (tmp_path / "record.json").write_text('{"name": "artifact"}\n', encoding="utf-8")
    (tmp_path / "artifact.bin").write_bytes(b"\x00\x01artifact")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.chdir(tmp_path)

    run_block(python_blocks()[0], tmp_path)

    assert read_json(tmp_path / "record.json") == {
        "name": "artifact",
        "commit": git(tmp_path, "rev-parse", "HEAD"),
        "digest": hashlib.sha256(b"\x00\x01artifact").hexdigest(),
    }


class Frame:
    """Stands in for a data frame: a producer that opens the file by its name."""

    def to_parquet(self, path: str) -> None:
        with open(path, "wb") as file:
            file.write(b"PAR1 table PAR1")


def test_the_guarantees_example_writes_rows_in_a_block_and_a_file_by_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The block is a fragment: it uses names the surrounding code defines.
    records = [{"id": 1}, {"id": 2, "tags": ["a", "ä"]}]
    names: dict[str, object] = {
        "json": json,
        "open_text_atomic": open_text_atomic,
        "staged_path": staged_path,
        "records": records,
        "frame": Frame(),
    }
    monkeypatch.chdir(tmp_path)

    run_block(python_blocks()[2], tmp_path, names)

    rows = (tmp_path / "rows.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(row) for row in rows] == records
    assert (tmp_path / "table.parquet").read_bytes() == b"PAR1 table PAR1"
    assert sorted(os.listdir(tmp_path)) == ["example.py", "rows.jsonl", "table.parquet"]


@pytest.mark.parametrize("page", ["README.md", os.path.join("docs", "index.md")])
def test_json_lines_example_uses_the_installed_package(
    page: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Both entry points show the same runnable example and minimum version."""
    with open(os.path.join(REPOSITORY, page), encoding="utf-8") as file:
        text = file.read()
    assert "JSON Lines (unreleased)" not in text
    assert "Cistula 0.2.0" in text
    block = python_blocks()[1]
    assert f"{FENCE}python\n{block}{FENCE}" in text
    monkeypatch.chdir(tmp_path)
    run_block(block, tmp_path)
    rows = (tmp_path / "jobs.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(row) for row in rows] == [{"job": 1}, {"job": 2}]


def test_home_page_example_rejects_duplicate_keys(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The first example shows exactly what happens to a repeated setting."""
    run_block(python_blocks()[3], tmp_path)
    assert capsys.readouterr().out == "Duplicate port setting\n"


def test_home_page_links_to_the_runtime_dependencies() -> None:
    """Readers can verify the standard-library claim against the package metadata."""
    with open(os.path.join(REPOSITORY, PAGES[2]), encoding="utf-8") as page:
        url = "https://github.com/plurano/cistula/blob/main/pyproject.toml"
        assert f"[Python standard library]({url})" in page.read()
    with open(os.path.join(REPOSITORY, "pyproject.toml"), "rb") as manifest:
        assert tomllib.load(manifest)["project"]["dependencies"] == []
