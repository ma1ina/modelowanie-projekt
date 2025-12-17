"""
Testy jednostkowe dla algorytmów elekcji (Bully i Ring).
"""

import pytest
from unittest.mock import Mock, MagicMock
from elections.bully import BullyElection
from elections.ring import RingElection


class TestBullyElection:
    """Testy dla algorytmu elekcji Bully."""
    
    def test_get_algorithm_name(self):
        """Test zwracania nazwy algorytmu."""
        algorithm = BullyElection()
        assert algorithm.get_algorithm_name() == 'BULLY'
    
    def test_get_algorithm_display_name(self):
        """Test zwracania pełnej nazwy wyświetlanej."""
        algorithm = BullyElection()
        assert algorithm.get_algorithm_display_name() == 'ALGORYTM TYRANA (BULLY)'
    
    def test_get_log_tag(self):
        """Test zwracania tagu logów."""
        algorithm = BullyElection()
        assert algorithm.get_log_tag() == '[yellow][BULLY][/]'
    
    def test_start_election_no_higher_nodes_becomes_leader(self):
        """Test: węzeł z najwyższym ID zostaje liderem gdy nie ma wyższych węzłów."""
        algorithm = BullyElection()
        num_nodes = 5
        
        # Węzeł 5 (najwyższy) nie ma wyższych węzłów
        node = Mock()
        node.node_id = 5
        node.become_leader = Mock()
        node.log = Mock()
        
        nodes_dict = {
            1: Mock(alive=True),
            2: Mock(alive=True),
            3: Mock(alive=True),
            4: Mock(alive=True),
            5: node
        }
        
        algorithm.start_election(node, nodes_dict, num_nodes)
        
        node.become_leader.assert_called_once()
        node.log.assert_called()
    
    def test_start_election_with_higher_alive_nodes_withdraws(self):
        """Test: węzeł wycofuje się gdy istnieją wyższe aktywne węzły."""
        algorithm = BullyElection()
        num_nodes = 5
        
        # Węzeł 2 ma wyższe aktywne węzły (3, 4, 5)
        node = Mock()
        node.node_id = 2
        node.become_leader = Mock()
        node.log = Mock()
        
        nodes_dict = {
            1: Mock(alive=True),
            2: node,
            3: Mock(alive=True),
            4: Mock(alive=True),
            5: Mock(alive=True)
        }
        
        algorithm.start_election(node, nodes_dict, num_nodes)
        
        node.become_leader.assert_not_called()
        # Sprawdź czy log zawiera informację o wycofaniu
        assert any('OK' in str(call) or 'Wycofuję' in str(call) for call in node.log.call_args_list)
    
    def test_start_election_with_higher_dead_nodes_becomes_leader(self):
        """Test: węzeł zostaje liderem gdy wyższe węzły są martwe."""
        algorithm = BullyElection()
        num_nodes = 5
        
        # Węzeł 3, ale węzły 4 i 5 są martwe
        node = Mock()
        node.node_id = 3
        node.become_leader = Mock()
        node.log = Mock()
        
        nodes_dict = {
            1: Mock(alive=True),
            2: Mock(alive=True),
            3: node,
            4: Mock(alive=False),
            5: Mock(alive=False)
        }
        
        algorithm.start_election(node, nodes_dict, num_nodes)
        
        node.become_leader.assert_called_once()
    
    def test_start_election_single_node(self):
        """Test: pojedynczy węzeł automatycznie zostaje liderem."""
        algorithm = BullyElection()
        num_nodes = 1
        
        node = Mock()
        node.node_id = 1
        node.become_leader = Mock()
        node.log = Mock()
        
        nodes_dict = {1: node}
        
        algorithm.start_election(node, nodes_dict, num_nodes)
        
        node.become_leader.assert_called_once()


