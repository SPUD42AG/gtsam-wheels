"""Checks that an installed wheel imports and can solve real problems."""

import platform
import sys

import numpy as np

import gtsam
from gtsam.symbol_shorthand import X

print(f"Python {sys.version.split()[0]}, {platform.system()} {platform.machine()}")

STEPS = 40
STEP = gtsam.Pose2(1.0, 0.0, 2 * np.pi / STEPS)
NOISE = gtsam.noiseModel.Diagonal.Sigmas(np.array([0.05, 0.05, 0.02]))


def expected(count):
    pose = gtsam.Pose2()
    for _ in range(count):
        pose = pose.compose(STEP)
    return pose


def close(a, b):
    assert a.equals(b, 1e-3), f"{a} != {b}"


# Batch solve from a poor initial guess, with a loop closure.
rng = np.random.default_rng(4915)
graph = gtsam.NonlinearFactorGraph()
guess = gtsam.Values()
graph.add(gtsam.PriorFactorPose2(X(0), gtsam.Pose2(), NOISE))
for i in range(STEPS):
    guess.insert(X(i), expected(i).retract(rng.normal(0, 0.1, 3)))
    if i:
        graph.add(gtsam.BetweenFactorPose2(X(i - 1), X(i), STEP, NOISE))
graph.add(gtsam.BetweenFactorPose2(X(STEPS - 1), X(0), STEP, NOISE))
result = gtsam.LevenbergMarquardtOptimizer(graph, guess).optimize()
close(result.atPose2(X(STEPS - 1)), expected(STEPS - 1))
print("Levenberg-Marquardt: ok")

# Incremental solve, the way a robot would use it.
isam = gtsam.ISAM2()
for i in range(STEPS):
    new = gtsam.NonlinearFactorGraph()
    values = gtsam.Values()
    if i == 0:
        new.add(gtsam.PriorFactorPose2(X(0), gtsam.Pose2(), NOISE))
        values.insert(X(0), gtsam.Pose2())
    else:
        new.add(gtsam.BetweenFactorPose2(X(i - 1), X(i), STEP, NOISE))
        values.insert(X(i), isam.calculateEstimate().atPose2(X(i - 1)).compose(STEP))
    isam.update(new, values)
close(isam.calculateEstimate().atPose2(X(STEPS - 1)), expected(STEPS - 1))
assert isam.marginalCovariance(X(STEPS - 1)).shape == (3, 3)
print("iSAM2: ok")


# A factor written in Python, which calls back from C++ into Python.
def pull_to_five(this, values, jacobians):
    if jacobians is not None:
        jacobians[0] = np.eye(1)
    return np.array([values.atVector(this.keys()[0])[0] - 5.0])


custom = gtsam.NonlinearFactorGraph()
custom.add(gtsam.CustomFactor(gtsam.noiseModel.Unit.Create(1), [X(0)], pull_to_five))
start = gtsam.Values()
start.insert(X(0), np.array([0.0]))
solved = gtsam.LevenbergMarquardtOptimizer(custom, start).optimize()
assert abs(solved.atVector(X(0))[0] - 5.0) < 1e-6
print("Custom Python factor: ok")

# Python exceptions must survive the trip through C++.
try:
    gtsam.Values().atPose2(X(0))
except RuntimeError:
    print("Error handling: ok")
else:
    raise AssertionError("expected a RuntimeError")
