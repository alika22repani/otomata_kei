"""
modules/chomsky.py
=====================
Modul ini menangani:
1. Informasi Hierarki Chomsky (Type 0-3) - bersifat edukatif/statis.
2. Konversi CFG -> Chomsky Normal Form (CNF), lengkap dengan
   langkah-langkah (steps) agar bisa dijelaskan ke user.
3. Algoritma CYK (Cocke-Younger-Kasami) untuk mengecek keanggotaan
   string pada grammar yang sudah dalam bentuk CNF, secara efisien
   (kompleksitas O(n^3)).

Struktur CFG yang digunakan sama seperti di modules/pda_cfg.py:
{
    "variables": ["S", "A"],
    "terminals": ["0", "1"],
    "productions": {"S": [["0","A"], ["eps"]], "A": [["1"]]},
    "start_symbol": "S"
}
"""

import copy

EPSILON = "eps"


def _fresh_variable(existing_vars, base="X"):
    """Menghasilkan nama variabel baru yang belum dipakai, misal X0, X1, dst."""
    i = 0
    while f"{base}{i}" in existing_vars:
        i += 1
    new_var = f"{base}{i}"
    existing_vars.add(new_var)
    return new_var


def convert_to_cnf(cfg):
    """
    Mengonversi CFG menjadi Chomsky Normal Form (CNF) melalui 5 langkah
    standar. Setiap langkah dicatat (logged) agar bisa ditampilkan
    step-by-step di frontend untuk keperluan pembelajaran.

    5 Langkah konversi CFG -> CNF:
    1. START   : Tambah start symbol baru S0 -> S_lama (agar start
                 symbol tidak pernah muncul di ruas kanan produksi manapun).
    2. TERM    : Ganti terminal yang bercampur dengan variabel/terminal lain
                 dalam satu produksi (misal A -> aB) menjadi variabel baru
                 yang khusus merepresentasikan terminal tsb.
    3. BIN     : Pecah produksi dengan lebih dari 2 simbol di ruas kanan
                 (misal A -> BCD) menjadi rangkaian produksi biner
                 (A -> BX1, X1 -> CD).
    4. DEL     : Hilangkan epsilon-production (A -> ε), kecuali untuk
                 start symbol jika bahasa memang memuat string kosong.
    5. UNIT    : Hilangkan unit-production (A -> B), dengan menyalin
                 semua produksi B ke A secara langsung.

    Parameter:
        cfg (dict): definisi CFG awal

    Return:
        dict: {
            "cnf": <CFG hasil dalam bentuk CNF>,
            "steps": [ {title, description, productions_snapshot}, ... ]
        }
    """
    steps = []
    variables = set(cfg["variables"])
    terminals = set(cfg["terminals"])
    productions = {k: [list(p) for p in v] for k, v in cfg["productions"].items()}
    start_symbol = cfg["start_symbol"]

    def snapshot():
        """Ambil salinan produksi saat ini untuk dicatat pada log langkah."""
        return {k: [" ".join(p) for p in v] for k, v in productions.items()}

    # ============ LANGKAH 1: START ============
    new_start = _fresh_variable(variables, base="S0")
    if new_start in variables:
        new_start = _fresh_variable(variables, base="S0")
    variables.add(new_start)
    productions[new_start] = [[start_symbol]]
    old_start = start_symbol
    start_symbol = new_start

    steps.append({
        "title": "Langkah 1 - START",
        "description": (
            f"Menambahkan start symbol baru '{new_start}' dengan produksi "
            f"'{new_start} -> {old_start}', agar start symbol tidak pernah "
            f"muncul di ruas kanan produksi manapun."
        ),
        "productions": snapshot()
    })

    # ============ LANGKAH 2: TERM ============
    terminal_var_map = {}
    changed = False
    for var in list(productions.keys()):
        new_rule_list = []
        for prod in productions[var]:
            if len(prod) == 1:
                new_rule_list.append(prod)
                continue
            new_prod = []
            for symbol in prod:
                if symbol in terminals:
                    if symbol not in terminal_var_map:
                        t_var = _fresh_variable(variables, base="T")
                        terminal_var_map[symbol] = t_var
                        productions[t_var] = [[symbol]]
                        changed = True
                    new_prod.append(terminal_var_map[symbol])
                else:
                    new_prod.append(symbol)
            new_rule_list.append(new_prod)
        productions[var] = new_rule_list

    steps.append({
        "title": "Langkah 2 - TERM",
        "description": (
            "Mengganti terminal yang bercampur dengan simbol lain dalam satu "
            "produksi menjadi variabel khusus, sehingga setiap terminal hanya "
            "muncul sendirian dalam produksi bertipe 'A -> a'. "
            f"Variabel baru yang dibuat: {terminal_var_map if terminal_var_map else '(tidak ada perubahan)'}"
        ),
        "productions": snapshot()
    })

    # ============ LANGKAH 3: BIN ============
    # Memecah setiap produksi yang memiliki lebih dari 2 simbol di ruas
    # kanan menjadi rangkaian produksi biner, dengan membuat variabel
    # bantu baru untuk setiap pemecahan.
    productions_bin = {}
    for var, rules in productions.items():
        productions_bin[var] = []
        for prod in rules:
            if len(prod) <= 2:
                productions_bin[var].append(prod)
            else:
                symbols = prod[:]
                left_var = var
                while len(symbols) > 2:
                    new_var = _fresh_variable(variables, base="B")
                    productions_bin.setdefault(left_var, [])
                    productions_bin[left_var].append([symbols[0], new_var])
                    left_var = new_var
                    symbols = symbols[1:]
                productions_bin.setdefault(left_var, [])
                productions_bin[left_var].append(symbols)
    productions = productions_bin

    steps.append({
        "title": "Langkah 3 - BIN",
        "description": (
            "Memecah produksi yang memiliki lebih dari 2 simbol di ruas kanan "
            "menjadi rangkaian produksi biner (setiap produksi hanya boleh "
            "memiliki maksimal 2 simbol di ruas kanan)."
        ),
        "productions": snapshot()
    })

    # ============ LANGKAH 4: DEL (hapus epsilon-production) ============
    nullable = set()
    changed = True
    while changed:
        changed = False
        for var, rules in productions.items():
            for prod in rules:
                if prod == [EPSILON] or all(s in nullable for s in prod):
                    if var not in nullable:
                        nullable.add(var)
                        changed = True

    for var in list(productions.keys()):
        new_rules = set()
        for prod in productions[var]:
            if prod == [EPSILON]:
                continue  # akan dihapus, kecuali start symbol (ditangani terpisah)

            # Cari semua kombinasi menghapus simbol nullable dari produksi
            positions = [i for i, s in enumerate(prod) if s in nullable]
            n = len(positions)
            for mask in range(1 << n):
                new_prod = list(prod)
                to_remove = [positions[j] for j in range(n) if (mask >> j) & 1]
                new_prod = [s for i, s in enumerate(prod) if i not in to_remove]
                if new_prod:
                    new_rules.add(tuple(new_prod))
            new_rules.add(tuple(prod))
        productions[var] = [list(r) for r in new_rules if list(r) != [EPSILON]]
        if not productions[var]:
            productions[var] = [[EPSILON]] if var == start_symbol else []

    # Start symbol boleh tetap punya epsilon jika bahasa asli memuat string kosong
    if old_start in nullable:
        productions[start_symbol].append([EPSILON])

    steps.append({
        "title": "Langkah 4 - DEL",
        "description": (
            "Menghilangkan epsilon-production (A -> ε) dari grammar, kecuali "
            "pada start symbol (jika bahasa memang memuat string kosong). "
            f"Variabel nullable yang ditemukan: {sorted(nullable) if nullable else '(tidak ada)'}"
        ),
        "productions": snapshot()
    })

    # ============ LANGKAH 5: UNIT (hapus unit-production) ============
    def is_unit(prod):
        return len(prod) == 1 and prod[0] in productions

    changed = True
    while changed:
        changed = False
        for var in list(productions.keys()):
            for prod in list(productions[var]):
                if is_unit(prod) and prod[0] != var:
                    target = prod[0]
                    productions[var].remove(prod)
                    for target_prod in productions.get(target, []):
                        if target_prod not in productions[var] and target_prod != [var]:
                            productions[var].append(target_prod)
                    changed = True

    # Bersihkan duplikat & unit-production ke diri sendiri
    for var in productions:
        seen = []
        for prod in productions[var]:
            if prod not in seen and not (len(prod) == 1 and prod[0] == var):
                seen.append(prod)
        productions[var] = seen

    steps.append({
        "title": "Langkah 5 - UNIT",
        "description": (
            "Menghilangkan unit-production (A -> B, di mana B adalah variabel "
            "tunggal) dengan cara menyalin seluruh produksi dari B langsung ke A."
        ),
        "productions": snapshot()
    })

    final_variables = [v for v in productions.keys() if productions[v]]
    cnf_result = {
        "variables": final_variables,
        "terminals": list(terminals),
        "productions": {v: productions[v] for v in final_variables},
        "start_symbol": start_symbol
    }

    return {"cnf": cnf_result, "steps": steps}


