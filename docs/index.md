<!--
SPDX-FileCopyrightText: 2026 Lusoris <lusoris@proton.me>
SPDX-License-Identifier: EUPL-1.2
-->

# Cistula

Shared Python helpers of the Plurano framework family: one tested
implementation of the helpers that every repository used to repeat.

Cistula (pronounced KIS-tu-la) is Latin for a small chest: the case that held
a craftsman's or a scribe's small tools. The word is the diminutive of *cista*,
from Greek *kiste*. The repository, the distribution and the import package
all carry the name `cistula`.

- Uses the standard library only, and no function contacts a network.
- `run` has no default time limit and sends the whole process group `SIGTERM`
  when it expires, then `SIGKILL` while the child runs or its output pipes stay
  open.
- `read_json` refuses repeated keys and `NaN` / `Infinity`.
- The writers replace a file in one step and are durable by default.
- The same commit builds the same package bytes on every host and every
  supported interpreter.
- Every public function has positive, negative and boundary tests, with 100 %
  branch coverage required.

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'fontFamily': 'ui-sans-serif, Segoe UI, Helvetica, Arial, sans-serif', 'fontSize': '15px', 'primaryColor': '#111a35', 'primaryTextColor': '#e2e8f0', 'primaryBorderColor': '#3b82f6', 'lineColor': '#3b82f6', 'edgeLabelBackground': '#111a35', 'tertiaryColor': '#0b1020'}}}%%
flowchart TD
  classDef input fill:#0b1020,stroke:#06b6d4,stroke-width:2px,color:#e2e8f0
  classDef step fill:#111a35,stroke:#3b82f6,stroke-width:2px,color:#e2e8f0
  classDef decide fill:#111a35,stroke:#8b5cf6,stroke-width:2px,color:#e2e8f0

  repo["Plurano repository"]:::input
  proc["process"]:::step
  files["files"]:::step
  digest["digest"]:::step
  limit["Run under a stated<br/>time limit"]:::decide
  kill["On expiry: SIGTERM to group,<br/>SIGKILL while child runs"]:::step
  read["Read: refuse repeated<br/>keys and NaN"]:::step
  write["Write: temporary file, flush,<br/>rename, flush directory"]:::step
  sha["SHA-256 of a file,<br/>bytes or text"]:::step

  repo --> proc
  repo --> files
  repo --> digest
  proc --> limit
  limit --> kill
  files --> read
  read --> write
  digest --> sha
```

| Module | What it does |
| --- | --- |
| `process` | `run` starts a command under a time limit the caller must state. `child_env` builds the environment for such a child. |
| `files` | `read_json` and `loads_json` refuse a repeated key and a number JSON does not have. `write_bytes_atomic`, `write_text_atomic` and `write_json` replace a file in one step. `open_bytes_atomic`, `open_text_atomic` and `staged_path` do that for content written in a `with` block. Files that can be made again (caches, per-item results) take `durable=False`; everything else keeps the default, which costs milliseconds per file (see [Guarantees](guarantees.md)). |
| `digest` | `sha256_file`, `sha256_bytes` and `sha256_text`. |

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

## Pages

- [Guarantees](guarantees.md)
- [Limits](limits.md)
- [Compared with other libraries](comparison.md)
- [Development](development.md)
- [Architectural Decision Records](adr/README.md)

Install steps are in the
[repository README](https://github.com/plurano/cistula#get-started).
