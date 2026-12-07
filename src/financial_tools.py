"""Compatibility import for the shared Copilot financial registry."""

from copilot.registry import REGISTRY, run_financial_tool

TOOLS = {name: tool.purpose for name, tool in REGISTRY.items()}
