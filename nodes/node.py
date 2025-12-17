"""
Klasa reprezentująca węzeł w systemie rozproszonym.
"""

import time
import random
import threading
import config
from elections.base import ElectionInterface


class Node(threading.Thread):
    """Węzeł w systemie rozproszonym, który może uczestniczyć w elekcji i zarządzać zasobami."""
    
    def __init__(self, node_id, election_algorithm: ElectionInterface, system_state, nodes_dict):
        """
        Inicjalizuje węzeł.
        
        Args:
            node_id: Unikalny identyfikator węzła
            election_algorithm: Instancja algorytmu elekcji (ElectionInterface)
            system_state: Instancja SystemState do zarządzania stanem
            nodes_dict: Słownik wszystkich węzłów {node_id: node_instance}
        """
        super().__init__()
        self.node_id = node_id
        self.election_algorithm = election_algorithm
        self.system_state = system_state
        self.nodes_dict = nodes_dict
        self.running = True
        self.alive = True
        self.is_leader = False
        self.leader_id = None
        self.held_resources = []
        self.daemon = True
    
    def log(self, msg):
        """
        Dodaje log do systemu.
        
        Args:
            msg: Wiadomość do zalogowania
        """
        timestamp = time.strftime("%H:%M:%S")
        algo_tag = self.election_algorithm.get_log_tag()
        log_message = f"[{timestamp}] {algo_tag} [bold cyan]P{self.node_id}[/]: {msg}"
        self.system_state.add_log(log_message, config.MAX_LOGS)
    
    def die(self):
        """Symuluje awarię węzła."""
        self.alive = False
        self.is_leader = False
        self.release_all_resources()
        self.log("[bold red]AWARIA! Proces padł.[/]")

    def recover(self):
        """Symuluje powrót węzła z awarii."""
        self.alive = True
        self.log("[bold green]WSTAŁ Z MARTWYCH.[/]")
        self.start_election()
    
    def release_all_resources(self):
        """Zwalnia wszystkie zasoby zajmowane przez węzeł."""
        if self.is_in_deadlock():
            return
        for r in list(self.held_resources):
            self.system_state.release_resource(r, self.node_id)
            self._allocate_resource_to_waiting(r)
        self.held_resources = []
        self.system_state.remove_waiting(self.node_id)
    
    def start_election(self):
        """Rozpoczyna elekcję używając przypisanego algorytmu."""
        self.election_algorithm.start_election(
            self, 
            self.nodes_dict, 
            config.NUM_NODES
        )
    
    def become_leader(self):
        """Ustawia węzeł jako lidera i rozgłasza to do innych węzłów."""
        if not self.is_leader:
            self.is_leader = True
            self.leader_id = self.node_id
            self.log("[bold gold1]ZOSTAJĘ LIDEREM (KOORDYNATOREM)![/]")
            for nid, thread in self.nodes_dict.items():
                if thread.alive:
                    thread.leader_id = self.node_id
                    if nid != self.node_id:
                        thread.is_leader = False
    
    def is_in_deadlock(self):
        """Sprawdza czy węzeł jest w deadlocku."""
        return (self.system_state.deadlock_detected and 
                self.node_id in self.system_state.deadlock_nodes)
    
    def _allocate_resource_to_waiting(self, resource):
        """
        Automatycznie przydziela zwolniony zasób pierwszemu oczekującemu węzłowi.

        Args:
            resource: Nazwa zasobu do przydzielenia
        """
        waiting_nodes = [w for w in self.system_state.waiting if w[1] == resource]
        if waiting_nodes:
            for waiting_node_id, _ in waiting_nodes:
                waiting_node = self.nodes_dict.get(waiting_node_id)
                if waiting_node and waiting_node.alive and not waiting_node.is_in_deadlock():
                    if self.system_state.acquire_resource(resource, waiting_node_id):
                        waiting_node.held_resources.append(resource)
                        self.system_state.remove_waiting(waiting_node_id, resource)
                        waiting_node.log(f"Otrzymałem [blue]{resource}[/] (automatycznie po zwolnieniu)")
                        break
    
    def resolve_deadlock_timeout(self):
        """
        Rozwiązuje deadlock przez timeout - zwalna zasoby i usuwa z listy oczekujących.
        Ta metoda jest wywoływana gdy wspólny timeout minie - wszystkie węzły w deadlocku
        jednocześnie zwalniają zasoby i usuwają wpisy z "czeka na".
        """
        self.log("[bold yellow]TIMEOUT - zwalniam zasoby i przerywam deadlock[/]")
        for r in list(self.held_resources):
            self.system_state.release_resource(r, self.node_id)
            self._allocate_resource_to_waiting(r)
        self.held_resources = []
        self.system_state.remove_waiting(self.node_id)
    
    def work(self):
        """Wykonuje pracę węzła - próbuje zająć lub zwolnić zasoby."""
        if not self.alive:
            return

        if self.is_in_deadlock():
            return

        actions = [action for action, weight in config.WORK_ACTION_WEIGHTS for _ in range(weight)]
        action = random.choice(actions)
        
        if action == 'acquire':
            target = random.choice(config.RESOURCES)
            if target in self.held_resources:
                return
            
            holder = self.system_state.get_resource_holder(target)
            
            if holder is None:
                if self.system_state.acquire_resource(target, self.node_id):
                    self.held_resources.append(target)
                    self.system_state.remove_waiting(self.node_id, target)
                    self.log(f"Zająłem [blue]{target}[/]")
            elif holder != self.node_id:
                self.system_state.add_waiting(self.node_id, target)
                self.log(f"Czekam na [blue]{target}[/] (ma go P{holder})")
        
        elif action == 'release' and self.held_resources:
            if self.is_in_deadlock():
                return
            res = random.choice(self.held_resources)
            self.system_state.release_resource(res, self.node_id)
            self.held_resources.remove(res)
            self.system_state.remove_waiting(self.node_id, res)
            self.log(f"Zwolniłem [blue]{res}[/]")

            self._allocate_resource_to_waiting(res)
    
    def run(self):
        """Główna pętla wątku węzła."""
        deadlock_logged = False
        was_in_deadlock = False
        while self.running:
            time.sleep(random.uniform(config.SLEEP_INTERVAL_MIN, config.SLEEP_INTERVAL_MAX))
            if self.alive:
                in_deadlock = self.is_in_deadlock()

                if in_deadlock and not was_in_deadlock:
                    deadlock_logged = False
                elif not in_deadlock and was_in_deadlock:
                    if not self.system_state.deadlock_detected:
                        if self.held_resources or any(w[0] == self.node_id for w in self.system_state.waiting):
                            self.resolve_deadlock_timeout()
                    deadlock_logged = False

                if in_deadlock:
                    if not deadlock_logged:
                        self.log("[bold red]ZABLOKOWANY W DEADLOCKU - system zamrożony![/]")
                        deadlock_logged = True

                    if self.system_state.deadlock_start_time is not None:
                        elapsed_time = time.time() - self.system_state.deadlock_start_time
                        if elapsed_time >= config.DEADLOCK_TIMEOUT:
                            should_reset_state = False
                            with self.system_state.deadlock_lock:
                                if (self.system_state.deadlock_start_time is not None and
                                    time.time() - self.system_state.deadlock_start_time >= config.DEADLOCK_TIMEOUT):
                                    should_reset_state = True

                            self.resolve_deadlock_timeout()

                            if should_reset_state:
                                with self.system_state.deadlock_lock:
                                    if self.system_state.deadlock_start_time is not None:
                                        self.system_state.deadlock_start_time = None
                                        self.system_state.deadlock_detected = False
                                        self.system_state.deadlock_nodes = []

                            was_in_deadlock = False
                            continue

                    was_in_deadlock = True
                    continue
                else:
                    was_in_deadlock = False

                if not self.is_leader:
                    if self.leader_id:
                        leader = self.nodes_dict.get(self.leader_id)
                        if not leader or not leader.alive:
                            self.log(f"Lider P{self.leader_id} nie odpowiada.")
                            self.start_election()
                    else:
                        self.start_election()
                
                self.work()
                if random.random() < config.FAILURE_PROBABILITY:
                    self.die()
            else:
                if random.random() < config.RECOVERY_PROBABILITY:
                    self.recover()
