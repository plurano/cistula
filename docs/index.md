<!--
SPDX-FileCopyrightText: 2026 Lusoris <lusoris@proton.me>
SPDX-License-Identifier: EUPL-1.2
-->

# Cistula

Run commands with a timeout, reject ambiguous JSON and replace files
atomically. Cistula uses only the
[Python standard library](https://github.com/plurano/cistula/blob/main/pyproject.toml).

[Package on PyPI](https://pypi.org/project/cistula/) ·
[Release files](https://github.com/plurano/cistula/releases/latest) ·
[Platform limits](limits.md)

<picture>
  <source media="(max-width: 600px)" srcset="assets/readme-phone.png">
  <img src="assets/readme.png" width="100%" alt="A wooden toolbox with a brass latch">
</picture>

## Install

On Linux with Python 3.11 or newer, run this in a virtual environment.

```sh
python -m pip install cistula
```

## Catch a duplicate setting

A configuration file lists two ports. Which one should the server use?
By default, Cistula rejects the document so you can fix it before startup.

```python
from cistula import DuplicateKeyError, loads_json

try:
    loads_json('{"port": 8000, "port": 9000}')
except DuplicateKeyError:
    print("Duplicate port setting")
```

The example prints `Duplicate port setting`. Use `read_json` for the same
check on a file. See [Guarantees](guarantees.md) for how Cistula handles
timeouts and interrupted writes.

## Choose a helper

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

### JSON Lines

This example requires Cistula 0.2.0 or later. Check your installed version
with `python -m pip show cistula`. Version 0.1.0 supports the duplicate-key
example above, but has no JSON Lines helpers.
This example replaces `jobs.jsonl` atomically and reads the two jobs back.

```python
from cistula import read_json_lines, write_json_lines

jobs = [{"job": 1}, {"job": 2}]
write_json_lines("jobs.jsonl", jobs)
assert read_json_lines("jobs.jsonl") == jobs
```

Use `loads_json_lines` for text already in memory. Both readers skip blank
lines and raise `JsonLineError` with the line number of the first invalid row.

## Further reading

- [Guarantees](guarantees.md)
- [Limits](limits.md)
- [Compared with other libraries](comparison.md)
- [Development](development.md)
- [Architectural Decision Records](adr/README.md)

## The name

Cistula (pronounced KIS-tu-la) is Latin for a small chest: the case that held
a craftsman's or a scribe's small tools. The word is the diminutive of *cista*,
from Greek *kiste*. The repository, the distribution and the import package
all carry the name `cistula`.
