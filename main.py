"""
Główny punkt wejścia do systemu elekcji.
"""

import config
from system import SystemState
from elections import BullyElection, RingElection
from nodes import Node
from gui import run_gui


def create_election_algorithm():
    """
    Tworzy instancję odpowiedniego algorytmu elekcji na podstawie konfiguracji.
    
    Returns:
        ElectionInterface: Instancja algorytmu elekcji
    """
    if config.ELECTION_ALGORITHM == 'BULLY':
        return BullyElection()
    elif config.ELECTION_ALGORITHM == 'RING':
        return RingElection()
    else:
        raise ValueError(f"Nieznany algorytm elekcji: {config.ELECTION_ALGORITHM}")


def main():
    """Główna funkcja inicjalizująca i uruchamiająca system."""
    election_algorithm = create_election_algorithm()

    system_state = SystemState(config.RESOURCES)

    nodes_dict = {}
    for i in range(1, config.NUM_NODES + 1):
        node = Node(i, election_algorithm, system_state, nodes_dict)
        nodes_dict[i] = node

    for node in nodes_dict.values():
        node.nodes_dict = nodes_dict

    for node in nodes_dict.values():
        node.start()

    run_gui(system_state, nodes_dict, election_algorithm)


if __name__ == "__main__":
    main()
