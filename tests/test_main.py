"""
Testy jednostkowe dla funkcji w main.py.
"""

import pytest
from unittest.mock import patch, Mock
import main
import config


class TestCreateElectionAlgorithm:
    """Testy dla funkcji create_election_algorithm."""
    
    @patch('config.ELECTION_ALGORITHM', 'BULLY')
    def test_create_bully_algorithm(self):
        """Test tworzenia algorytmu Bully."""
        algorithm = main.create_election_algorithm()
        from elections.bully import BullyElection
        assert isinstance(algorithm, BullyElection)
        assert algorithm.get_algorithm_name() == 'BULLY'
    
    @patch('config.ELECTION_ALGORITHM', 'RING')
    def test_create_ring_algorithm(self):
        """Test tworzenia algorytmu Ring."""
        algorithm = main.create_election_algorithm()
        from elections.ring import RingElection
        assert isinstance(algorithm, RingElection)
        assert algorithm.get_algorithm_name() == 'RING'
    
    @patch('config.ELECTION_ALGORITHM', 'UNKNOWN')
    def test_create_unknown_algorithm_raises_error(self):
        """Test: nieznany algorytm rzuca wyjątek."""
        with pytest.raises(ValueError, match="Nieznany algorytm elekcji"):
            main.create_election_algorithm()
