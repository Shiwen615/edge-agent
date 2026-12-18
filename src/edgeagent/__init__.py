"""edgeagent: one LLM on dGPU, NPU and CPU of one Windows laptop."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("edgeagent")
except PackageNotFoundError:  # running from a source tree without installation
    __version__ = "0.0.0+unknown"

__all__ = ["__version__"]
