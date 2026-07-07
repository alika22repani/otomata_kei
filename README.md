# AutomataLab — Capstone Project Teori Bahasa dan Otomata

Aplikasi web interaktif untuk mempelajari, mensimulasikan, dan memvisualisasikan
konsep-konsep Teori Bahasa dan Otomata, dibangun dengan **Flask** (backend) dan
**Bootstrap 5 + vis-network** (frontend).

## Fitur / Modul

1. **Finite State Automata (FSA)** — simulasi DFA & NFA, konversi NFA → DFA (subset construction), visualisasi state diagram interaktif.
2. **Regular Expression** — konversi regex → NFA (Thompson's Construction), uji kecocokan string.
3. **Pushdown Automata (PDA) & Context-Free Grammar (CFG)** — simulasi PDA dengan stack trace, derivasi string dari CFG (leftmost derivation).
4. **Hierarki Chomsky & Chomsky Normal Form (CNF)** — tabel hierarki Chomsky, konversi CFG → CNF step-by-step (START, TERM, BIN, DEL, UNIT), pengecekan keanggotaan string via algoritma CYK.

## Struktur Folder

```
automata-capstone/
├── app.py                  # Entry point Flask + seluruh routing & API
├── requirements.txt
├── modules/
│   ├── fsa.py               # Algoritma DFA/NFA + subset construction
│   ├── regex_module.py      # Thompson's Construction (regex -> NFA)
│   ├── pda_cfg.py            # Simulasi PDA + derivasi CFG
│   └── chomsky.py            # Konversi CNF + algoritma CYK
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── fsa.html
│   ├── regex.html
│   ├── pda.html
│   └── chomsky.html
└── static/
    ├── css/style.css
    └── js/main.js
```

## Cara Menjalankan

```bash
# 1. Buat virtual environment (opsional tapi disarankan)
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Jalankan aplikasi
python app.py

# 4. Buka browser
http://localhost:5000
```

## Teknologi yang Digunakan

- **Backend:** Python, Flask
- **Frontend:** HTML5, CSS3, Bootstrap 5, Bootstrap Icons, JavaScript (vanilla, fetch API)
- **Visualisasi:** vis-network (state diagram interaktif)

## Algoritma yang Diimplementasikan

| Modul | Algoritma |
|---|---|
| FSA | Simulasi DFA (deterministic step), Simulasi NFA (epsilon-closure + BFS), Subset Construction (NFA→DFA) |
| Regex | Shunting Yard Algorithm (infix→postfix), Thompson's Construction (regex→NFA) |
| PDA | Simulasi PDA non-deterministik (BFS pada konfigurasi state-input-stack) |
| CFG | Leftmost derivation search (BFS pada sentential form) |
| CNF | Algoritma konversi CNF 5 langkah (START, TERM, BIN, DEL, UNIT) |
| CYK | Cocke-Younger-Kasami (dynamic programming, O(n³)) untuk cek keanggotaan string pada CNF |

## Catatan Deployment

Untuk deployment ke server produksi (misalnya VPS dengan domain `.my.id`),
gunakan WSGI server seperti **Gunicorn** di belakang **Nginx**, bukan
development server bawaan Flask (`app.run()`). Contoh:

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

## Lisensi

Project ini dibuat untuk keperluan akademik (Capstone Project mata kuliah
Teori Bahasa dan Otomata).
