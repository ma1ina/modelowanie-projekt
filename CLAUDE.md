# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a distributed systems simulation project implementing leader election algorithms and deadlock detection. The system simulates multiple nodes (processes) competing for resources, with two leader election algorithms: Bully and Ring.

## Key Architecture

### Core Components

- **nodes/node.py**: Node class (extends threading.Thread) - represents a distributed system node that can acquire/release resources, participate in elections, fail and recover. Each node runs in its own thread and simulates realistic distributed behavior.

- **elections/**: Leader election algorithm implementations
  - `base.py`: ElectionInterface abstract base class
  - `bully.py`: BullyElection - nodes with higher IDs dominate
  - `ring.py`: RingElection - token-based ring algorithm

- **system/state.py**: SystemState - centralized state management for resources, waiting queues, deadlock tracking, and logs. Thread-safe with locks for deadlock resolution.

- **gui/display.py**: Rich-based terminal UI showing live node status, resources, deadlock detection, and logs. Uses networkx for cycle detection in resource wait graphs.

- **config.py**: System configuration - number of nodes, resources, algorithm selection (BULLY/RING), failure/recovery probabilities, timeouts, and GUI refresh rates.

### How It Works

1. Main creates nodes, each running in a thread with shared SystemState
2. Nodes randomly acquire/release resources, can fail and recover
3. Leader election triggers when leader is unresponsive
4. Deadlock detection uses cycle detection on waiting graph (node A waits for resource held by node B, etc.)
5. Nodes in deadlock are frozen until DEADLOCK_TIMEOUT expires, then all deadlocked nodes simultaneously release resources

### Election Algorithms

**Bully**: Node initiates election by checking if any higher-ID nodes are alive. If not, becomes leader. If yes, backs off.

**Ring**: Node initiates election by passing token around logical ring, collecting active node IDs. Node with highest ID becomes leader.

Both algorithms broadcast coordinator/leader status to all alive nodes.

## Development Commands

### Running the Application

```bash
python main.py
```

The GUI will display node status, resources, and logs in real-time. Press Ctrl+C to exit.

### Running Tests

```bash
pytest tests/
```

Run specific test files:
```bash
pytest tests/test_elections.py
pytest tests/test_deadlock.py
pytest tests/test_node.py
```

Run with verbose output:
```bash
pytest -v tests/
```

### Dependencies

Install required packages:
```bash
pip install rich networkx pytest
```

The project requires:
- `rich`: Terminal UI rendering
- `networkx`: Graph analysis for deadlock detection
- `pytest`: Testing framework

## Configuration

All system behavior is controlled via `config.py`:

- `NUM_NODES`: Number of nodes in the system
- `RESOURCES`: List of available resources (e.g., ['A', 'B', 'C'])
- `ELECTION_ALGORITHM`: 'BULLY' or 'RING'
- `FAILURE_PROBABILITY`: Chance of node failure per cycle (0.0-1.0)
- `RECOVERY_PROBABILITY`: Chance of node recovery per cycle (0.0-1.0)
- `DEADLOCK_TIMEOUT`: Seconds before deadlock auto-resolves
- `REFRESH_RATE`: GUI update frequency

## Important Implementation Details

### Deadlock Handling

When deadlock is detected:
1. GUI displays red warning header with affected node IDs
2. Deadlocked nodes are frozen - cannot acquire/release resources or participate in elections
3. `system_state.deadlock_start_time` tracks when deadlock began (shared across all nodes)
4. After DEADLOCK_TIMEOUT seconds, all deadlocked nodes simultaneously call `resolve_deadlock_timeout()` to release resources
5. Uses `deadlock_lock` for thread-safe timeout resolution

### Node Lifecycle

Nodes operate in a continuous loop (`node.run()`):
1. Check if in deadlock - if yes, wait for timeout
2. Check if leader is alive - if not, start election
3. Perform work: randomly acquire resource, release resource, or sleep
4. Random failure/recovery based on probabilities

### Resource Management

- `SystemState.resources`: dict mapping resource name to holder node_id (or None)
- `SystemState.waiting`: list of (node_id, resource) tuples for pending requests
- When resource is released, automatically allocated to first waiting node via `_allocate_resource_to_waiting()`

### Testing Strategy

Tests use mocks to simulate multi-node scenarios:
- `test_elections.py`: Validates Bully and Ring election logic
- `test_deadlock.py`: Tests deadlock detection and resolution
- `test_node.py`: Node behavior (acquire/release, failure/recovery)
- `test_system_state.py`: State management operations
- `test_main.py`: Integration tests

## Common Pitfalls

1. Nodes in deadlock cannot release resources until timeout - this is by design to simulate realistic deadlock scenarios
2. Election algorithms are simplified simulations - real distributed systems would use message passing
3. SystemState is a centralized bottleneck for simplicity - real distributed systems would use distributed consensus
4. Thread timing can cause race conditions - deadlock_lock helps but not all operations are atomic
