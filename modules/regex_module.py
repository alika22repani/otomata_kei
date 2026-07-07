"""
modules/regex_module.py
=========================
Modul ini menangani Regular Expression (Regex) dan konversinya
menjadi NFA menggunakan Thompson's Construction, lalu menguji
apakah suatu string sesuai dengan pola regex tersebut.

Sintaks regex yang didukung (subset sederhana untuk keperluan edukasi):
    - simbol tunggal          : a, b, 0, 1, dst
    - konkatenasi             : ab   (a diikuti b)
    - union / OR              : a|b  (a ATAU b)
    - kleene star             : a*   (nol atau lebih pengulangan a)
    - kleene plus             : a+   (satu atau lebih pengulangan a)
    - opsional                : a?   (nol atau satu a)
    - grouping / kurung       : (ab|c)*

Alur proses:
1. Tokenisasi & penyisipan operator konkatenasi eksplisit
2. Konversi infix -> postfix (Shunting Yard Algorithm)
3. Konversi postfix -> NFA (Thompson's Construction)
4. Simulasi NFA terhadap string uji (reuse dari modules/fsa.py)
"""

from modules.fsa import epsilon_closure, EPSILON

_state_counter = 0


def _new_state():
    """Menghasilkan nama state baru yang unik, contoh: 's0', 's1', dst."""
    global _state_counter
    name = f"s{_state_counter}"
    _state_counter += 1
    return name


def _reset_counter():
    global _state_counter
    _state_counter = 0


def _add_concat_operator(regex):
    """
    Menyisipkan operator konkatenasi eksplisit '.' ke dalam regex.

    Contoh: "ab*c" -> "a.b*.c"
    Ini diperlukan karena regex biasanya tidak menuliskan operator
    konkatenasi secara eksplisit, padahal untuk parsing kita butuh
    operator itu ada agar Shunting Yard bisa bekerja dengan benar.
    """
    output = []
    for i, char in enumerate(regex):
        output.append(char)
        if i + 1 < len(regex):
            current, nxt = char, regex[i + 1]
            # Sisipkan '.' jika: current bukan '(' atau '|'
            # DAN next bukan ')' , '|' , '*' , '+' , '?'
            if (current not in "(|") and (nxt not in ")|*+?"):
                output.append(".")
    return "".join(output)


def _to_postfix(regex):
    """
    Mengonversi regex infix menjadi bentuk postfix menggunakan
    Shunting Yard Algorithm, agar mudah diproses menjadi NFA
    secara bertahap (stack-based).

    Precedence operator (dari rendah ke tinggi):
        |  (union)          -> precedence 1
        .  (konkatenasi)    -> precedence 2
        * + ?  (unary)      -> precedence 3
    """
    precedence = {"|": 1, ".": 2, "*": 3, "+": 3, "?": 3}
    output = []
    stack = []

    for char in regex:
        if char == "(":
            stack.append(char)
        elif char == ")":
            while stack and stack[-1] != "(":
                output.append(stack.pop())
            stack.pop()  # buang '('
        elif char in precedence:
            while (stack and stack[-1] != "(" and
                   precedence.get(stack[-1], 0) >= precedence[char]):
                output.append(stack.pop())
            stack.append(char)
        else:
            # simbol biasa (huruf/angka)
            output.append(char)

    while stack:
        output.append(stack.pop())

    return output


def _thompson_symbol(symbol):
    """Membuat fragmen NFA dasar untuk satu simbol tunggal."""
    start, end = _new_state(), _new_state()
    fragment = {
        "states": [start, end],
        "transitions": {start: {symbol: [end]}},
        "start": start,
        "accept": end
    }
    return fragment


def _thompson_concat(f1, f2):
    """Menggabungkan dua fragmen NFA secara berurutan (konkatenasi)."""
    transitions = {**f1["transitions"]}
    for state, trans in f2["transitions"].items():
        transitions[state] = trans

    # Hubungkan accept state f1 ke start state f2 via epsilon
    transitions.setdefault(f1["accept"], {})
    transitions[f1["accept"]].setdefault(EPSILON, [])
    transitions[f1["accept"]][EPSILON].append(f2["start"])

    return {
        "states": f1["states"] + f2["states"],
        "transitions": transitions,
        "start": f1["start"],
        "accept": f2["accept"]
    }


def _thompson_union(f1, f2):
    """Menggabungkan dua fragmen NFA sebagai pilihan (union / OR)."""
    start, end = _new_state(), _new_state()
    transitions = {**f1["transitions"], **f2["transitions"]}

    transitions.setdefault(start, {})
    transitions[start][EPSILON] = [f1["start"], f2["start"]]

    for accept_state in (f1["accept"], f2["accept"]):
        transitions.setdefault(accept_state, {})
        transitions[accept_state].setdefault(EPSILON, [])
        transitions[accept_state][EPSILON].append(end)

    return {
        "states": f1["states"] + f2["states"] + [start, end],
        "transitions": transitions,
        "start": start,
        "accept": end
    }