def cyk_algorithm(cnf, test_string):
    """
    Mengimplementasikan algoritma CYK (Cocke-Younger-Kasami) untuk
    mengecek apakah sebuah string merupakan anggota bahasa yang
    dihasilkan oleh grammar CNF, dengan kompleksitas O(n^3).

    Grammar HARUS sudah dalam bentuk CNF (setiap produksi berbentuk
    A -> BC atau A -> a) agar algoritma ini bekerja dengan benar.

    Algoritma:
    1. Buat tabel segitiga table[i][j] = himpunan variabel yang bisa
       menurunkan substring sepanjang j dimulai dari index i.
    2. Isi diagonal (substring panjang 1) berdasarkan produksi A -> a.
    3. Isi sisanya (substring panjang > 1) dengan mencoba semua
       kemungkinan pemisahan (split) menjadi 2 bagian, cek produksi
       A -> BC di mana B menurunkan bagian kiri dan C menurunkan
       bagian kanan.
    4. String diterima jika start_symbol ada di table[0][n].

    Parameter:
        cnf (dict): grammar dalam bentuk CNF
        test_string (str): string yang diuji

    Return:
        dict: hasil (accepted, tabel CYK untuk visualisasi)
    """
    n = len(test_string)
    if n == 0:
        # Kasus khusus: string kosong, cek apakah start_symbol punya produksi epsilon
        has_epsilon = [EPSILON] in cnf["productions"].get(cnf["start_symbol"], [])
        return {
            "accepted": has_epsilon,
            "table": [],
            "reason": "String kosong diterima jika start symbol memiliki produksi epsilon."
        }

    # table[length][start] = set of variables
    table = [[set() for _ in range(n)] for _ in range(n + 1)]

    # Langkah 2: isi diagonal (substring panjang 1)
    for i in range(n):
        char = test_string[i]
        for var, rules in cnf["productions"].items():
            for prod in rules:
                if len(prod) == 1 and prod[0] == char:
                    table[1][i].add(var)

    # Langkah 3: isi untuk panjang substring 2..n
    for length in range(2, n + 1):
        for start in range(0, n - length + 1):
            for split in range(1, length):
                left_vars = table[split][start]
                right_vars = table[length - split][start + split]
                if not left_vars or not right_vars:
                    continue
                for var, rules in cnf["productions"].items():
                    for prod in rules:
                        if len(prod) == 2 and prod[0] in left_vars and prod[1] in right_vars:
                            table[length][start].add(var)

    accepted = cnf["start_symbol"] in table[n][0]

    # Format tabel untuk ditampilkan di frontend (list of list of list)
    readable_table = [
        [sorted(cell) for cell in row] for row in table
    ]

    return {
        "accepted": accepted,
        "table": readable_table,
        "reason": (
            f"String '{test_string}' DITERIMA karena start symbol "
            f"'{cnf['start_symbol']}' ditemukan pada table[{n}][0]."
            if accepted else
            f"String '{test_string}' DITOLAK karena start symbol "
            f"'{cnf['start_symbol']}' TIDAK ditemukan pada table[{n}][0]."
        )
    }


