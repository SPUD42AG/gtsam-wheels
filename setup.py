"""Builds unmodified GTSAM with CMake and packages its Python module."""

import os
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

from setuptools import Extension, setup
from setuptools.command.build_ext import build_ext


GTSAM_TAG = "4.3.0"
GTSAM_COMMIT = "71a25ca36c084cbad1f872e812d6d97fbadfdb05"

ROOT = Path(__file__).resolve().parent

# Example data, tests and C++ glue (about 60 MB)
EXCLUDED = shutil.ignore_patterns(
    "Data",
    "examples",
    "tests",
    "notebooks",
    "preamble",
    "specializations",
    "__pycache__",
    "*.tpl",
    "*.md",
    "gtsam_py.pyd",
    "*.lib",
    "*.exp",
    "*.pdb",
)


def fetch_gtsam() -> Path:
    override = os.environ.get("GTSAM_SOURCE_DIR")
    if override:
        return Path(override).resolve()

    source = ROOT / "build" / "gtsam-src"
    if not source.exists():
        subprocess.check_call(
            [
                "git",
                "-c",
                "advice.detachedHead=false",
                "clone",
                "--depth",
                "1",
                "--branch",
                GTSAM_TAG,
                "https://github.com/borglab/gtsam.git",
                str(source),
            ]
        )
    commit = subprocess.check_output(
        ["git", "-c", f"safe.directory={source.as_posix()}", "rev-parse", "HEAD"],
        cwd=source,
        text=True,
    ).strip()
    if commit != GTSAM_COMMIT:
        raise RuntimeError(f"GTSAM {GTSAM_TAG} is {commit}, expected {GTSAM_COMMIT}")
    return source


class BuildGtsam(build_ext):
    def build_extension(self, ext):
        source = fetch_gtsam()
        build = (
            ROOT / "build" / f"cmake-{self.plat_name}-{sys.implementation.cache_tag}"
        )
        python = Path(sys.executable).as_posix()
        prefix = Path(sys.prefix).as_posix()

        args = [
            "-G",
            "Ninja",
            "-DCMAKE_BUILD_TYPE=Release",
            "-DBUILD_SHARED_LIBS=ON",
            "-DGTSAM_BUILD_PYTHON=ON",
            f"-DGTSAM_PYTHON_VERSION={'.'.join(map(str, sys.version_info[:3]))}",
            f"-DPYTHON_EXECUTABLE={python}",
            f"-DPython_ROOT_DIR={prefix}",
            f"-DPython3_ROOT_DIR={prefix}",
            # The build environment is a virtual environment, which has no headers
            f"-DPython_INCLUDE_DIR={Path(sysconfig.get_path('include')).as_posix()}",
            "-DPython_FIND_STRATEGY=LOCATION",
            "-DPython_FIND_REGISTRY=NEVER",
            "-DGTSAM_BUILD_TESTS=OFF",
            "-DGTSAM_BUILD_EXAMPLES_ALWAYS=OFF",
            "-DGTSAM_BUILD_UNSTABLE=OFF",
            "-DGTSAM_UNSTABLE_BUILD_PYTHON=OFF",
            "-DGTSAM_BUILD_WITH_MARCH_NATIVE=OFF",
            "-DGTSAM_BUILD_WITH_PRECOMPILED_HEADERS=OFF",
            "-DGTSAM_WITH_TBB=OFF",
            "-DGTSAM_USE_QUATERNIONS=OFF",
            "-DGTSAM_SLOW_BUT_CORRECT_BETWEENFACTOR=ON",
            "-DGTSAM_ALLOW_DEPRECATED_SINCE_V43=OFF",
            "-DGTSAM_USE_BOOST_FEATURES=OFF",
            "-DGTSAM_ENABLE_BOOST_SERIALIZATION=OFF",
        ]
        if sys.platform == "win32":
            library = Path(
                sys.base_prefix, "libs", "python{}{}.lib".format(*sys.version_info)
            )
            args.append(f"-DPython_LIBRARY={library.as_posix()}")
        elif sys.platform == "linux":
            # manylinux has no libpython
            args.append("-DPYBIND11_FINDPYTHON=OFF")
        archs = [
            a
            for a in ("arm64", "x86_64")
            if f"-arch {a}" in os.environ.get("ARCHFLAGS", "")
        ]
        if archs:
            args.append(f"-DCMAKE_OSX_ARCHITECTURES={';'.join(archs)}")

        # Extra CMake options for local experiments.
        args += os.environ.get("GTSAM_CMAKE_ARGS", "").split()

        env = os.environ.copy()
        env["PATH"] = os.path.dirname(sys.executable) + os.pathsep + env["PATH"]

        # Temporary build environments move, so cacheded Ninja paths hopefully goe stale
        args.append(
            f"-DCMAKE_MAKE_PROGRAM={Path(shutil.which('ninja', path=env['PATH'])).as_posix()}"
        )

        def run(*command):
            subprocess.check_call(["cmake", *map(str, command)], env=env)

        run("-S", source, "-B", build, *args)
        run("--build", build, "--target", "gtsam", "--parallel", os.cpu_count() or 2)
        run(
            "--build",
            build,
            "--target",
            "gtsam_py",
            "--parallel",
            os.environ.get("GTSAM_BINDING_JOBS", "1"),
        )
        run("--build", build, "--target", "python-stubs", "--parallel", 1)

        target = Path(self.get_ext_fullpath(ext.name)).resolve().parent
        shutil.rmtree(target, ignore_errors=True)
        shutil.copytree(build / "python" / "gtsam", target, ignore=EXCLUDED)


setup(
    packages=[],
    ext_modules=[Extension("gtsam.gtsam", sources=[])],
    cmdclass={"build_ext": BuildGtsam},
)
