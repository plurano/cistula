<!--
SPDX-FileCopyrightText: 2026 Lusoris <lusoris@proton.me>
SPDX-License-Identifier: EUPL-1.2
-->

# Limits

- Tested on Linux only: CI runs Ubuntu 24.04
  ([ci.yml](https://github.com/plurano/cistula/blob/main/.github/workflows/ci.yml)). The code uses POSIX interfaces only,
  but no test runs on macOS or a BSD, and the guarantees can differ there. On
  macOS, for one, `fsync` hands the data to the drive without asking the drive
  to store it; that takes `F_FULLFSYNC`
  ([fsync(2)](https://developer.apple.com/library/archive/documentation/System/Conceptual/ManPages_iPhoneOS/man2/fsync.2.html)),
  which the writers do not call. Process groups do not exist on Windows; `run`
  raises `NotImplementedError` there instead of running without the guarantee.
- A descendant that moves itself into another session leaves the group and
  outlives the kill. `run` allows `timeout + kill_after` plus one second to
  collect output. The final `child.wait()` in `_release` has no timeout, so a
  child stuck in uninterruptible kernel sleep after `SIGKILL` delays return.
- When a timed-out child exits on `SIGTERM` and no process holds its output
  pipes open, `run` can return before the grace period ends. A group member
  that ignores `SIGTERM` and writes its output elsewhere can keep running.
  See [issue 82](https://github.com/plurano/cistula/issues/82).
- When the whole process is killed between write and replace, or inside a
  block, the old file is whole, but the temporary file
  `.<name>.<16 hex digits>.tmp` stays in the directory. The temporary file of
  `staged_path` has the suffix of the target after `.tmp`.
- Close the output file before leaving `staged_path`. If the writer still
  holds data in a buffer, readers can see a
  [partial file](https://github.com/plurano/cistula/blob/d7ba16ce90e8fc82619ed25c5bc799372d3876b6/tests/test_files.py#L1955-L1970)
  even when the file is nonempty.
- Python 3.11 or newer.
