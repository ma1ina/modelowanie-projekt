"""
Testy jednostkowe dla klasy SystemState.
"""

import pytest
from system.state import SystemState


class TestSystemState:
    """Testy dla klasy SystemState."""
    
    def test_init(self):
        """Test inicjalizacji SystemState."""
        resources = ['A', 'B', 'C']
        state = SystemState(resources)
        
        assert state.resources == {'A': None, 'B': None, 'C': None}
        assert state.nodes == {}
        assert state.waiting == []
        assert state.logs == []
        assert state.deadlock_detected is False
        assert state.deadlock_nodes == []
    
    def test_acquire_resource_success(self):
        """Test pomyślnego zajęcia wolnego zasobu."""
        state = SystemState(['A', 'B'])
        assert state.acquire_resource('A', 1) is True
        assert state.resources['A'] == 1
        assert state.resources['B'] is None
    
    def test_acquire_resource_already_taken(self):
        """Test próby zajęcia już zajętego zasobu."""
        state = SystemState(['A', 'B'])
        state.acquire_resource('A', 1)
        
        # Próba zajęcia przez inny węzeł
        assert state.acquire_resource('A', 2) is False
        assert state.resources['A'] == 1  # Nadal węzeł 1
    
    def test_release_resource_success(self):
        """Test zwolnienia zasobu przez właściciela."""
        state = SystemState(['A', 'B'])
        state.acquire_resource('A', 1)
        state.release_resource('A', 1)
        
        assert state.resources['A'] is None
    
    def test_release_resource_not_owner(self):
        """Test próby zwolnienia zasobu przez nie-właściciela."""
        state = SystemState(['A', 'B'])
        state.acquire_resource('A', 1)
        state.release_resource('A', 2)  # Węzeł 2 próbuje zwolnić
        
        assert state.resources['A'] == 1  # Nadal węzeł 1
    
    def test_release_resource_not_held(self):
        """Test zwolnienia już wolnego zasobu."""
        state = SystemState(['A', 'B'])
        state.release_resource('A', 1)  # Zasób już wolny
        
        assert state.resources['A'] is None
    
    def test_get_resource_holder(self):
        """Test pobierania właściciela zasobu."""
        state = SystemState(['A', 'B'])
        state.acquire_resource('A', 3)
        
        assert state.get_resource_holder('A') == 3
        assert state.get_resource_holder('B') is None
    
    def test_add_waiting(self):
        """Test dodawania węzła do listy oczekujących."""
        state = SystemState(['A', 'B'])
        state.add_waiting(1, 'A')
        
        assert (1, 'A') in state.waiting
        assert len(state.waiting) == 1
    
    def test_add_waiting_duplicate(self):
        """Test: nie dodaje duplikatu do listy oczekujących."""
        state = SystemState(['A', 'B'])
        state.add_waiting(1, 'A')
        state.add_waiting(1, 'A')  # Duplikat
        
        assert state.waiting.count((1, 'A')) == 1
        assert len(state.waiting) == 1
    
    def test_remove_waiting_specific(self):
        """Test usuwania konkretnego wpisu z listy oczekujących."""
        state = SystemState(['A', 'B'])
        state.add_waiting(1, 'A')
        state.add_waiting(1, 'B')
        state.add_waiting(2, 'A')
        
        state.remove_waiting(1, 'A')
        
        assert (1, 'A') not in state.waiting
        assert (1, 'B') in state.waiting
        assert (2, 'A') in state.waiting
    
    def test_remove_waiting_all_for_node(self):
        """Test usuwania wszystkich wpisów dla węzła."""
        state = SystemState(['A', 'B'])
        state.add_waiting(1, 'A')
        state.add_waiting(1, 'B')
        state.add_waiting(2, 'A')
        
        state.remove_waiting(1)  # Bez podania zasobu
        
        assert (1, 'A') not in state.waiting
        assert (1, 'B') not in state.waiting
        assert (2, 'A') in state.waiting
    
    def test_add_log(self):
        """Test dodawania logu."""
        state = SystemState(['A'])
        state.add_log("Test message")
        
        assert len(state.logs) == 1
        assert "Test message" in state.logs[0]
    
    def test_add_log_max_limit(self):
        """Test ograniczenia liczby logów."""
        state = SystemState(['A'])
        max_logs = 5
        
        # Dodaj więcej logów niż limit
        for i in range(10):
            state.add_log(f"Message {i}", max_logs=max_logs)
        
        assert len(state.logs) == max_logs
        # Najstarsze logi powinny być usunięte
        assert "Message 0" not in state.logs
        assert "Message 9" in state.logs[-1]
    
    def test_set_deadlock(self):
        """Test ustawiania stanu deadlocka."""
        state = SystemState(['A'])
        state.set_deadlock(True, [1, 2, 3])
        
        assert state.deadlock_detected is True
        assert state.deadlock_nodes == [1, 2, 3]
    
    def test_set_deadlock_false(self):
        """Test wyłączania deadlocku."""
        state = SystemState(['A'])
        state.set_deadlock(True, [1, 2])
        state.set_deadlock(False)
        
        assert state.deadlock_detected is False
        assert state.deadlock_nodes == []
    
    def test_set_deadlock_sets_start_time(self):
        """Test: set_deadlock ustawia czas wykrycia deadlocku."""
        import time
        state = SystemState(['A'])
        
        # Pierwsze wykrycie deadlocku powinno ustawić czas
        state.set_deadlock(True, [1, 2])
        assert state.deadlock_start_time is not None
        assert isinstance(state.deadlock_start_time, float)
        assert state.deadlock_start_time <= time.time()
    
    def test_set_deadlock_resets_start_time(self):
        """Test: set_deadlock wyzerowuje czas przy rozwiązaniu deadlocku."""
        state = SystemState(['A'])
        state.set_deadlock(True, [1, 2])
        assert state.deadlock_start_time is not None
        
        state.set_deadlock(False)
        assert state.deadlock_start_time is None
    
    def test_set_deadlock_multiple_calls(self):
        """Test: wielokrotne wywołania set_deadlock(True) nie resetują czasu."""
        import time
        state = SystemState(['A'])
        
        state.set_deadlock(True, [1, 2])
        first_time = state.deadlock_start_time
        
        # Krótkie opóźnienie
        time.sleep(0.01)
        
        # Drugie wywołanie nie powinno zmienić czasu
        state.set_deadlock(True, [1, 2, 3])
        assert state.deadlock_start_time == first_time
    
    def test_deadlock_lock_exists(self):
        """Test: SystemState ma deadlock_lock do synchronizacji."""
        state = SystemState(['A'])
        assert hasattr(state, 'deadlock_lock')
        assert state.deadlock_lock is not None
    
    def test_multiple_resources(self):
        """Test zarządzania wieloma zasobami jednocześnie."""
        state = SystemState(['A', 'B', 'C'])
        
        state.acquire_resource('A', 1)
        state.acquire_resource('B', 2)
        state.acquire_resource('C', 1)
        
        assert state.get_resource_holder('A') == 1
        assert state.get_resource_holder('B') == 2
        assert state.get_resource_holder('C') == 1
        
        state.release_resource('A', 1)
        assert state.get_resource_holder('A') is None
        assert state.get_resource_holder('C') == 1
