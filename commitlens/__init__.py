"""commitlens — commit message suggestions from diffs, pure heuristics."""

from .core import analyze, classify, guess_scope, parse_diff, subject

__version__ = "0.1.0"
__all__ = ["analyze", "classify", "guess_scope", "parse_diff", "subject", "__version__"]
