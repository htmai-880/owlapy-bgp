"""Utility helpers for starting the Java JVM with the owlapy-bgp classpath."""

from importlib import resources

from owlapy.static_funcs import startJVM


def jar_paths():
    """Return the jar files and/or directories owlapy should put on the classpath."""
    return [str(resources.files("owlapy_bgp") / "extra_jar_dependencies")]
