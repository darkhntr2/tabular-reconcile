"""Local, deterministic CSV reconciliation."""
from .core import ReconcileError, reconcile

__all__ = ["ReconcileError", "reconcile"]
__version__ = "0.1.0"
