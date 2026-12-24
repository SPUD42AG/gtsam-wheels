# spartronics-gtsam

Unofficial [GTSAM](https://gtsam.org/) 4.3.0 wheels for FRC robot code. This
project is not affiliated with or endorsed by the GTSAM authors, Georgia Tech
or any FRC organization. All credit for GTSAM goes to
[its authors](https://github.com/borglab/gtsam).

The official `gtsam` package has no wheels for Windows or Python 3.15, which
RobotPy 2027 uses. This package fills that gap for Python 3.15 on SystemCore
(Linux ARM64), Windows x64, macOS and Linux x64.

## Use it in a robot project

Add one line to `pyproject.toml`, then run `python -m robotpy sync`:

```toml
[tool.robotpy]
requires = ["spartronics-gtsam==4.3.0"]
```

In code, use `import gtsam` as usual. Do not install the official `gtsam`
package as well, because both provide the same module.

## Differences from the official package

- No Boost, so graphs and values cannot be serialized or pickled.
- No `gtsam_unstable`, example datasets, examples or tests.

## Source and licenses

The wheels are built from unmodified GTSAM source at commit
[`71a25ca`](https://github.com/borglab/gtsam/tree/71a25ca36c084cbad1f872e812d6d97fbadfdb05)
(tag 4.3.0) by the workflow in this repository. That source includes Eigen and
Spectra (MPL 2.0), METIS (Apache 2.0, with some LGPL 2.1 files), CCOLAMD (BSD),
Cephes (MIT) and pybind11 (BSD). METIS is a separate shared library, so it can
be replaced. Every license text is in `licenses/` and inside each wheel.

## Release

Push a tag such as `v4.3.0`. The workflow builds and tests every wheel, then
publishes them to PyPI. If only the packaging changes, use a version like
`4.3.0.post1`.
