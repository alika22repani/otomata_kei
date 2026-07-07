"""
app.py
========
File utama aplikasi Flask untuk Capstone Project Teori Bahasa dan Otomata.

Aplikasi ini terdiri dari 4 modul utama yang dapat diakses melalui
halaman web (rendered via Jinja2 templates) dan diproses melalui
REST API (endpoint /api/...) yang dipanggil oleh JavaScript (fetch)
di sisi frontend.

Struktur routing:
- "/"                       -> Halaman utama (landing page)
- "/fsa"                    -> Halaman Modul 1: Finite State Automata
- "/regex"                  -> Halaman Modul 2: Regular Expression
- "/pda-cfg"                -> Halaman Modul 3: PDA & CFG
- "/chomsky"                -> Halaman Modul 4: Hierarki Chomsky & CNF

- "/api/fsa/simulate"       -> [POST] simulasi DFA/NFA
- "/api/fsa/nfa-to-dfa"     -> [POST] konversi NFA ke DFA
- "/api/regex/test"         -> [POST] uji string terhadap regex (via NFA)
- "/api/pda/simulate"       -> [POST] simulasi PDA
- "/api/cfg/derive"         -> [POST] derivasi CFG untuk sebuah string
- "/api/cnf/convert"        -> [POST] konversi CFG ke CNF (step-by-step)
- "/api/cnf/cyk"            -> [POST] cek keanggotaan string via algoritma CYK
"""

from flask import Flask, render_template, request, jsonify

from modules.fsa import simulate_dfa, simulate_nfa, nfa_to_dfa, validate_automaton
from modules.regex_module import test_regex
from modules.pda_cfg import simulate_pda, derive_string
from modules.chomsky import convert_to_cnf, cyk_algorithm, CHOMSKY_HIERARCHY_INFO

app = Flask(__name__)


# =======================================================
# ROUTING HALAMAN (VIEW)
# =======================================================

@app.route("/")
def index():
    """Halaman utama / landing page yang merangkum seluruh 4 modul."""
    return render_template("index.html")


@app.route("/fsa")
def fsa_page():
    """Halaman Modul 1: Finite State Automata (DFA/NFA)."""
    return render_template("fsa.html")


@app.route("/regex")
def regex_page():
    """Halaman Modul 2: Regular Expression."""
    return render_template("regex.html")


@app.route("/pda-cfg")
def pda_cfg_page():
    """Halaman Modul 3: Pushdown Automata & Context-Free Grammar."""
    return render_template("pda.html")


@app.route("/chomsky")
def chomsky_page():
    """Halaman Modul 4: Hierarki Chomsky & Chomsky Normal Form."""
    return render_template("chomsky.html", hierarchy=CHOMSKY_HIERARCHY_INFO)


# =======================================================
# API ENDPOINT: MODUL 1 - FSA (DFA/NFA)
# =======================================================

@app.route("/api/fsa/simulate", methods=["POST"])
def api_fsa_simulate():
    """
    Menerima definisi automaton (DFA atau NFA) beserta string uji,
    lalu mengembalikan hasil simulasi dalam format JSON.

    Body request (JSON):
    {
        "automaton_type": "dfa" | "nfa",
        "automaton": { ... definisi automaton ... },
        "test_string": "0101"
    }
    """
    data = request.get_json()
    automaton_type = data.get("automaton_type", "dfa")
    automaton = data.get("automaton")
    test_string = data.get("test_string", "")

    is_dfa = automaton_type == "dfa"
    valid, error_msg = validate_automaton(automaton, is_dfa=is_dfa)
    if not valid:
        return jsonify({"success": False, "error": error_msg}), 400

    try:
        if is_dfa:
            result = simulate_dfa(automaton, test_string)
        else:
            result = simulate_nfa(automaton, test_string)
        return jsonify({"success": True, "result": result})
    except Exception as e:
        return jsonify({"success": False, "error": f"Terjadi kesalahan saat simulasi: {str(e)}"}), 500


@app.route("/api/fsa/nfa-to-dfa", methods=["POST"])
def api_nfa_to_dfa():
    """
    Menerima definisi NFA dan mengembalikan hasil konversinya
    menjadi DFA menggunakan algoritma subset construction.

    Body request (JSON):
    {
        "automaton": { ... definisi NFA ... }
    }
    """
    data = request.get_json()
    nfa = data.get("automaton")

    valid, error_msg = validate_automaton(nfa, is_dfa=False)
    if not valid:
        return jsonify({"success": False, "error": error_msg}), 400

    try:
        result = nfa_to_dfa(nfa)
        return jsonify({"success": True, "result": result})
    except Exception as e:
        return jsonify({"success": False, "error": f"Terjadi kesalahan saat konversi: {str(e)}"}), 500


# =======================================================
# API ENDPOINT: MODUL 2 - REGULAR EXPRESSION
# =======================================================

