"""Moduł algorytmów elekcji."""

from .base import ElectionInterface
from .bully import BullyElection
from .ring import RingElection

__all__ = ['ElectionInterface', 'BullyElection', 'RingElection']
