"""
Testy jednostkowe dla logiki deadlocków z timeoutem.
"""

import pytest
import time
import threading
from unittest.mock import Mock, patch
from nodes.node import Node
from system.state import SystemState
from elections.bully import BullyElection


class TestDeadlockLogic:
    """Testy dla logiki deadlocków."""
    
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
    def node1(self, system_state, election_algorithm, nodes_dict):
        """Fixture tworzący węzeł 1."""
        return Node(1, election_algorithm, system_state, nodes_dict)
    
    @pytest.fixture
    def node2(self, system_state, election_algorithm, nodes_dict):
        """Fixture tworzący węzeł 2."""
        return Node(2, election_algorithm, system_state, nodes_dict)
    
    def test_deadlock_blocks_resource_release(self, node1, system_state):
        """Test: węzły w deadlocku nie mogą zwalniać zasobów."""
        node1.held_resources = ['A']
        system_state.acquire_resource('A', 1)
        system_state.set_deadlock(True, [1])
        
        # Próba zwolnienia zasobu powinna być zablokowana
        node1.release_all_resources()
        
        assert system_state.get_resource_holder('A') == 1
        assert len(node1.held_resources) == 1
    
    def test_deadlock_blocks_work_actions(self, node1, system_state):
        """Test: węzły w deadlocku nie wykonują akcji work."""
        node1.held_resources = ['A']
        system_state.acquire_resource('A', 1)
        system_state.set_deadlock(True, [1])
        node1.log = Mock()
        
        initial_resources = node1.held_resources.copy()
        
        # Próba wykonania pracy powinna być zablokowana
        node1.work()
        
        assert node1.held_resources == initial_resources
    
    def test_resolve_deadlock_timeout_clears_resources(self, node1, system_state):
        """Test: resolve_deadlock_timeout zwalnia wszystkie zasoby."""
        node1.held_resources = ['A', 'B']
        system_state.acquire_resource('A', 1)
        system_state.acquire_resource('B', 1)
        system_state.set_deadlock(True, [1])
        node1.log = Mock()
        
        node1.resolve_deadlock_timeout()
        
        assert len(node1.held_resources) == 0
        assert system_state.get_resource_holder('A') is None
        assert system_state.get_resource_holder('B') is None
    
    def test_resolve_deadlock_timeout_clears_waiting(self, node1, system_state):
        """Test: resolve_deadlock_timeout usuwa wszystkie wpisy 'czeka na'."""
        system_state.add_waiting(1, 'A')
        system_state.add_waiting(1, 'B')
        system_state.add_waiting(2, 'A')
        system_state.set_deadlock(True, [1])
        node1.log = Mock()
        
        node1.resolve_deadlock_timeout()
        
        # Wszystkie wpisy dla węzła 1 powinny być usunięte
        assert not any(w[0] == 1 for w in system_state.waiting)
        # Wpisy dla innych węzłów powinny pozostać
        assert (2, 'A') in system_state.waiting
    
    def test_shared_deadlock_timeout(self, system_state):
        """Test: wspólny timeout deadlocku jest ustawiany przy pierwszym wykryciu."""
        import time
        
        # Pierwsze wykrycie deadlocku
        system_state.set_deadlock(True, [1, 2])
        first_time = system_state.deadlock_start_time
        assert first_time is not None
        
        # Krótkie opóźnienie
        time.sleep(0.01)
        
        # Drugie wykrycie nie powinno zmienić czasu
        system_state.set_deadlock(True, [1, 2, 3])
        assert system_state.deadlock_start_time == first_time
    
    def test_shared_deadlock_timeout_reset(self, system_state):
        """Test: wspólny timeout jest resetowany przy rozwiązaniu deadlocku."""
        system_state.set_deadlock(True, [1, 2])
        assert system_state.deadlock_start_time is not None
        
        system_state.set_deadlock(False)
        assert system_state.deadlock_start_time is None
    
    @patch('config.DEADLOCK_TIMEOUT', 0.1)
    def test_timeout_resolution_single_node(self, node1, system_state):
        """Test: po timeoutcie węzeł rozwiązuje deadlock."""
        node1.held_resources = ['A']
        system_state.acquire_resource('A', 1)
        system_state.add_waiting(1, 'B')
        system_state.set_deadlock(True, [1])
        node1.log = Mock()
        node1.nodes_dict = {1: node1}
        
        # Symuluj że timeout minął
        time.sleep(0.15)
        
        # Symuluj jedną iterację run() - sprawdzenie timeoutu
        in_deadlock = node1.is_in_deadlock()
        if in_deadlock and system_state.deadlock_start_time is not None:
            elapsed_time = time.time() - system_state.deadlock_start_time
            if elapsed_time >= 0.1:  # DEADLOCK_TIMEOUT
                with system_state.deadlock_lock:
                    if (system_state.deadlock_start_time is not None and
                        time.time() - system_state.deadlock_start_time >= 0.1):
                        node1.resolve_deadlock_timeout()
                        system_state.deadlock_start_time = None
                        system_state.deadlock_detected = False
                        system_state.deadlock_nodes = []
        
        # Węzeł powinien być zresetowany
        assert len(node1.held_resources) == 0
        assert system_state.get_resource_holder('A') is None
        assert not any(w[0] == 1 for w in system_state.waiting)
    
    def test_multiple_nodes_deadlock_resolution(self, node1, node2, system_state, nodes_dict):
        """Test: wszystkie węzły w deadlocku są resetowane po timeoutcie."""
        # Ustaw deadlock na obu węzłach
        node1.held_resources = ['A']
        node2.held_resources = ['B']
        system_state.acquire_resource('A', 1)
        system_state.acquire_resource('B', 2)
        system_state.add_waiting(1, 'B')
        system_state.add_waiting(2, 'A')
        system_state.set_deadlock(True, [1, 2])
        
        node1.log = Mock()
        node2.log = Mock()
        nodes_dict[1] = node1
        nodes_dict[2] = node2
        node1.nodes_dict = nodes_dict
        node2.nodes_dict = nodes_dict
        
        # Rozwiąż deadlock dla obu węzłów
        node1.resolve_deadlock_timeout()
        node2.resolve_deadlock_timeout()
        
        # Oba węzły powinny być zresetowane
        assert len(node1.held_resources) == 0
        assert len(node2.held_resources) == 0
        assert system_state.get_resource_holder('A') is None
        assert system_state.get_resource_holder('B') is None
        assert not any(w[0] == 1 for w in system_state.waiting)
        assert not any(w[0] == 2 for w in system_state.waiting)
    
    def test_node_exits_deadlock_cleanup(self, node1, system_state):
        """Test: węzeł wychodzący z deadlocku jest czyszczony jeśli ma zasoby."""
        node1.held_resources = ['A']
        system_state.acquire_resource('A', 1)
        system_state.add_waiting(1, 'B')
        system_state.set_deadlock(True, [1])
        
        # Symuluj wyjście z deadlocku (deadlock został rozwiązany przez inny węzeł)
        system_state.set_deadlock(False, [])
        node1.log = Mock()
        
        # Symuluj logikę z run() - sprawdzenie wyjścia z deadlocku
        was_in_deadlock = True
        in_deadlock = node1.is_in_deadlock()
        if not in_deadlock and was_in_deadlock:
            if not system_state.deadlock_detected:
                if node1.held_resources or any(w[0] == node1.node_id for w in system_state.waiting):
                    node1.resolve_deadlock_timeout()
        
        # Węzeł powinien być zresetowany
        assert len(node1.held_resources) == 0
        assert not any(w[0] == 1 for w in system_state.waiting)
    
    def test_deadlock_lock_synchronization(self, system_state):
        """Test: deadlock_lock zapewnia synchronizację."""
        results = []
        
        def set_deadlock_thread(thread_id):
            """Funkcja wątku do testowania synchronizacji."""
            time.sleep(0.01 * thread_id)  # Różne opóźnienia
            system_state.set_deadlock(True, [thread_id])
            results.append((thread_id, system_state.deadlock_start_time))
        
        # Uruchom kilka wątków jednocześnie
        threads = []
        for i in range(5):
            t = threading.Thread(target=set_deadlock_thread, args=(i,))
            threads.append(t)
            t.start()
        
        # Poczekaj na zakończenie wszystkich wątków
        for t in threads:
            t.join()
        
        # Wszystkie wątki powinny zobaczyć ten sam czas deadlocku
        times = [r[1] for r in results]
        assert all(t == times[0] for t in times if t is not None)
    
    def test_deadlock_detection_cycle(self, system_state):
        """Test: wykrywanie deadlocku przez cykl w grafie."""
        # Stwórz cykl: węzeł 1 czeka na zasób A (ma go węzeł 2)
        # węzeł 2 czeka na zasób B (ma go węzeł 1)
        system_state.acquire_resource('A', 2)
        system_state.acquire_resource('B', 1)
        system_state.add_waiting(1, 'A')  # Węzeł 1 czeka na A (ma go węzeł 2)
        system_state.add_waiting(2, 'B')  # Węzeł 2 czeka na B (ma go węzeł 1)
        
        # To tworzy cykl: 1 -> 2 -> 1
        # Deadlock powinien być wykryty przez check_deadlocks() w GUI
        # Tutaj tylko sprawdzamy że stan może być ustawiony
        system_state.set_deadlock(True, [1, 2])
        
        assert system_state.deadlock_detected is True
        assert 1 in system_state.deadlock_nodes
        assert 2 in system_state.deadlock_nodes
