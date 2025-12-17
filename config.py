# --- KONFIGURACJA SYSTEMU ---

# Liczba węzłów w systemie
NUM_NODES = 5

# Lista zasobów dostępnych w systemie
RESOURCES = ['A', 'B', 'C', 'D', 'E', 'F', 'G']

# WYBÓR ALGORYTMU: 'BULLY' (Tyran) lub 'RING' (Pierścieniowy)
# ELECTION_ALGORITHM = 'RING'
ELECTION_ALGORITHM = 'BULLY'

# Częstotliwość odświeżania GUI (w sekundach)
REFRESH_RATE = 1

# Prawdopodobieństwo awarii węzła w każdym cyklu (0.0 - 1.0)
FAILURE_PROBABILITY = 0.03

# Prawdopodobieństwo powrotu węzła z awarii w każdym cyklu (0.0 - 1.0)
RECOVERY_PROBABILITY = 0.1

# Wagi dla akcji węzła (acquire, release, sleep)
# Format: lista krotek (akcja, waga)
# Uwaga: wagi są sumowane, więc ('acquire', 3) oznacza 3 wystąpienia 'acquire' w liście
WORK_ACTION_WEIGHTS = [
    ('acquire', 1),
    ('release', 1),
    ('sleep', 1)
]

# Zakres czasu snu węzła między akcjami (w sekundach)
SLEEP_INTERVAL_MIN = 1.0
SLEEP_INTERVAL_MAX = 2.0

# Maksymalna liczba logów przechowywanych w systemie
MAX_LOGS = 14

# Timeout dla deadlocku (w sekundach) - po tym czasie węzeł automatycznie zwalnia zasoby i przerywa deadlock
DEADLOCK_TIMEOUT = 5
