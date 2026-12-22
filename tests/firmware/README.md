# Cross-compiled probes

`cross_probe.cpp` holds a `Session` in static storage so the profile's
reassembly buffer and TX queue contribute to the footprint. Build it in both
cross trees with `python3 dev.py build --tree cross-m33` and
`python3 dev.py build --tree cross-m0plus`. The `footprint` gate reports the
static RAM and flash of each image against `repo_tools/footprint.toml`.
Measurements and their conditions belong in run records
([EN-06.7](../../infra/standard/engineering/06-release-and-versioning.md)).

For the large profile, use
`HOUSE_MATRIX_PROFILE=large python3 dev.py build --tree cross-m33`.

`allocating_fixture.cpp` checks that the `heap` gate detects heap allocation:
the gate must refuse its objects.
