"""
modules/fsa.py
=================
Modul ini berisi seluruh logika untuk Finite State Automata (FSA),
mencakup DFA (Deterministic Finite Automaton) dan NFA
(Non-deterministic Finite Automaton).

Fitur yang disediakan:
1. simulate_dfa()      -> menjalankan DFA terhadap sebuah string input
2. simulate_nfa()      -> menjalankan NFA terhadap sebuah string input
                          (mendukung epsilon-transition dan non-determinisme)
3. nfa_to_dfa()        -> mengonversi NFA menjadi DFA (subset construction)
4. epsilon_closure()   -> fungsi bantu untuk menghitung closure epsilon

Struktur data automaton yang digunakan (dictionary):
{
    "states": ["q0", "q1", "q2"],
    "alphabet": ["0", "1"],
    "transitions": {
        "q0": {"0": ["q0"], "1": ["q1"]},
        "q1": {"0": ["q2"], "1": ["q0"]},
        "q2": {"0": ["q2"], "1": ["q2"]}
    },
    "start_state": "q0",
    "accept_states": ["q2"]
}

Untuk NFA, epsilon-transition direpresentasikan dengan simbol khusus "eps".
Untuk DFA, setiap transitions[state][symbol] harus berupa list berisi
TEPAT SATU state tujuan (list panjang 1), sedangkan NFA boleh memiliki
0, 1, atau lebih dari 1 state tujuan.
"""

EPSILON = "eps"


def epsilon_closure(transitions, states):
    """
    Menghitung epsilon-closure dari sebuah himpunan state.

    Epsilon-closure(S) = semua state yang bisa dicapai dari state-state
    di S hanya dengan melalui transisi epsilon (tanpa membaca simbol input).

    Parameter:
        transitions (dict): tabel transisi automaton
        states (set): himpunan state awal yang ingin dihitung closure-nya

    Return:
        set: himpunan state hasil epsilon-closure
    """
    closure = set(states)
    stack = list(states)

    while stack:
        current = stack.pop()
        # Ambil semua tujuan dari transisi epsilon pada state 'current'
        eps_targets = transitions.get(current, {}).get(EPSILON, [])
        for target in eps_targets:
            if target not in closure:
                closure.add(target)
                stack.append(target)

    return closure


def simulate_dfa(automaton, test_string):
    """
    Menjalankan simulasi DFA terhadap sebuah string input.

    Algoritma:
    1. Mulai dari start_state.
    2. Untuk setiap simbol pada string input, pindah ke state tujuan
       sesuai tabel transisi.
    3. Jika pada suatu titik tidak ada transisi yang valid (dead state),
       string langsung DITOLAK.
    4. Setelah seluruh string dibaca, string DITERIMA jika state akhir
       yang dicapai termasuk dalam accept_states.

    Parameter:
        automaton (dict): definisi DFA
        test_string (str): string yang ingin diuji

    Return:
        dict: hasil simulasi berisi status accepted/rejected dan
              trace (jejak langkah demi langkah) untuk visualisasi
    """
    transitions = automaton["transitions"]
    start_state = automaton["start_state"]
    accept_states = set(automaton["accept_states"])

    current_state = start_state
    trace = [{"step": 0, "symbol": None, "from": None, "to": current_state}]

    for i, symbol in enumerate(test_string):
        possible = transitions.get(current_state, {}).get(symbol, [])

        if not possible:
            # Tidak ada transisi valid -> string ditolak (dead state)
            trace.append({
                "step": i + 1,
                "symbol": symbol,
                "from": current_state,
                "to": None,
                "error": f"Tidak ada transisi dari state '{current_state}' dengan simbol '{symbol}'"
            })
            return {
                "accepted": False,
                "trace": trace,
                "final_state": None,
                "reason": f"String ditolak: dead state pada langkah ke-{i + 1} "
                          f"(state '{current_state}' tidak memiliki transisi untuk simbol '{symbol}')"
            }

        next_state = possible[0]  # DFA: hanya ada 1 tujuan
        trace.append({
            "step": i + 1,
            "symbol": symbol,
            "from": current_state,
            "to": next_state
        })
        current_state = next_state

    accepted = current_state in accept_states
    reason = (
        f"String diterima karena berhenti di state '{current_state}' "
        f"yang merupakan accepting state."
        if accepted else
        f"String ditolak karena berhenti di state '{current_state}' "
        f"yang BUKAN accepting state."
    )

    return {
        "accepted": accepted,
        "trace": trace,
        "final_state": current_state,
        "reason": reason
    }


