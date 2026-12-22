import ast
import operator
import re

# Operasi yang boleh dihitung. Selain ini (nama variabel, fungsi, dll.) ditolak.
_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

def _hitung(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        kiri, kanan = _hitung(node.left), _hitung(node.right)
        if isinstance(node.op, ast.Pow) and abs(kanan) > 10:
            raise ValueError("pangkat terlalu besar")
        return _OPS[type(node.op)](kiri, kanan)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_hitung(node.operand))
    raise ValueError("bukan rumus angka")


def format_angka(x):
    if abs(x - round(x)) < 1e-9:
        return str(int(round(x)))
    return f"{x:.4f}".rstrip("0").rstrip(".")


def coba_hitung(teks):
    """Kalau teks berakhir dengan '<rumus angka> = ', kembalikan hasilnya sebagai string.

    Contoh: 'Plug in 13: 15 * 13 + 25 = '  ->  '220'
            '3x - 2 + 131 = '              ->  None (ada variabel x, ini persamaan, bukan hitungan)
    """
    if not teks.endswith("= "):
        return None
    sebelum = teks[:-2]
    sebelum = sebelum.split(". ")[-1]  # hanya kalimat terakhir

    m = re.search(r"[0-9.\s+\-*/()^]+$", sebelum)
    if not m:
        return None
    rumus = m.group().strip()
    # rumus harus diawali angka, "(" atau tanda minus yang menempel ("-18").
    # '3x - 2 + 131' -> yang tertangkap '- 2 + 131' -> ditolak, karena itu persamaan
    # dengan variabel x, bukan hitungan biasa.
    if not re.match(r"(\d|\(|-[\d(])", rumus):
        return None
    # angka tidak boleh menempel ke huruf di depannya (misalnya 'x2')
    awal = m.start() + len(m.group()) - len(m.group().lstrip())
    if awal > 0 and sebelum[awal - 1].isalnum():
        return None
    if not re.search(r"\d", rumus) or not re.search(r"\d\s*[+\-*/^]\s*[\d(\-]|\)\s*[+\-*/^]", rumus):
        return None  # harus ada operasi, bukan sekadar satu angka
    try:
        hasil = _hitung(ast.parse(rumus.replace("^", "**"), mode="eval").body)
    except Exception:
        return None
    return format_angka(hasil)


# angka yang baru selesai ditulis model setelah "= ", diikuti tanda akhir (". ", ",", ";", atau spasi+huruf)
_ANGKA_SELESAI = re.compile(r"= (-?\d[\d./]*?)(\.\s|,|;|\s[A-Za-z])$")


def _nilai(teks):
    return _hitung(ast.parse(teks.replace("^", "**"), mode="eval").body)


def sama(a, b):
    try:
        x, y = _nilai(a), _nilai(b)
        return abs(x - y) <= 1e-3 * max(1, abs(x))
    except Exception:
        return a == b


def koreksi(teks, fungsi=None):
    """Dipanggil setiap model menulis satu karakter.

    Kalau model baru saja menulis '<rumus> = <angka>' dan angkanya salah,
    kembalikan teks yang sudah dibetulkan. Kalau tidak ada yang perlu dibetulkan, kembalikan None.
    """
    m = _ANGKA_SELESAI.search(teks)
    if not m:
        return None
    if m.group(1).endswith("."):
        return None  # sudah dicek saat titiknya ditulis
    awalan = teks[: m.start(1)]  # berakhir dengan "= "
    benar = coba_hitung(awalan)
    if benar is None and fungsi:  # BARU: coba juga sebagai pemanggilan fungsi, misalnya "g(3) = "
        benar = coba_hitung_fungsi(awalan, fungsi)
    if benar is None or sama(benar, m.group(1)):
        return None
    return awalan + benar + m.group(2)


# ===================== BARU: kalkulator fungsi =====================
# Definisi fungsi di soal, misalnya "f(x) = 4x - 7" atau "W(d) = 2d + 25".
# Rumusnya berhenti di " and ", koma, titik, tanda tanya, atau akhir baris.
_DEF_FUNGSI = re.compile(r"\b([A-Za-z])\(([a-z])\) = (.+?)(?= and |, |\. |\?|\.$|,|\n|$)")
# model baru saja menulis "g(3) = " (isi kurung tanpa kurung lagi, jadi "f(g(3)) = " tidak ikut)
_PANGGIL_FUNGSI = re.compile(r"\b([A-Za-z])\(([^()]+)\) = $")


def cari_fungsi(soal):
    """'Let f(x) = 4x - 7 and g(x) = x + 6. ...' -> {'f': ('x', '4x - 7'), 'g': ('x', 'x + 6')}"""
    return {nama: (var, rumus.strip()) for nama, var, rumus in _DEF_FUNGSI.findall(soal)}


def _isi_variabel(rumus, var, nilai):
    r = re.sub(rf"(\d)\s*{var}", rf"\1*{var}", rumus)  # 4x -> 4*x
    r = re.sub(r"(\d|\))\s*\(", r"\1*(", r)             # 2(x + 1) -> 2*(x + 1)
    return r.replace(var, f"({nilai})")                 # 4*x -> 4*(3)


def coba_hitung_fungsi(teks, fungsi):
    """Kalau teks berakhir dengan 'g(3) = ' dan g ada di soal, kembalikan g(3) sebagai string."""
    m = _PANGGIL_FUNGSI.search(teks)
    if not m or m.group(1) not in fungsi:
        return None
    var, rumus = fungsi[m.group(1)]
    try:
        x = _nilai(m.group(2))  # isi kurung harus angka, misalnya "3" atau "-1"
        return format_angka(_nilai(_isi_variabel(rumus, var, format_angka(x))))
    except Exception:
        return None
