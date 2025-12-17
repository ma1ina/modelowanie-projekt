"""
Zarządzanie globalnym stanem systemu.
"""

import threading
import time


class SystemState:
    """Klasa zarządzająca globalnym stanem systemu rozproszonego."""
    
    def __init__(self, resources):
        """
        Inicjalizuje stan systemu.
        
        Args:
            resources: Lista nazw zasobów w systemie
        """
        self.nodes = {}
        self.resources = {r: None for r in resources}
        self.waiting = []
        self.logs = []
        self.deadlock_detected = False
        self.deadlock_nodes = []
        self.deadlock_start_time = None  # Wspólny czas wykrycia deadlocku dla wszystkich węzłów
        self.deadlock_lock = threading.Lock()  # Lock do synchronizacji rozwiązywania deadlocku
    
    def add_log(self, message, max_logs=14):
        """
        Dodaje log do systemu.
        
        Args:
            message: Wiadomość do dodania
            max_logs: Maksymalna liczba logów do przechowania
        """
        self.logs.append(message)
        self.logs = self.logs[-max_logs:]
    
    def release_resource(self, resource, node_id):
        """
        Zwolnienie zasobu przez węzeł.
        
        Args:
            resource: Nazwa zasobu
            node_id: ID węzła zwalniającego zasób
        """
        if self.resources.get(resource) == node_id:
            self.resources[resource] = None
    
    def acquire_resource(self, resource, node_id):
        """
        Próba zajęcia zasobu przez węzeł.
        
        Args:
            resource: Nazwa zasobu
            node_id: ID węzła próbującego zająć zasób
            
        Returns:
            bool: True jeśli zasób został zajęty, False jeśli był zajęty
        """
        if self.resources[resource] is None:
            self.resources[resource] = node_id
            return True
        return False
    
    def get_resource_holder(self, resource):
        """
        Zwraca właściciela zasobu.
        
        Args:
            resource: Nazwa zasobu
            
        Returns:
            int lub None: ID węzła posiadającego zasób lub None
        """
        return self.resources.get(resource)
    
    def add_waiting(self, node_id, resource):
        """
        Dodaje węzeł do listy oczekujących na zasób.
        
        Args:
            node_id: ID węzła
            resource: Nazwa zasobu
        """
        if (node_id, resource) not in self.waiting:
            self.waiting.append((node_id, resource))
    
    def remove_waiting(self, node_id, resource=None):
        """
        Usuwa węzeł z listy oczekujących.
        
        Args:
            node_id: ID węzła
            resource: Opcjonalna nazwa zasobu (jeśli None, usuwa wszystkie wpisy dla węzła)
        """
        if resource is None:
            self.waiting = [w for w in self.waiting if w[0] != node_id]
        else:
            if (node_id, resource) in self.waiting:
                self.waiting.remove((node_id, resource))
    
    def set_deadlock(self, detected, nodes=None):
        """
        Ustawia stan deadlocka i zarządza wspólnym czasem wykrycia deadlocku.
        
        Args:
            detected: bool - czy deadlock został wykryty
            nodes: Lista ID węzłów w deadlocku
        """
        with self.deadlock_lock:
            if detected and self.deadlock_start_time is None:
                # Deadlock został wykryty po raz pierwszy - zapisz czas
                self.deadlock_start_time = time.time()
            elif not detected:
                # Deadlock został rozwiązany - wyzeruj czas
                self.deadlock_start_time = None
            self.deadlock_detected = detected
            self.deadlock_nodes = nodes or []