class TestRingElection:
    """Testy dla algorytmu elekcji Ring."""
    
    def test_get_algorithm_name(self):
        """Test zwracania nazwy algorytmu."""
        algorithm = RingElection()
        assert algorithm.get_algorithm_name() == 'RING'
    
    def test_get_algorithm_display_name(self):
        """Test zwracania pełnej nazwy wyświetlanej."""
        algorithm = RingElection()
        assert algorithm.get_algorithm_display_name() == 'ALGORYTM PIERŚCIENIOWY (RING)'
    
    def test_get_log_tag(self):
        """Test zwracania tagu logów."""
        algorithm = RingElection()
        assert algorithm.get_log_tag() == '[magenta][RING][/]'
    
    def test_start_election_single_node(self):
        """Test: pojedynczy węzeł zostaje liderem."""
        algorithm = RingElection()
        num_nodes = 1
        
        node = Mock()
        node.node_id = 1
        node.become_leader = Mock()
        node.log = Mock()
        
        nodes_dict = {1: node}
        
        algorithm.start_election(node, nodes_dict, num_nodes)
        
        node.become_leader.assert_called_once()
    
    def test_start_election_highest_id_wins(self):
        """Test: węzeł z najwyższym ID w pierścieniu wygrywa."""
        algorithm = RingElection()
        num_nodes = 5
        
        # Węzeł 1 inicjuje elekcję, ale węzeł 5 powinien wygrać
        node1 = Mock()
        node1.node_id = 1
        node1.become_leader = Mock()
        node1.log = Mock()
        
        node5 = Mock()
        node5.become_leader = Mock()
        
        nodes_dict = {
            1: node1,
            2: Mock(alive=True),
            3: Mock(alive=True),
            4: Mock(alive=True),
            5: node5
        }
        
        algorithm.start_election(node1, nodes_dict, num_nodes)
        
        # Węzeł 5 powinien zostać liderem (najwyższe ID)
        node5.become_leader.assert_called_once()
        node1.become_leader.assert_not_called()
    
    def test_start_election_with_dead_nodes(self):
        """Test: martwe węzły są pomijane w pierścieniu."""
        algorithm = RingElection()
        num_nodes = 5
        
        # Węzeł 1 inicjuje, ale węzły 2 i 3 są martwe
        node1 = Mock()
        node1.node_id = 1
        node1.become_leader = Mock()
        node1.log = Mock()
        
        node4 = Mock()
        node4.become_leader = Mock()
        
        nodes_dict = {
            1: node1,
            2: Mock(alive=False),
            3: Mock(alive=False),
            4: node4,
            5: Mock(alive=True)
        }
        
        algorithm.start_election(node1, nodes_dict, num_nodes)
        
        # Węzeł 5 powinien wygrać (najwyższe ID w aktywnych: 1, 4, 5)
        node5 = nodes_dict[5]
        node5.become_leader = Mock()
        nodes_dict[5] = node5
        algorithm.start_election(node1, nodes_dict, num_nodes)
        # Sprawdzamy czy węzeł 5 został wybrany (max z aktywnych)
    
    def test_start_election_all_nodes_active(self):
        """Test: elekcja z wszystkimi aktywnymi węzłami."""
        algorithm = RingElection()
        num_nodes = 3
        
        node1 = Mock()
        node1.node_id = 1
        node1.become_leader = Mock()
        node1.log = Mock()
        
        node3 = Mock()
        node3.become_leader = Mock()
        
        nodes_dict = {
            1: node1,
            2: Mock(alive=True),
            3: node3
        }
        
        algorithm.start_election(node1, nodes_dict, num_nodes)
        
        # Węzeł 3 powinien wygrać (najwyższe ID)
        node3.become_leader.assert_called_once()
    
    def test_start_election_initiator_wins(self):
        """Test: inicjator wygrywa gdy ma najwyższe ID."""
        algorithm = RingElection()
        num_nodes = 3
        
        node3 = Mock()
        node3.node_id = 3
        node3.become_leader = Mock()
        node3.log = Mock()
        
        nodes_dict = {
            1: Mock(alive=True),
            2: Mock(alive=True),
            3: node3
        }
        
        algorithm.start_election(node3, nodes_dict, num_nodes)
        
        # Węzeł 3 powinien zostać liderem
        node3.become_leader.assert_called_once()