def _thompson_star(f):
    """Menerapkan operator Kleene Star (*) pada sebuah fragmen NFA."""
    start, end = _new_state(), _new_state()
    transitions = {**f["transitions"]}

    transitions.setdefault(start, {})
    transitions[start][EPSILON] = [f["start"], end]

    transitions.setdefault(f["accept"], {})
    transitions[f["accept"]].setdefault(EPSILON, [])
    transitions[f["accept"]][EPSILON] += [f["start"], end]

    return {
        "states": f["states"] + [start, end],
        "transitions": transitions,
        "start": start,
        "accept": end
    }


def _thompson_plus(f):
    """Menerapkan operator Kleene Plus (+): satu atau lebih pengulangan."""
    star = _thompson_star({
        "states": list(f["states"]),
        "transitions": {k: {sk: list(sv) for sk, sv in v.items()} for k, v in f["transitions"].items()},
        "start": _new_state(),
        "accept": f["accept"]
    })
    # a+ setara dengan a.a*
    fresh_copy_start = star["start"]
    star["transitions"].setdefault(fresh_copy_start, {})
    star["transitions"][fresh_copy_start][EPSILON] = [f["start"]]
    return _thompson_concat(f, star)


def _thompson_optional(f):
    """Menerapkan operator opsional (?): nol atau satu kemunculan."""
    start, end = _new_state(), _new_state()
    transitions = {**f["transitions"]}
    transitions.setdefault(start, {})
    transitions[start][EPSILON] = [f["start"], end]
    transitions.setdefault(f["accept"], {})
    transitions[f["accept"]].setdefault(EPSILON, [])
    transitions[f["accept"]][EPSILON].append(end)

    return {
        "states": f["states"] + [start, end],
        "transitions": transitions,
        "start": start,
        "accept": end
    }


def regex_to_nfa(regex):
    """
    Fungsi utama: mengonversi regex menjadi NFA lengkap
    menggunakan Thompson's Construction.

    Parameter:
        regex (str): regular expression, contoh "(0|1)*01"

    Return:
        dict: automaton NFA siap disimulasikan (format sama seperti
              di modules/fsa.py), plus 'postfix' untuk keperluan
              penjelasan langkah-langkah di frontend.
    """
    _reset_counter()

    if regex == "":
        # Regex kosong -> hanya menerima string kosong (epsilon)
        start, end = _new_state(), _new_state()
        fragment = {
            "states": [start, end],
            "transitions": {start: {EPSILON: [end]}},
            "start": start,
            "accept": end
        }
    else:
        clean_regex = _add_concat_operator(regex)
        postfix = _to_postfix(clean_regex)

        stack = []
        for token in postfix:
            if token == "*":
                stack.append(_thompson_star(stack.pop()))
            elif token == "+":
                stack.append(_thompson_plus(stack.pop()))
            elif token == "?":
                stack.append(_thompson_optional(stack.pop()))
            elif token == ".":
                f2 = stack.pop()
                f1 = stack.pop()
                stack.append(_thompson_concat(f1, f2))
            elif token == "|":
                f2 = stack.pop()
                f1 = stack.pop()
                stack.append(_thompson_union(f1, f2))
            else:
                stack.append(_thompson_symbol(token))

        fragment = stack.pop()

    alphabet = sorted(set(ch for ch in regex if ch not in "()|*+?"))

    nfa = {
        "states": fragment["states"],
        "alphabet": alphabet,
        "transitions": fragment["transitions"],
        "start_state": fragment["start"],
        "accept_states": [fragment["accept"]]
    }

    return {
        "nfa": nfa,
        "postfix": " ".join(_to_postfix(_add_concat_operator(regex))) if regex else ""
    }


def test_regex(regex, test_string):
    """
    Menguji apakah sebuah string sesuai dengan pola regex,
    dengan cara mengonversi regex menjadi NFA lalu mensimulasikannya.

    Parameter:
        regex (str): pola regex
        test_string (str): string yang akan diuji

    Return:
        dict: hasil konversi (NFA) + hasil simulasi (accepted/rejected)
    """
    from modules.fsa import simulate_nfa

    conversion = regex_to_nfa(regex)
    nfa = conversion["nfa"]
    sim_result = simulate_nfa(nfa, test_string)

    return {
        "nfa": nfa,
        "postfix": conversion["postfix"],
        "simulation": sim_result
    }
