<!-- markdownlint-disable MD013 MD023 MD033 MD036 MD041 -->
<!-- The banner uses centred inline HTML, and badge and table lines exceed
     80 columns, so those rules are off for this file.
     The prose below wraps at 80 columns. -->
<div align="center">

  <picture>
    <source media="(max-width: 600px)" srcset="https://raw.githubusercontent.com/plurano/cistula/main/docs/assets/readme-phone.png">
    <img src="https://raw.githubusercontent.com/plurano/cistula/main/docs/assets/readme.png" width="100%" alt="Cistula, a wooden toolbox with a brass latch">
  </picture>

</div>

# Cistula

Standard-library Python helpers to run commands under a required time limit,
read strict JSON, replace files atomically, and compute SHA-256 digests.

[![PyPI](https://img.shields.io/pypi/v/cistula?style=for-the-badge&logo=pypi&logoColor=white&labelColor=111a35&color=3b82f6&label=PyPI)](https://pypi.org/project/cistula/)
[![Python](https://img.shields.io/pypi/pyversions/cistula?style=for-the-badge&logo=python&logoColor=white&labelColor=111a35&color=06b6d4&label=Python)](https://pypi.org/project/cistula/)
[![Verification gate](https://img.shields.io/github/actions/workflow/status/plurano/cistula/ci.yml?branch=main&event=push&style=for-the-badge&labelColor=111a35&label=Verification%20gate)](https://github.com/plurano/cistula/actions/workflows/ci.yml)

[Read the guide](https://plurano.github.io/cistula/) ·
[Check the guarantees](https://plurano.github.io/cistula/guarantees/) ·
[See platform limits](https://plurano.github.io/cistula/limits/)

## Get started

### Install

Requires Python 3.11 or newer on Linux, with no third-party dependencies.

```sh
pip install cistula
```

### Quick example

Record the current Git commit and the SHA-256 digest of a build artifact in
`record.json`. To try it without touching your project files, start in a
temporary directory. Only the empty example commit is unsigned.

```sh
demo=$(mktemp -d) && cd "$demo" &&
git init -q &&
git -c user.name=Example -c user.email=example@example.org \
  commit -q --no-gpg-sign --allow-empty -m "First build" &&
printf '{}\n' > record.json &&
printf 'sample build\n' > artifact.bin
```

Run this Python code in the same directory.

```python
from cistula import read_json, run, sha256_file, write_json

result = run(["git", "rev-parse", "HEAD"], timeout=30, check=True)
record = read_json("record.json")
record["commit"] = result.stdout.strip()
record["digest"] = sha256_file("artifact.bin")
write_json("record.json", record)
```

<details>
<summary>Install a reproducible wheel pinned by SHA-256 hash</summary>

Every host and supported Python interpreter builds identical wheel and source
distribution bytes from the same commit (see
[Reproducible package](https://plurano.github.io/cistula/development/#reproducible-package)).
Build the package to print the wheel's SHA-256 digest:

```sh
make package          # prints the SHA-256 of dist/*.whl
```

Pin that wheel file and digest in `requirements.txt`:

```text
cistula @ file:///path/to/dist/cistula-0.1.0-py3-none-any.whl --hash=sha256:<hash printed by make package>
```

Install the pinned wheel with `pip install --require-hashes -r requirements.txt`.

</details>

## Modules and guarantees

Cistula ships `py.typed` type annotations, uses only the Python standard
library, and loads or calls no network modules.

| Module | What it provides |
| --- | --- |
| `cistula.process` | `run` executes an argument sequence (never a shell) in its own process group under a required positive `timeout`. On expiry it sends `SIGTERM` to the group, then `SIGKILL` if the child still runs or any process holds an output pipe open after `kill_after` seconds (default `2.0`). `child_env` builds a filtered environment dictionary without changing `os.environ`. |
| `cistula.files` | `read_json` and `loads_json` reject duplicate object keys (`DuplicateKeyError`), byte-order marks, `NaN`, `Infinity`, and overflowing floating-point literals (`ValueError`). `write_bytes_atomic`, `write_text_atomic`, and `write_json` write a temporary file beside the target, flush to disk, rename in one step, and flush the directory (`durable=True` by default; pass `durable=False` for regenerable caches, or `parents=True` to create missing directories). `open_bytes_atomic`, `open_text_atomic`, and `staged_path` provide the same atomic replace in a `with` block. |
| `cistula.digest` | `sha256_file` (streamed in chunks), `sha256_bytes`, and `sha256_text` (UTF-8) return lowercase hexadecimal SHA-256 digests. |

Every public name in `process`, `files`, and `digest`—including error classes
(`ProcessError`, `CommandNotStartedError`, `CommandNotFoundError`,
`CommandFailedError`, `CommandTimeoutError`, `DuplicateKeyError`), `Result`, and `JsonValue`—is also re-exported at the top level
of `cistula`.

**JSON Lines (unreleased)**

PyPI 0.1.0 handles single JSON documents. For JSON Lines, run these
commands from a clean checkout of the main branch with Python 3.11–3.15.
A separate environment keeps the development wheel apart from the PyPI
release, which shares its version number.

```sh
make package PYTHON=python3
python3 -m venv .venv/preview
.venv/preview/bin/python -m pip install --no-index --no-deps dist/*.whl
.venv/preview/bin/python -c 'from cistula import read_json_lines'
```

`read_json_lines` and `loads_json_lines` report the first invalid row with
its line number in `JsonLineError`. `write_json_lines` replaces the file
atomically.

<details>
<summary>Module flow diagram and test discipline</summary>

- Every public function has positive, negative, and boundary tests on Linux
  across Python 3.11 to 3.15, with 100% branch coverage required.
- Building from the same commit produces byte-identical wheel and source
  distribution files across hosts and supported interpreters.

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'fontFamily': 'ui-sans-serif, Segoe UI, Helvetica, Arial, sans-serif', 'fontSize': '15px', 'primaryColor': '#111a35', 'primaryTextColor': '#e2e8f0', 'primaryBorderColor': '#3b82f6', 'lineColor': '#3b82f6', 'edgeLabelBackground': '#111a35', 'tertiaryColor': '#0b1020'}}}%%
flowchart TD
  classDef input fill:#0b1020,stroke:#06b6d4,stroke-width:2px,color:#e2e8f0
  classDef step fill:#111a35,stroke:#3b82f6,stroke-width:2px,color:#e2e8f0
  classDef decide fill:#111a35,stroke:#8b5cf6,stroke-width:2px,color:#e2e8f0

  repo["Caller"]:::input
  proc["process"]:::step
  files["files"]:::step
  digest["digest"]:::step
  limit["Run under a required<br/>time limit"]:::decide
  kill["On expiry: SIGTERM to group,<br/>SIGKILL if running or pipes stay open"]:::step
  read["Read: refuse repeated keys,<br/>NaN, and Infinity"]:::step
  write["Write: temporary file, flush,<br/>rename, flush directory"]:::step
  sha["SHA-256 of a file,<br/>bytes, or text"]:::step

  repo --> proc
  repo --> files
  repo --> digest
  proc --> limit
  limit --> kill
  files --> read
  read --> write
  digest --> sha
```

</details>

## Guides and reference

Full documentation is published at
**[plurano.github.io/cistula](https://plurano.github.io/cistula/)**
([Markdown source in `docs/`](https://github.com/plurano/cistula/tree/main/docs)):

- [Guarantees](https://plurano.github.io/cistula/guarantees/) — required time
  limits, process-group signals, atomic and durable writes, `staged_path`
  checks, and strict JSON rules.
- [Limits](https://plurano.github.io/cistula/limits/) — Linux-only test
  coverage, session-escaping descendants, leftover temporary files when the
  calling process is killed, and the Python 3.11 floor.
- [Compared with other libraries](https://plurano.github.io/cistula/comparison/)
  — comparison against PyPI libraries for atomic writes, subprocesses, JSON
  reading, and digests.
- [Development](https://plurano.github.io/cistula/development/) — the
  `make verify-all` verification gate, reproducible packages, supported Python
  versions, and exception rules.
- [Decision records](https://github.com/plurano/cistula/tree/main/docs/adr) —
  architectural decision records.
- [CHANGELOG](https://github.com/plurano/cistula/blob/main/CHANGELOG.md) —
  release history (`0.1.0` is the first release; a version tag builds, signs,
  and attests release files and uploads packages to
  [PyPI](https://pypi.org/project/cistula/); planned work is tracked in
  [milestones](https://github.com/plurano/cistula/milestones)).

## Background and name

Cistula provides shared Python helpers for the Plurano framework family: one
tested implementation of small utilities that multiple repositories used to
repeat, usable standalone in any Python project on Linux.

Cistula (pronounced *KIS-tu-la*) is Latin for a small chest: the case that held
a craftsman's or a scribe's small tools. The word is the diminutive of *cista*,
from Greek *kiste*. The repository, the PyPI distribution, and the import
package all carry the name `cistula`.

## Contribute and support

Run the verification gate locally before submitting changes (CI runs the same
target):

```sh
make verify-all
```

Required tools and gate steps are listed on the
[Development](https://plurano.github.io/cistula/development/) page. See
[CONTRIBUTING.md](https://github.com/plurano/cistula/blob/main/CONTRIBUTING.md)
and [SECURITY.md](https://github.com/plurano/cistula/blob/main/SECURITY.md).

- **Issues and discussion**: open an issue on
  [GitHub Issues](https://github.com/plurano/cistula/issues) or join the
  community [Discord](https://discord.gg/xrNmh56vb7).
- **Security reports**: send a
  [private security advisory](https://github.com/plurano/cistula/security/advisories/new),
  as [SECURITY.md](https://github.com/plurano/cistula/blob/main/SECURITY.md)
  describes.
- **Sponsorship**: the maintainer's work on the Plurano libraries can be
  sponsored on [GitHub Sponsors](https://github.com/sponsors/lusoris),
  [Ko-fi](https://ko-fi.com/lusoris), or
  [Patreon](https://www.patreon.com/Lusoris), any amount; sponsors are thanked,
  and no support or priority is sold.

## Licence

Maintained by Lusoris and licensed under EUPL-1.2; see
[LICENSE](https://github.com/plurano/cistula/blob/main/LICENSE). The package
uses the Python standard library only; repository skill notices are in
[THIRD-PARTY-NOTICES.md](https://github.com/plurano/cistula/blob/main/THIRD-PARTY-NOTICES.md).

## Standards and governance

This repository follows the High-Integrity Systems Standards (HISS-21) and the
NASA/JPL Power of 10 rules; see
[AGENTS.md](https://github.com/plurano/cistula/blob/main/AGENTS.md) and
[CONTRIBUTING.md](https://github.com/plurano/cistula/blob/main/CONTRIBUTING.md).

[![Release](https://img.shields.io/github/v/release/plurano/cistula?style=for-the-badge&labelColor=111a35&color=3b82f6&label=release)](https://github.com/plurano/cistula/releases)
[![REUSE](https://img.shields.io/github/actions/workflow/status/plurano/cistula/reuse.yml?branch=main&event=push&style=for-the-badge&labelColor=111a35&label=REUSE)](https://github.com/plurano/cistula/actions/workflows/reuse.yml)
[![Documentation site](https://img.shields.io/github/actions/workflow/status/plurano/cistula/pages.yml?branch=main&event=push&style=for-the-badge&labelColor=111a35&label=Documentation%20site)](https://github.com/plurano/cistula/actions/workflows/pages.yml)
[![CodeQL](https://img.shields.io/github/actions/workflow/status/plurano/cistula/codeql.yml?branch=main&event=push&style=for-the-badge&logo=github&logoColor=white&labelColor=111a35&label=CodeQL)](https://github.com/plurano/cistula/actions/workflows/codeql.yml)
[![Codacy](https://img.shields.io/badge/Analysis-Codacy-8b5cf6?style=for-the-badge&logo=codacy&logoColor=white&labelColor=111a35)](https://app.codacy.com/gh/plurano/cistula/dashboard)
[![CodeRabbit](https://img.shields.io/badge/Reviews-CodeRabbit-8b5cf6?style=for-the-badge&logo=coderabbit&logoColor=white&labelColor=111a35)](https://coderabbit.ai)
[![HISS-21](https://img.shields.io/badge/Standards-HISS--21-06b6d4?style=for-the-badge&logo=nasa&labelColor=111a35)](https://github.com/plurano/cistula/blob/main/AGENTS.md)
[![Power of 10](https://img.shields.io/badge/NASA_JPL-Power_of_10-3b82f6?style=for-the-badge&logo=nasa&labelColor=111a35)](https://github.com/plurano/cistula/blob/main/CONTRIBUTING.md#modernized-nasa-jpl-power-of-10-rules)
[![Conventional Commits](https://img.shields.io/badge/Commits-Conventional-8b5cf6?style=for-the-badge&logo=conventionalcommits&logoColor=white&labelColor=111a35)](https://github.com/plurano/cistula/blob/main/CONTRIBUTING.md#commit-messages)
[![Licence](https://img.shields.io/badge/Licence-EUPL--1.2-3b82f6?style=for-the-badge&labelColor=111a35)](https://github.com/plurano/cistula/blob/main/LICENSE)
[![GitHub Sponsors](https://img.shields.io/badge/Sponsor-GitHub-8b5cf6?style=for-the-badge&logo=githubsponsors&logoColor=white&labelColor=111a35)](https://github.com/sponsors/lusoris)
[![Ko-fi](https://img.shields.io/badge/Support-Ko--fi-8b5cf6?style=for-the-badge&logo=kofi&logoColor=white&labelColor=111a35)](https://ko-fi.com/lusoris)
[![Discord](https://img.shields.io/badge/Discord-join-8b5cf6?style=for-the-badge&labelColor=111a35&logo=discord&logoColor=white)](https://discord.gg/xrNmh56vb7)

<!-- praetor:readme-governance:start -->
Praetor manages this repository's declared governance policy. This managed
block records adoption state; it is not a verification certificate.

**Verification**: `make verify-all` runs the repository's configured
verification cascade.

**HISS Audit**: `praetorctl audit` enforces policy, generated-surface
integrity, and the debt ratchet.

**Context Sync**: `praetorctl compile-context --verify` verifies every
generated agent context against `AGENTS.md`.

**Debt Baseline**: `.standards-baseline.json` anchors the debt ratchet at
0 recorded infractions; audit forbids growth.
<!-- praetor:readme-governance:end -->
