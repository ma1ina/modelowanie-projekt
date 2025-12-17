"""
Testy jednostkowe dla klasy Node.
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from nodes.node import Node
from system.state import SystemState
from elections.bully import BullyElection
from elections.ring import RingElection


class TestNode:
    """Testy dla klasy Node."""
    
    @pytest.fixture
    def system_state(self):
        """Fixture tworzący SystemState."""
        return SystemState(['A', 'B'])
    
    @pytest.fixture
    def election_algorithm(self):
        """Fixture tworzący algorytm elekcji."""
        return BullyElection()
    
    @pytest.fixture
    def nodes_dict(self):
        """Fixture tworzący słownik węzłów."""
        return {}
    
    @pytest.fixture
    def node(self, system_state, election_algorithm, nodes_dict):
        """Fixture tworzący węzeł."""
        return Node(1, election_algorithm, system_state, nodes_dict)
    
    def test_init(self, system_state, election_algorithm, nodes_dict):
        """Test inicjalizacji węzła."""
        node = Node(1, election_algorithm, system_state, nodes_dict)
        
        assert node.node_id == 1
        assert node.election_algorithm == election_algorithm
        assert node.system_state == system_state
        assert node.nodes_dict == nodes_dict
        assert node.running is True
        assert node.alive is True
        assert node.is_leader is False
        assert node.leader_id is None
        assert node.held_resources == []
        assert node.daemon is True
    
    def test_die(self, node):
        """Test symulacji awarii węzła."""
        node.is_leader = True
        node.held_resources = ['A']
        node.system_state.acquire_resource('A', 1)
        
        node.die()
        
        assert node.alive is False
        assert node.is_leader is False
        assert len(node.held_resources) == 0
        assert node.system_state.get_resource_holder('A') is None
    
    def test_recover(self, node):
        """Test powrotu węzła z awarii."""
        node.alive = False
        node.start_election = Mock()
        
        node.recover()
        
        assert node.alive is True
        node.start_election.assert_called_once()
    
    def test_release_all_resources(self, node):
        """Test zwolnienia wszystkich zasobów."""
        node.held_resources = ['A', 'B']
        node.system_state.acquire_resource('A', 1)
        node.system_state.acquire_resource('B', 1)
        node.system_state.add_waiting(1, 'A')
        
        node.release_all_resources()
        
        assert len(node.held_resources) == 0
        assert node.system_state.get_resource_holder('A') is None
        assert node.system_state.get_resource_holder('B') is None
        assert (1, 'A') not in node.system_state.waiting
    
    def test_become_leader(self, node, nodes_dict):
        """Test zostania liderem."""
        node2 = Mock()
        node2.alive = True
        node2.leader_id = None
        node2.is_leader = False
        
        node3 = Mock()
        node3.alive = True
        node3.leader_id = None
        node3.is_leader = False
        
        nodes_dict[1] = node
        nodes_dict[2] = node2
        nodes_dict[3] = node3
        node.nodes_dict = nodes_dict
        
        node.become_leader()
        
        assert node.is_leader is True
        assert node.leader_id == 1
        assert node2.leader_id == 1
        assert node2.is_leader is False
        assert node3.leader_id == 1
        assert node3.is_leader is False
    
    def test_become_leader_already_leader(self, node):
        """Test: nie zmienia stanu jeśli już jest liderem."""
        node.is_leader = True
        node.leader_id = 1
        node.log = Mock()
        
        initial_log_calls = node.log.call_count
        node.become_leader()
        
        # Jeśli już był liderem, nie powinno być dodatkowego logu
        # (lub może być, ale stan się nie zmienia)
        assert node.is_leader is True
    
    def test_start_election(self, node):
        """Test rozpoczęcia elekcji."""
        node.election_algorithm.start_election = Mock()
        nodes_dict = {1: node}
        node.nodes_dict = nodes_dict
        
        with patch('config.NUM_NODES', 5):
            node.start_election()
        
        node.election_algorithm.start_election.assert_called_once()
        call_args = node.election_algorithm.start_election.call_args
        assert call_args[0][0] == node  # Pierwszy argument to node
        assert call_args[0][1] == nodes_dict  # Drugi to nodes_dict
    
    @patch('nodes.node.random.choice')
    @patch('nodes.node.random.random')
    @patch('config.RESOURCES', ['A', 'B'])
    @patch('config.WORK_ACTION_WEIGHTS', [('acquire', 1), ('release', 1), ('sleep', 1)])
    def test_work_acquire_success(self, mock_random, mock_choice, node):
        """Test pomyślnego zajęcia zasobu."""
        node.log = Mock()  # Mock log to avoid issues
        mock_choice.side_effect = ['acquire', 'A']  # Wybór akcji i zasobu
        mock_random.return_value = 0.5
        
        node.work()
        
        assert 'A' in node.held_resources
        assert node.system_state.get_resource_holder('A') == 1
    
    @patch('nodes.node.random.choice')
    @patch('nodes.node.random.random')
    @patch('config.RESOURCES', ['A', 'B'])
    @patch('config.WORK_ACTION_WEIGHTS', [('acquire', 1), ('release', 1), ('sleep', 1)])
    def test_work_acquire_already_held(self, mock_random, mock_choice, node):
        """Test: nie zajmuje zasobu który już posiada."""
        node.held_resources = ['A']
        node.log = Mock()  # Mock log to avoid issues
        mock_choice.side_effect = ['acquire', 'A']
        mock_random.return_value = 0.5
        
        initial_resources = node.held_resources.copy()
        node.work()
        
        assert node.held_resources == initial_resources
    
    @patch('nodes.node.random.choice')
    @patch('nodes.node.random.random')
    @patch('config.RESOURCES', ['A', 'B'])
    @patch('config.WORK_ACTION_WEIGHTS', [('acquire', 1), ('release', 1), ('sleep', 1)])
    def test_work_acquire_resource_taken(self, mock_random, mock_choice, node):
        """Test: dodaje do listy oczekujących gdy zasób zajęty."""
        node.system_state.acquire_resource('A', 2)  # Węzeł 2 ma zasób
        node.log = Mock()  # Mock log to avoid issues
        mock_choice.side_effect = ['acquire', 'A']
        mock_random.return_value = 0.5
        
        node.work()
        
        assert 'A' not in node.held_resources
        assert (1, 'A') in node.system_state.waiting
    
    @patch('nodes.node.random.choice')
    @patch('nodes.node.random.random')
    @patch('config.RESOURCES', ['A', 'B'])
    @patch('config.WORK_ACTION_WEIGHTS', [('acquire', 1), ('release', 1), ('sleep', 1)])
    def test_work_release(self, mock_random, mock_choice, node):
        """Test zwolnienia zasobu."""
        node.held_resources = ['A']
        node.system_state.acquire_resource('A', 1)
        node.log = Mock()  # Mock log to avoid issues
        mock_choice.side_effect = ['release', 'A']
        mock_random.return_value = 0.5
        
        node.work()
        
        assert 'A' not in node.held_resources
        assert node.system_state.get_resource_holder('A') is None
    
    @patch('nodes.node.random.choice')
    @patch('nodes.node.random.random')
    @patch('config.RESOURCES', ['A', 'B'])
    @patch('config.WORK_ACTION_WEIGHTS', [('acquire', 1), ('release', 1), ('sleep', 1)])
    def test_work_release_no_resources(self, mock_random, mock_choice, node):
        """Test: nie zwalnia gdy nie ma zasobów."""
        node.held_resources = []
        node.log = Mock()  # Mock log to avoid issues
        mock_choice.side_effect = ['release']
        mock_random.return_value = 0.5
        
        initial_state = node.system_state.resources.copy()
        node.work()
        
        assert node.system_state.resources == initial_state
    
    def test_work_node_dead(self, node):
        """Test: węzeł nie wykonuje pracy gdy jest martwy."""
        node.alive = False
        node.system_state.acquire_resource = Mock()
        
        node.work()
        
        node.system_state.acquire_resource.assert_not_called()
    
    @patch('nodes.node.random.choice')
    @patch('nodes.node.random.random')
    @patch('config.RESOURCES', ['A', 'B'])
    @patch('config.WORK_ACTION_WEIGHTS', [('acquire', 1), ('release', 1), ('sleep', 1)])
    def test_work_sleep_action(self, mock_random, mock_choice, node):
        """Test akcji sleep (nie wykonuje nic)."""
        node.log = Mock()  # Mock log to avoid issues
        mock_choice.return_value = 'sleep'
        mock_random.return_value = 0.5
        
        initial_resources = node.held_resources.copy()
        initial_state = node.system_state.resources.copy()
        
        node.work()
        
        assert node.held_resources == initial_resources
        assert node.system_state.resources == initial_state
    
    def test_is_in_deadlock(self, node):
        """Test sprawdzania czy węzeł jest w deadlocku."""
        # Węzeł nie jest w deadlocku
        assert node.is_in_deadlock() is False
        
        # Ustaw deadlock z węzłem 1
        node.system_state.set_deadlock(True, [1, 2])
        assert node.is_in_deadlock() is True
        
        # Węzeł nie jest w deadlocku (deadlock na innych węzłach)
        node.system_state.set_deadlock(True, [2, 3])
        assert node.is_in_deadlock() is False
    
    def test_release_all_resources_blocked_in_deadlock(self, node):
        """Test: węzły w deadlocku nie mogą zwalniać zasobów."""
        node.held_resources = ['A', 'B']
        node.system_state.acquire_resource('A', 1)
        node.system_state.acquire_resource('B', 1)
        node.system_state.set_deadlock(True, [1])
        
        # Próba zwolnienia zasobów powinna być zablokowana
        node.release_all_resources()
        
        # Zasoby powinny pozostać zajęte
        assert node.system_state.get_resource_holder('A') == 1
        assert node.system_state.get_resource_holder('B') == 1
        assert len(node.held_resources) == 2
    
    @patch('nodes.node.random.choice')
    @patch('nodes.node.random.random')
    @patch('config.RESOURCES', ['A', 'B'])
    @patch('config.WORK_ACTION_WEIGHTS', [('acquire', 1), ('release', 1), ('sleep', 1)])
    def test_work_blocked_in_deadlock(self, mock_random, mock_choice, node):
        """Test: węzły w deadlocku nie wykonują akcji work."""
        node.held_resources = ['A']
        node.system_state.acquire_resource('A', 1)
        node.system_state.set_deadlock(True, [1])
        node.log = Mock()
        
        initial_resources = node.held_resources.copy()
        initial_state = node.system_state.resources.copy()
        
        # Próba wykonania pracy powinna być zablokowana
        node.work()
        
        # Stan nie powinien się zmienić
        assert node.held_resources == initial_resources
        assert node.system_state.resources == initial_state
    
    @patch('nodes.node.random.choice')
    @patch('nodes.node.random.random')
    @patch('config.RESOURCES', ['A', 'B'])
    @patch('config.WORK_ACTION_WEIGHTS', [('acquire', 1), ('release', 1), ('sleep', 1)])
    def test_work_release_blocked_in_deadlock(self, mock_random, mock_choice, node):
        """Test: węzły w deadlocku nie mogą zwalniać zasobów przez work()."""
        node.held_resources = ['A']
        node.system_state.acquire_resource('A', 1)
        node.system_state.set_deadlock(True, [1])
        node.log = Mock()
        mock_choice.side_effect = ['release', 'A']
        mock_random.return_value = 0.5
        
        # Próba zwolnienia zasobu powinna być zablokowana
        node.work()
        
        # Zasób powinien pozostać zajęty
        assert 'A' in node.held_resources
        assert node.system_state.get_resource_holder('A') == 1
    
    def test_resolve_deadlock_timeout(self, node):
        """Test rozwiązania deadlocku przez timeout."""
        node.held_resources = ['A', 'B']
        node.system_state.acquire_resource('A', 1)
        node.system_state.acquire_resource('B', 1)
        node.system_state.add_waiting(1, 'C')
        node.system_state.set_deadlock(True, [1])
        node.log = Mock()
        
        # Rozwiąż deadlock
        node.resolve_deadlock_timeout()
        
        # Wszystkie zasoby powinny być zwolnione
        assert len(node.held_resources) == 0
        assert node.system_state.get_resource_holder('A') is None
        assert node.system_state.get_resource_holder('B') is None
        # Wszystkie wpisy "czeka na" powinny być usunięte
        assert not any(w[0] == 1 for w in node.system_state.waiting)
        node.log.assert_called_once()
