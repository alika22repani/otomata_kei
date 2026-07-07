"""
modules/pda_cfg.py
=====================
Modul ini menangani dua hal yang saling terkait secara teori:

1. Pushdown Automata (PDA) - mesin FSA + stack, digunakan untuk
   mengenali Context-Free Language.
2. Context-Free Grammar (CFG) - himpunan aturan produksi untuk
   men-generate string dalam suatu bahasa context-free.

=== Struktur data PDA ===
{
    "states": ["q0", "q1", "q2"],
    "input_alphabet": ["0", "1"],
    "stack_alphabet": ["Z", "X"],
    "transitions": [
        {"from": "q0", "input": "0", "pop": "Z", "to": "q0", "push": ["X", "Z"]},
        {"from": "q0", "input": "0", "pop": "X", "to": "q0", "push": ["X", "X"]},
        {"from": "q0", "input": "1", "pop": "X", "to": "q1", "push": []},
        {"from": "q1", "input": "1", "pop": "X", "to": "q1", "push": []},
        {"from": "q1", "input": "eps", "pop": "Z", "to": "q2", "push": ["Z"]}
    ],
    "start_state": "q0",
    "start_stack_symbol": "Z",
    "accept_states": ["q2"]
}
Catatan: "push": ["X", "Z"] artinya push Z dahulu baru X (X berada di atas / top of stack).
Kita definisikan urutan list = urutan push, elemen TERAKHIR dalam list
menjadi TOP OF STACK.

=== Struktur data CFG ===
{
    "variables": ["S"],
    "terminals": ["0", "1"],
    "productions": {
        "S": [["0", "S", "1"], ["eps"]]
    },
    "start_symbol": "S"
}
"""

EPSILON = "eps"
MAX_DEPTH = 60  # batas kedalaman rekursi agar tidak infinite loop


def simulate_pda(pda, test_string):
    """
    Mensimulasikan PDA terhadap sebuah string input menggunakan
    algoritma BFS (breadth-first search) pada seluruh kemungkinan
    konfigurasi (state, sisa_input, isi_stack), karena PDA pada
    umumnya non-deterministik.

    Sebuah "konfigurasi" (configuration) merepresentasikan:
        (state_saat_ini, posisi_dalam_input, isi_stack)

    String DITERIMA jika ada satu jalur yang berhasil membaca
    seluruh input dan berhenti pada accepting state (acceptance by
    final state).

    Parameter:
        pda (dict): definisi PDA
        test_string (str): string input yang diuji

    Return:
        dict: hasil simulasi (accepted, jejak/trace jalur yang berhasil
              atau info kegagalan)
    """
    transitions = pda["transitions"]
    start_state = pda["start_state"]
    start_stack = [pda["start_stack_symbol"]]
    accept_states = set(pda["accept_states"])

    # Konfigurasi awal: (state, index posisi baca input, stack, trace_path)
    initial = (start_state, 0, tuple(start_stack), [{
        "state": start_state, "remaining_input": test_string, "stack": list(start_stack), "action": "start"
    }])

    queue = [initial]
    visited = set()
    explored_configs = 0

    while queue and explored_configs < 20000:
        state, pos, stack, path = queue.pop(0)
        explored_configs += 1

        config_key = (state, pos, stack)
        if config_key in visited:
            continue
        visited.add(config_key)

        # Cek apakah sudah mencapai kondisi diterima
        if pos == len(test_string) and state in accept_states:
            return {
                "accepted": True,
                "trace": path,
                "reason": f"String diterima: seluruh input terbaca dan berhenti di accepting state '{state}'."
            }

        current_symbol = test_string[pos] if pos < len(test_string) else None
        top_stack = stack[-1] if stack else None

        for rule in transitions:
            if rule["from"] != state:
                continue
            if rule["pop"] != top_stack:
                continue

            # Transisi dengan membaca input simbol
            if rule["input"] != EPSILON:
                if current_symbol is None or rule["input"] != current_symbol:
                    continue
                new_pos = pos + 1
            else:
                new_pos = pos  # transisi epsilon: tidak membaca input

            new_stack = list(stack[:-1]) + list(rule["push"])

            step_desc = {
                "state": rule["to"],
                "read": rule["input"] if rule["input"] != EPSILON else "ε",
                "popped": rule["pop"],
                "pushed": rule["push"] if rule["push"] else ["ε"],
                "stack_after": list(new_stack),
                "remaining_input": test_string[new_pos:]
            }

            new_path = path + [step_desc]
            new_config = (rule["to"], new_pos, tuple(new_stack))

            if new_config not in visited:
                queue.append((rule["to"], new_pos, tuple(new_stack), new_path))

    return {
        "accepted": False,
        "trace": [],
        "reason": "String ditolak: tidak ditemukan jalur PDA yang berhasil membaca "
                  "seluruh input dan berhenti pada accepting state."
    }


