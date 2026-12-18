"""Command-line entry point: `edgeagent bench|agent|sched|report --config ...` (subcommands TBD)."""

import argparse

from edgeagent import __version__


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level argument parser."""
    parser = argparse.ArgumentParser(
        prog="edgeagent",
        description="Benchmark and run an LLM agent on GPU, NPU and CPU.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    # Subcommands (bench, agent, sched, report) are registered here in later phases.
    parser.add_subparsers(dest="command", metavar="COMMAND")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the CLI and return a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
    return 0