@app.route("/api/regex/test", methods=["POST"])
def api_regex_test():
    """
    Menerima pola regex dan string uji, lalu mengonversi regex
    menjadi NFA (Thompson's Construction) dan mensimulasikannya.

    Body request (JSON):
    {
        "regex": "(0|1)*01",
        "test_string": "1101"
    }
    """
    data = request.get_json()
    regex = data.get("regex", "")
    test_string = data.get("test_string", "")

    if not regex:
        return jsonify({"success": False, "error": "Regex tidak boleh kosong."}), 400

    try:
        result = test_regex(regex, test_string)
        return jsonify({"success": True, "result": result})
    except Exception as e:
        return jsonify({"success": False, "error": f"Regex tidak valid atau terjadi kesalahan: {str(e)}"}), 500


# =======================================================
# API ENDPOINT: MODUL 3 - PDA & CFG
# =======================================================

@app.route("/api/pda/simulate", methods=["POST"])
def api_pda_simulate():
    """
    Menerima definisi PDA beserta string uji, lalu mengembalikan
    hasil simulasi (accepted/rejected + trace konfigurasi).

    Body request (JSON):
    {
        "pda": { ... definisi PDA ... },
        "test_string": "0011"
    }
    """
    data = request.get_json()
    pda = data.get("pda")
    test_string = data.get("test_string", "")

    required_keys = ["states", "input_alphabet", "stack_alphabet", "transitions",
                      "start_state", "start_stack_symbol", "accept_states"]
    for key in required_keys:
        if key not in pda:
            return jsonify({"success": False, "error": f"Field wajib '{key}' tidak ditemukan pada definisi PDA."}), 400

    try:
        result = simulate_pda(pda, test_string)
        return jsonify({"success": True, "result": result})
    except Exception as e:
        return jsonify({"success": False, "error": f"Terjadi kesalahan saat simulasi PDA: {str(e)}"}), 500


@app.route("/api/cfg/derive", methods=["POST"])
def api_cfg_derive():
    """
    Menerima definisi CFG beserta string target, lalu mencoba
    menemukan derivasi (leftmost derivation) yang menghasilkan
    string tersebut.

    Body request (JSON):
    {
        "cfg": { ... definisi CFG ... },
        "test_string": "0011"
    }
    """
    data = request.get_json()
    cfg = data.get("cfg")
    test_string = data.get("test_string", "")

    required_keys = ["variables", "terminals", "productions", "start_symbol"]
    for key in required_keys:
        if key not in cfg:
            return jsonify({"success": False, "error": f"Field wajib '{key}' tidak ditemukan pada definisi CFG."}), 400

    try:
        result = derive_string(cfg, test_string)
        return jsonify({"success": True, "result": result})
    except Exception as e:
        return jsonify({"success": False, "error": f"Terjadi kesalahan saat derivasi CFG: {str(e)}"}), 500


# =======================================================
# API ENDPOINT: MODUL 4 - HIERARKI CHOMSKY & CNF
# =======================================================

@app.route("/api/cnf/convert", methods=["POST"])
def api_cnf_convert():
    """
    Menerima definisi CFG dan mengonversinya menjadi Chomsky Normal
    Form (CNF), lengkap dengan log langkah-langkah konversi
    (START, TERM, BIN, DEL, UNIT).

    Body request (JSON):
    {
        "cfg": { ... definisi CFG ... }
    }
    """
    data = request.get_json()
    cfg = data.get("cfg")

    required_keys = ["variables", "terminals", "productions", "start_symbol"]
    for key in required_keys:
        if key not in cfg:
            return jsonify({"success": False, "error": f"Field wajib '{key}' tidak ditemukan pada definisi CFG."}), 400

    try:
        result = convert_to_cnf(cfg)
        return jsonify({"success": True, "result": result})
    except Exception as e:
        return jsonify({"success": False, "error": f"Terjadi kesalahan saat konversi CNF: {str(e)}"}), 500


@app.route("/api/cnf/cyk", methods=["POST"])
def api_cnf_cyk():
    """
    Menerima grammar dalam bentuk CNF beserta string uji, lalu
    mengecek keanggotaan string tersebut menggunakan algoritma CYK.

    Body request (JSON):
    {
        "cnf": { ... grammar dalam bentuk CNF ... },
        "test_string": "aab"
    }
    """
    data = request.get_json()
    cnf = data.get("cnf")
    test_string = data.get("test_string", "")

    try:
        result = cyk_algorithm(cnf, test_string)
        return jsonify({"success": True, "result": result})
    except Exception as e:
        return jsonify({"success": False, "error": f"Terjadi kesalahan saat menjalankan CYK: {str(e)}"}), 500


# =======================================================
# ERROR HANDLERS
# =======================================================

@app.errorhandler(404)
def page_not_found(e):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
