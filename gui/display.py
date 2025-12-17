"""
Moduł interfejsu użytkownika (GUI) używający biblioteki Rich.
"""

import time
import networkx as nx
from rich.live import Live
from rich.table import Table
from rich.layout import Layout
from rich.panel import Panel
from rich.console import Console
from rich import box
from rich.text import Text
import config


def check_deadlocks(system_state, nodes_dict):
    """
    Sprawdza czy w systemie występuje deadlock.
    
    Args:
        system_state: Instancja SystemState
        nodes_dict: Słownik wszystkich węzłów
    """
    G = nx.DiGraph()
    for waiting_node, resource in system_state.waiting:
        holder = system_state.get_resource_holder(resource)
        if holder:
            G.add_edge(waiting_node, holder)
    try:
        cycles = list(nx.simple_cycles(G))
        if cycles:
            nodes_in_deadlock = set()
            for c in cycles:
                nodes_in_deadlock.update(c)
            system_state.set_deadlock(True, list(nodes_in_deadlock))
        else:
            system_state.set_deadlock(False, [])
    except:
        pass


def generate_layout():
    """
    Generuje layout interfejsu użytkownika.
    
    Returns:
        Layout: Układ interfejsu
    """
    layout = Layout()
    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="body"),
        Layout(name="logs", size=16)
    )
    layout["body"].split_row(
        Layout(name="nodes", ratio=2),
        Layout(name="resources", ratio=1)
    )
    return layout


def get_header(system_state, election_algorithm):
    """
    Generuje nagłówek interfejsu.
    
    Args:
        system_state: Instancja SystemState
        election_algorithm: Instancja algorytmu elekcji
        
    Returns:
        Panel: Panel z nagłówkiem
    """
    algo_text = election_algorithm.get_algorithm_display_name()
    title = f"MONITORING - {algo_text}"
    style = "bold white on blue"
    if system_state.deadlock_detected:
        title = f"!!! DEADLOCK NA PROCESACH: {system_state.deadlock_nodes} !!!"
        style = "bold white on red blink"
    return Panel(Text(title, justify="center", style=style))


def get_nodes_table(system_state, nodes_dict):
    """
    Generuje tabelę ze statusem węzłów.
    
    Args:
        system_state: Instancja SystemState
        nodes_dict: Słownik wszystkich węzłów
        
    Returns:
        Table: Tabela ze statusem węzłów
    """
    table = Table(title="Status Procesów", expand=True, box=box.ROUNDED)
    table.add_column("ID", justify="center", style="cyan")
    table.add_column("Status", justify="center")
    table.add_column("Rola", justify="center")
    table.add_column("Zasoby", style="magenta")
    table.add_column("Czeka na", style="red")
    
    for i in range(1, config.NUM_NODES + 1):
        t = nodes_dict[i]
        status = "🟢 Działa" if t.alive else "💀 AWARIA"
        style_status = "green" if t.alive else "dim red"
        role = "LIDER 👑" if t.is_leader else "Węzeł"
        if not t.alive:
            role = "-"
        style_role = "bold gold1" if t.is_leader else "white"
        held = ", ".join(t.held_resources) if t.held_resources else "-"
        waiting = ", ".join([r for n, r in system_state.waiting if n == i]) if [r for n, r in system_state.waiting if n == i] else "-"
        
        row_style = "on red" if i in system_state.deadlock_nodes else None
        table.add_row(
            f"P{i}",
            Text(status, style=style_status),
            Text(role, style=style_role),
            held,
            waiting,
            style=row_style
        )
    return table


def get_resources_table(system_state):
    """
    Generuje tabelę ze statusem zasobów.
    
    Args:
        system_state: Instancja SystemState
        
    Returns:
        Table: Tabela ze statusem zasobów
    """
    table = Table(title="Zasoby", expand=True, box=box.ROUNDED)
    table.add_column("Dane", justify="center", style="blue")
    table.add_column("Właściciel", justify="center")
    for r in config.RESOURCES:
        h = system_state.get_resource_holder(r)
        txt, style = (f"P{h}", "green") if h else ("WOLNY", "dim")
        table.add_row(r, Text(txt, style=style))
    return table


def run_gui(system_state, nodes_dict, election_algorithm):
    """
    Uruchamia główną pętlę interfejsu użytkownika.
    
    Args:
        system_state: Instancja SystemState
        nodes_dict: Słownik wszystkich węzłów
        election_algorithm: Instancja algorytmu elekcji
    """
    console = Console()
    layout = generate_layout()
    time.sleep(1)
    with Live(layout, refresh_per_second=4, screen=True) as live:
        while True:
            check_deadlocks(system_state, nodes_dict)
            layout["header"].update(get_header(system_state, election_algorithm))
            layout["nodes"].update(get_nodes_table(system_state, nodes_dict))
            layout["resources"].update(get_resources_table(system_state))
            layout["logs"].update(
                Panel("\n".join(system_state.logs), title="Logi", border_style="cyan")
            )
            time.sleep(config.REFRESH_RATE)
