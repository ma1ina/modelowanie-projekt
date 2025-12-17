"""
Implementacja algorytmu elekcji Ring (Pierścieniowy).
"""

from .base import ElectionInterface


class RingElection(ElectionInterface):
    """Implementacja algorytmu elekcji Ring (Pierścieniowy)."""
    
    def start_election(self, node, nodes_dict, num_nodes):
        """
        Rozpoczyna elekcję używając algorytmu Ring.
        
        W algorytmie Ring, token z ID węzła jest przekazywany po pierścieniu.
        Węzeł z najwyższym ID w aktywnym pierścieniu zostaje liderem.
        """
        node.log("Inicjuję [magenta]ELEKCJĘ W PIERŚCIENIU[/] (Token).")
        
        # Symulacja obiegu tokenu: zbieramy listę aktywnych ID
        # W prawdziwej sieci: Send(Token[Ja]) -> Next -> Next...
        active_list = [node.node_id]
        
        current_id = node.node_id
        visited_count = 0
        
        # Przechodzimy po logicznym pierścieniu (1->2->3->4->5->1)
        while visited_count < num_nodes:
            # Znajdź następnika (Next Active Neighbor)
            next_id = (current_id % num_nodes) + 1
            
            if next_id == node.node_id:
                break  # Pętla zamknięta
            
            target_thread = nodes_dict.get(next_id)
            if target_thread and target_thread.alive:
                active_list.append(next_id)
                current_id = next_id  # Przekazujemy "pałeczkę" wirtualnie dalej
            else:
                # Jeśli sąsiad martwy, szukamy dalej (pierścień logiczny pomija martwych)
                current_id = next_id
            
            visited_count += 1
        
        node.log(f"Pierścień zamknięty. Lista: {active_list}")
        
        # Wybór zwycięzcy (najwyższe ID w liście)
        winner_id = max(active_list)
        
        if winner_id == node.node_id:
            node.become_leader()
        else:
            # W symulacji, jeśli wygrał ktoś inny, wymuszamy na nim przejęcie władzy,
            # żeby nie czekać aż on sam obudzi się w swoim wątku.
            # W realu: wysyłamy komunikat COORDINATOR(winner_id) po pierścieniu.
            node.log(f"Wygrał P{winner_id}. Przekazuję władzę.")
            nodes_dict[winner_id].become_leader()
    
    def get_algorithm_name(self):
        """Zwraca nazwę algorytmu."""
        return 'RING'
    
    def get_algorithm_display_name(self):
        """Zwraca pełną nazwę wyświetlaną algorytmu."""
        return 'ALGORYTM PIERŚCIENIOWY (RING)'
    
    def get_log_tag(self):
        """Zwraca tag używany w logach."""
        return '[magenta][RING][/]'