def simulate_nfa(automaton, test_string):
    """
    Menjalankan simulasi NFA terhadap sebuah string input.

    Karena NFA bersifat non-deterministik, kita melacak SELURUH
    kemungkinan state yang aktif secara bersamaan (mirip breadth-first
    search) menggunakan teknik epsilon-closure.

    Algoritma:
    1. Mulai dari epsilon-closure(start_state).
    2. Untuk setiap simbol input, hitung himpunan state baru = union dari
       semua transisi state aktif dengan simbol tersebut, lalu hitung
       epsilon-closure dari himpunan itu.
    3. String DITERIMA jika, setelah seluruh input dibaca, ada MINIMAL
       SATU state pada himpunan aktif yang merupakan accept_state.

    Parameter:
        automaton (dict): definisi NFA
        test_string (str): string yang ingin diuji

    Return:
        dict: hasil simulasi (accepted, trace per langkah, final active states)
    """
    transitions = automaton["transitions"]
    start_state = automaton["start_state"]
    accept_states = set(automaton["accept_states"])

    current_states = epsilon_closure(transitions, {start_state})
    trace = [{
        "step": 0,
        "symbol": None,
        "active_states": sorted(current_states)
    }]

    for i, symbol in enumerate(test_string):
        next_states = set()
        for state in current_states:
            targets = transitions.get(state, {}).get(symbol, [])
            next_states.update(targets)

        # Setelah pindah, hitung epsilon-closure dari state-state baru
        next_states = epsilon_closure(transitions, next_states)

        trace.append({
            "step": i + 1,
            "symbol": symbol,
            "active_states": sorted(next_states)
        })

        if not next_states:
            # Semua cabang mati -> tidak mungkin diterima
            return {
                "accepted": False,
                "trace": trace,
                "final_states": [],
                "reason": f"String ditolak: semua kemungkinan state mati pada langkah ke-{i + 1}"
            }

        current_states = next_states

    accepted = bool(current_states & accept_states)
    reason = (
        f"String diterima karena himpunan state aktif akhir "
        f"{sorted(current_states)} beririsan dengan accepting states "
        f"{sorted(accept_states)}."
        if accepted else
        f"String ditolak karena himpunan state aktif akhir "
        f"{sorted(current_states)} TIDAK beririsan dengan accepting states."
    )

    return {
        "accepted": accepted,
        "trace": trace,
        "final_states": sorted(current_states),
        "reason": reason
    }


def nfa_to_dfa(nfa):
    """
    Mengonversi NFA menjadi DFA menggunakan algoritma SUBSET CONSTRUCTION.

    Ide dasar: setiap state pada DFA hasil konversi merepresentasikan
    SATU HIMPUNAN state dari NFA asli. Ini karena NFA bisa berada di
    banyak state sekaligus, sedangkan DFA hanya bisa berada di 1 state,
    sehingga "1 state DFA" = "1 kombinasi state-state NFA".

    Algoritma:
    1. Start state DFA = epsilon-closure(start_state NFA).
    2. Untuk setiap state DFA (yang merupakan himpunan state NFA) dan
       setiap simbol alphabet, hitung himpunan state tujuan baru
       (union transisi seluruh anggota himpunan, lalu epsilon-closure).
    3. Ulangi sampai tidak ada himpunan state baru yang ditemukan.
    4. Accept state DFA = semua himpunan yang mengandung minimal satu
       accept state NFA asli.

    Parameter:
        nfa (dict): definisi NFA

    Return:
        dict: berisi DFA hasil konversi + mapping penamaan state
              (untuk keperluan visualisasi & penjelasan)
    """
    transitions = nfa["transitions"]
    alphabet = [s for s in nfa["alphabet"] if s != EPSILON]
    start_state = nfa["start_state"]
    accept_states = set(nfa["accept_states"])

    start_closure = frozenset(epsilon_closure(transitions, {start_state}))

    dfa_states = {start_closure: "D0"}
    dfa_transitions = {}
    queue = [start_closure]
    naming_log = [{"dfa_state": "D0", "nfa_states": sorted(start_closure)}]

    while queue:
        current_set = queue.pop(0)
        current_name = dfa_states[current_set]
        dfa_transitions[current_name] = {}

        for symbol in alphabet:
            next_set = set()
            for nfa_state in current_set:
                next_set.update(transitions.get(nfa_state, {}).get(symbol, []))

            next_set = frozenset(epsilon_closure(transitions, next_set))

            if not next_set:
                # Tidak ada tujuan -> dead state, boleh dilewati (implicit reject)
                continue

            if next_set not in dfa_states:
                new_name = f"D{len(dfa_states)}"
                dfa_states[next_set] = new_name
                queue.append(next_set)
                naming_log.append({"dfa_state": new_name, "nfa_states": sorted(next_set)})

            dfa_transitions[current_name][symbol] = [dfa_states[next_set]]

    dfa_accept_states = [
        name for state_set, name in dfa_states.items()
        if state_set & accept_states
    ]

    result_dfa = {
        "states": list(dfa_states.values()),
        "alphabet": alphabet,
        "transitions": dfa_transitions,
        "start_state": "D0",
        "accept_states": dfa_accept_states
    }

    return {
        "dfa": result_dfa,
        "state_mapping": naming_log
    }


def validate_automaton(automaton, is_dfa=False):
    """
    Melakukan validasi terhadap definisi automaton yang dikirim user,
    agar tidak terjadi error tak terduga saat simulasi.

    Parameter:
        automaton (dict): definisi automaton
        is_dfa (bool): True jika ingin memvalidasi sebagai DFA murni
                       (setiap transisi harus tepat 1 tujuan, tanpa epsilon)

    Return:
        (bool, str): (valid?, pesan_error_jika_ada)
    """
    required_keys = ["states", "alphabet", "transitions", "start_state", "accept_states"]
    for key in required_keys:
        if key not in automaton:
            return False, f"Field wajib '{key}' tidak ditemukan pada definisi automaton."

    if automaton["start_state"] not in automaton["states"]:
        return False, f"Start state '{automaton['start_state']}' tidak ada dalam daftar states."

    for acc in automaton["accept_states"]:
        if acc not in automaton["states"]:
            return False, f"Accept state '{acc}' tidak ada dalam daftar states."

    if is_dfa:
        for state, trans in automaton["transitions"].items():
            for symbol, targets in trans.items():
                if symbol == EPSILON:
                    return False, "DFA tidak boleh memiliki epsilon-transition."
                if len(targets) != 1:
                    return False, (
                        f"DFA tidak valid: state '{state}' dengan simbol '{symbol}' "
                        f"memiliki {len(targets)} tujuan (harus tepat 1)."
                    )

    return True, ""
