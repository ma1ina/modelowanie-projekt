"""
Abstrakcyjna klasa bazowa dla algorytmów elekcji.
"""

from abc import ABC, abstractmethod


class ElectionInterface(ABC):
    """Interfejs dla algorytmów elekcji lidera w systemie rozproszonym."""
    
    @abstractmethod
    def start_election(self, node, nodes_dict, num_nodes):
        """
        Rozpoczyna proces elekcji.
        
        Args:
            node: Instancja węzła rozpoczynającego elekcję
            nodes_dict: Słownik wszystkich węzłów w systemie {node_id: node_instance}
            num_nodes: Całkowita liczba węzłów w systemie
        """
        pass
    
    @abstractmethod
    def get_algorithm_name(self):
        """
        Zwraca nazwę algorytmu elekcji.
        
        Returns:
            str: Nazwa algorytmu (np. 'BULLY', 'RING')
        """
        pass
    
    @abstractmethod
    def get_algorithm_display_name(self):
        """
        Zwraca pełną nazwę wyświetlaną algorytmu.
        
        Returns:
            str: Pełna nazwa algorytmu (np. 'ALGORYTM TYRANA (BULLY)')
        """
        pass
    
    @abstractmethod
    def get_log_tag(self):
        """
        Zwraca tag używany w logach dla tego algorytmu.
        
        Returns:
            str: Tag w formacie Rich (np. '[yellow][BULLY][/]')
        """
        pass