def _derive_bfs(cfg, target_string, max_steps=15000):
    """
    Mencari derivasi (rangkaian penurunan) yang menghasilkan target_string
    dari start_symbol CFG, menggunakan pendekatan BFS pada rewriting
    leftmost-derivation.

    Ini adalah pendekatan brute-force yang cocok untuk grammar kecil
    (skala tugas kuliah), BUKAN algoritma parsing efisien seperti CYK/Earley.
    Untuk pengecekan keanggotaan yang efisien pada CNF, gunakan modul
    modules/chomsky.py yang mengimplementasikan algoritma CYK.

    Parameter:
        cfg (dict): definisi CFG
        target_string (str): string target yang ingin diturunkan
        max_steps (int): batas maksimum eksplorasi agar tidak infinite loop

    Return:
        list atau None: daftar langkah derivasi (list of strings) jika
                         ditemukan, atau None jika tidak ditemukan dalam
                         batas eksplorasi
    """
    variables = set(cfg["variables"])
    productions = cfg["productions"]
    start = cfg["start_symbol"]
    target_len = len(target_string)

    # Setiap "sentential form" direpresentasikan sebagai tuple simbol
    initial_form = (start,)
    queue = [(initial_form, [initial_form])]
    visited = {initial_form}
    steps_explored = 0

    while queue and steps_explored < max_steps:
        form, path = queue.pop(0)
        steps_explored += 1

        # Hitung jumlah terminal minimum di form ini (untuk pruning kasar)
        terminal_len = sum(1 for s in form if s not in variables)
        if terminal_len > target_len:
            continue  # sudah melebihi panjang target, tidak mungkin cocok

        # Cek apakah form sudah semua terminal
        if all(s not in variables for s in form):
            candidate = "".join(s for s in form if s != EPSILON)
            if candidate == target_string:
                return path
            continue

        # Cari variabel PALING KIRI untuk diturunkan (leftmost derivation)
        for idx, symbol in enumerate(form):
            if symbol in variables:
                for production in productions.get(symbol, []):
                    new_form = form[:idx] + tuple(production) + form[idx + 1:]
                    # Buang epsilon dari representasi (epsilon = string kosong)
                    new_form_clean = tuple(s for s in new_form if s != EPSILON) or (EPSILON,)

                    if new_form_clean not in visited:
                        visited.add(new_form_clean)
                        queue.append((new_form_clean, path + [new_form_clean]))
                break  # hanya proses variabel paling kiri, lalu lanjut ke form berikutnya

    return None


def derive_string(cfg, target_string):
    """
    Fungsi utama untuk mencoba menurunkan (derive) target_string dari CFG.

    Parameter:
        cfg (dict): definisi CFG
        target_string (str): string yang ingin diuji keanggotaannya

    Return:
        dict: hasil berupa status ditemukan/tidak + langkah-langkah derivasi
              dalam format yang mudah ditampilkan di frontend
    """
    derivation = _derive_bfs(cfg, target_string)

    if derivation is None:
        return {
            "found": False,
            "steps": [],
            "reason": (
                f"Tidak ditemukan derivasi yang menghasilkan string "
                f"'{target_string}' dalam batas eksplorasi. String kemungkinan "
                f"BUKAN anggota bahasa yang dihasilkan grammar ini."
            )
        }

    readable_steps = []
    for form in derivation:
        readable_steps.append("".join(form) if form != (EPSILON,) else "ε")

    return {
        "found": True,
        "steps": readable_steps,
        "reason": f"Berhasil menurunkan string '{target_string}' dalam {len(readable_steps) - 1} langkah."
    }