CHOMSKY_HIERARCHY_INFO = [
    {
        "type": "Type 0",
        "name": "Unrestricted Grammar / Recursively Enumerable",
        "machine": "Turing Machine",
        "description": "Tidak ada batasan bentuk aturan produksi. Ini adalah kelas bahasa paling umum/kuat.",
        "rule_form": "α -> β (α mengandung minimal 1 variabel, β bebas)"
    },
    {
        "type": "Type 1",
        "name": "Context-Sensitive Grammar",
        "machine": "Linear Bounded Automaton",
        "description": "Aturan produksi tidak boleh mengurangi panjang string (panjang ruas kanan >= ruas kiri).",
        "rule_form": "αAβ -> αγβ (dengan γ tidak boleh kosong)"
    },
    {
        "type": "Type 2",
        "name": "Context-Free Grammar",
        "machine": "Pushdown Automaton",
        "description": "Ruas kiri produksi harus berupa 1 variabel tunggal. Ini adalah jenis grammar yang dipakai pada modul CFG & PDA.",
        "rule_form": "A -> γ"
    },
    {
        "type": "Type 3",
        "name": "Regular Grammar",
        "machine": "Finite Automaton (DFA/NFA)",
        "description": "Bentuk paling sederhana/terbatas. Setara dengan Regular Expression dan FSA.",
        "rule_form": "A -> aB atau A -> a (right-linear)"
    }
]
