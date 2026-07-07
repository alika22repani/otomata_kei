/**
 * main.js
 * ==========
 * Berisi fungsi-fungsi helper yang dipakai bersama di seluruh
 * halaman modul (FSA, Regex, PDA/CFG, Chomsky/CNF), seperti:
 * - Fungsi untuk memanggil API backend (fetch wrapper)
 * - Fungsi untuk menampilkan alert/error
 * - Fungsi untuk menampilkan loading state pada tombol
 */

/**
 * Memanggil endpoint API backend menggunakan fetch, dengan
 * penanganan error yang seragam di seluruh aplikasi.
 *
 * @param {string} url - endpoint API, contoh "/api/fsa/simulate"
 * @param {object} payload - data yang dikirim sebagai JSON body
 * @returns {Promise<object>} - response JSON dari backend
 */
async function callApi(url, payload) {
    try {
        const response = await fetch(url, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        const data = await response.json();
        if (!response.ok || !data.success) {
            throw new Error(data.error || "Terjadi kesalahan pada server.");
        }
        return data;
    } catch (err) {
        throw err;
    }
}

/**
 * Menampilkan pesan error pada elemen alert tertentu.
 * @param {string} elementId - id elemen alert
 * @param {string} message - pesan error yang ditampilkan
 */
function showError(elementId, message) {
    const el = document.getElementById(elementId);
    if (!el) return;
    el.textContent = message;
    el.classList.remove("d-none");
}

/**
 * Menyembunyikan pesan error pada elemen alert tertentu.
 * @param {string} elementId - id elemen alert
 */
function hideError(elementId) {
    const el = document.getElementById(elementId);
    if (!el) return;
    el.classList.add("d-none");
}

/**
 * Mengatur state loading pada tombol (menampilkan spinner
 * dan menonaktifkan tombol sementara proses berjalan).
 * @param {HTMLElement} button - elemen tombol
 * @param {boolean} isLoading - true untuk mulai loading, false untuk selesai
 * @param {string} originalText - teks asli tombol untuk dikembalikan
 */
function setButtonLoading(button, isLoading, originalText) {
    if (isLoading) {
        button.dataset.originalText = button.innerHTML;
        button.innerHTML = `<span class="spin-loader"></span> Memproses...`;
        button.disabled = true;
    } else {
        button.innerHTML = button.dataset.originalText || originalText;
        button.disabled = false;
    }
}

/**
 * Membuat elemen escape HTML sederhana untuk mencegah XSS
 * ketika menampilkan input user secara langsung ke DOM.
 * @param {string} str
 * @returns {string}
 */
function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
}
