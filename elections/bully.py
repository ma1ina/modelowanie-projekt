"""
Implementacja algorytmu elekcji Bully (Tyran).
"""

from .base import ElectionInterface


class BullyElection(ElectionInterface):
    """Implementacja algorytmu elekcji Bully (Tyran)."""
    
    def start_election(self, node, nodes_dict, num_nodes):
        """
        Rozpoczyna elekcję używając algorytmu Bully.
        
        W algorytmie Bully, węzeł wysyła wiadomości ELECTION do wszystkich
        węzłów o wyższym ID. Jeśli nie otrzyma odpowiedzi OK, zostaje liderem.
        """
        node.log("Wszczynam [yellow]ELEKCJĘ (Tyran)[/]!")
        higher_nodes = [nid for nid in range(node.node_id + 1, num_nodes + 1)]
        received_ok = False
        
        # Pytamy tylko wyższych
        for h_id in higher_nodes:
            target = nodes_dict.get(h_id)
            if target and target.alive:
                received_ok = True
        
        if not received_ok:
            node.become_leader()
        else:
            node.log("Otrzymałem OK od silniejszego. Wycofuję się.")
    
    def get_algorithm_name(self):
        """Zwraca nazwę algorytmu."""
        return 'BULLY'
    
    def get_algorithm_display_name(self):
        """Zwraca pełną nazwę wyświetlaną algorytmu."""
        return 'ALGORYTM TYRANA (BULLY)'
    
    def get_log_tag(self):
        """Zwraca tag używany w logach."""
        return '[yellow][BULLY][/]'
