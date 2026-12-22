# pico-sh2

[![CI](https://github.com/jamesfxley/pico-sh2/actions/workflows/ci.yml/badge.svg)](https://github.com/jamesfxley/pico-sh2/actions/workflows/ci.yml)

`pico-sh2` implements the SH-2 sensor protocol and SHTP transport in C++20 for
CEVA/Hillcrest BNO08x IMUs (BNO085/BNO086).

The library has no Pico SDK or operating-system dependency. It reaches hardware
through `IHalTransport`, which can connect it to a host fake or an I2C/SPI
driver.
Porting requires a transport implementation and a build.

The repository is a standalone House repository. Development and validation
target the Pico 2 (RP2350) through
[pico-bno085](https://github.com/jamesfxley/pico-bno085). That driver supplies
RP2350 I2C/SPI transports, pins, reset and interrupt handling. The library
itself is built for a host and for Cortex-M33 and Cortex-M0+ cross builds with
`arm-none-eabi-gcc`.

## Quick start

```cmake
include(FetchContent)
FetchContent_Declare(pico_sh2
    GIT_REPOSITORY https://github.com/jamesfxley/pico-sh2.git
    GIT_TAG v0.2.0)  # pin the release you build against
FetchContent_MakeAvailable(pico_sh2)

target_link_libraries(app PRIVATE pico_sh2::core)
```

<!-- example: readme_include -->
```cpp
#include <pico_sh2/pico_sh2.hpp>
```

Public symbols use `namespace pico_sh2` and headers under `pico_sh2/`.
The dependency [emb-util](https://github.com/jamesfxley/emb-util) supplies
`Result`, `Callback`, byte accessors and the outbound ring. Its `emb_util::`
types appear in this library's signatures.

## Layout

[docs/orientation.md](docs/orientation.md) maps the source modules.
[docs/README.md](docs/README.md) lists the CEVA manuals cited by document
number.

## Building & tests

The development container holds every native tool that the gates need,
including `arm-none-eabi-gcc`. `.devcontainer/devcontainer.json` builds it from
`.devcontainer/Dockerfile`, so open the repository in its dev container to use
it, and run `python3 dev.py toolchain install --profile tests` once to prepare
the Python tools. The `infra/` git submodule
([House](https://github.com/jamesfxley/house)) carries the gates, the CMake
helpers and the pinned guides. Clone with `git clone --recurse-submodules`, or
run `git submodule update --init --recursive` after a plain clone.

```sh
python3 dev.py check          # every gate; a change is done when this is green
python3 dev.py build          # clean build and test of every enabled tree
python3 dev.py format --check # clang-format at the pinned major version
python3 dev.py lint           # clang-tidy over the compile database
```

`tests/firmware/` compiles and links a probe for Cortex-M33 and Cortex-M0+
without an SDK. The `footprint` gate holds each linked probe to 8 KiB of static
RAM and 48 KiB of flash, and the `heap` gate holds the library's cross-compiled
objects free of allocation symbols. No test runs on a target, so none compares
the session bindings there ([FW-6](docs/future-work.md)). Cross-compiling the
library, with `arm-none-eabi-gcc` on `PATH`:

```sh
python3 dev.py build --tree cross-m33
python3 dev.py build --tree cross-m0plus
```

Sizing, sanitiser and fuzz configurations are listed in the
[orientation guide](docs/orientation.md#commands). Consumers can fetch the
source with `FetchContent`.
The public aggregate target is `pico_sh2::core`; supported module targets are
listed in the orientation guide. The library has no firmware or networking
configuration of its own.

## What it does

- SHTP framing, per-channel sequence tracking, continuation reassembly and
  channel-0 advertisement parsing, including report lengths.
- Non-blocking SH-2 startup, Set/Get Feature configuration, command correlation,
  Flash Record System (FRS) reads and writes, force-flush and batched timestamp
  reconstruction.
- Typed report decoding for inertial sensors, rotation vectors, raw sensors and
  tap, step and stability reports. New reports extend the decoder table.

Buffers have fixed compile-time capacities. Capacity failures return errors or
increment drop counters; the library allocates nothing after startup.

## Documentation

- [Documentation index](docs/README.md): document routing and protocol manuals.
- [Orientation](docs/orientation.md): modules, builds and local invariants.
- [Contributing](CONTRIBUTING.md): change and verification process.
- [Technical specification](docs/technical-specification.md): requirements and
  pass criteria.
- [Architecture](docs/architecture.md): engines, service model and storage.
- [Usage guide](docs/usage-guide.md): sessions, sensors, events and diagnostics.
- [Standing deviations](docs/deviations.md): approved suppressions and review
  dates.
- [Releases](https://github.com/jamesfxley/pico-sh2/releases): changes and
  migration notes.

## Releases

Versioning follows
[EN-06.1](infra/standard/engineering/06-release-and-versioning.md).
Each [release](https://github.com/jamesfxley/pico-sh2/releases) records changes
and migration instructions under
[EN-06.3](infra/standard/engineering/06-release-and-versioning.md).

## AI-assisted development

This project uses AI assistance. Humans direct design, review and acceptance;
AI agents write and refactor code against the engineering standard. Changes
pass the repository's build, test, format, lint and deviation gates before
merge.

The terms and warranty disclaimer in [LICENSE](LICENSE) apply unchanged.

## Development configuration

`house.toml` selects the pinned House platform in `infra/`, the package modes,
the two cross trees, the footprint and heap gates, the CI jobs and the list of
synced files. Product dependency pins live in `CMakeLists.txt`. `AGENTS.md`
routes agent instructions.

`python3 dev.py sync` writes the root tool files, the CI workflow,
`.devcontainer/devcontainer.json` and `cmake/house_bootstrap.cmake`, which
selects one House context for CMake builds: a parent build's, else `infra/`,
else one fetch of the pinned release. `.devcontainer/seccomp.json` is Docker
Engine 29.8.2's default seccomp profile plus one rule that allows
`personality(ADDR_NO_RANDOMIZE)`. ThreadSanitizer re-executes itself with that
flag, and Docker's default profile refuses it, so the development container
runs with this profile. It is not generated; taking a newer engine's default
means adding the same rule to it. This repository owns `repo_tools/`, which
holds its House extensions. Test-specific analyser overlays are registered in
[docs/deviations.md](docs/deviations.md).
