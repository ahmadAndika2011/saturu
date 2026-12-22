"""Kalkulator kecil yang membetulkan hitungan saat model menulis penjelasan.

Contoh: model menulis "3x = 22 - 7 = 18. " -> koreksi() mengembalikan "3x = 22 - 7 = 15. "
"""
import ast
import re
from fractions import Fraction

# Angka yang baru selesai ditulis setelah "= " atau "≈ ", diikuti tanda akhir
# (". ", ",", ";", atau spasi + huruf).
ANGKA_SELESAI = re.compile(r"([=≈]) (-?\d[\d./]*?)(\.\s|,|;|\s[A-Za-z])$")

# Rumus angka di ujung teks, misalnya "22 - 7" pada "3x = 22 - 7".
RUMUS = re.compile(r"[0-9.\s+\-*/()]+$")


def hitung(rumus):
    """Hitung rumus angka secara tepat dengan pecahan, tanpa eval()."""

    def jalan(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return Fraction(str(node.value))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -jalan(node.operand)
        if isinstance(node, ast.BinOp):
            kiri, kanan = jalan(node.left), jalan(node.right)
            if isinstance(node.op, ast.Add):
                return kiri + kanan
            if isinstance(node.op, ast.Sub):
                return kiri - kanan
            if isinstance(node.op, ast.Mult):
                return kiri * kanan
            if isinstance(node.op, ast.Div):
                return kiri / kanan
        raise ValueError("bukan rumus angka")

    return jalan(ast.parse(rumus.strip(), mode="eval").body)


def format_angka(nilai, desimal=False):
    """15 -> "15", 9/2 -> "9/2", atau "4.5" kalau rumusnya memakai angka desimal."""
    if nilai.denominator == 1:
        return str(nilai.numerator)
    if desimal:
        return f"{float(nilai):.4f}".rstrip("0").rstrip(".")
    return f"{nilai.numerator}/{nilai.denominator}"


def ambil_rumus(teks):
    """Ambil rumus angka di ujung teks. Hasilnya None kalau isinya persamaan (masih ada variabel)."""
    kalimat = teks.split(". ")[-1]
    m = RUMUS.search(kalimat)
    if not m:
        return None
    rumus = m.group().strip()
    # Harus diawali angka, "(" atau minus yang menempel, dan tidak menempel ke huruf.
    if not re.match(r"\d|\(|-[\d(]", rumus):
        return None
    awal = m.start() + len(m.group()) - len(m.group().lstrip())
    if awal > 0 and kalimat[awal - 1].isalnum():
        return None
    # Harus ada operasi, bukan hanya satu angka.
    if not re.search(r"[\d)]\s*[+\-*/]\s*[\d(\-]", rumus):
        return None
    return rumus


def koreksi(teks):
    """Dipanggil setiap model menulis satu huruf.

    Kalau hitungan yang baru selesai ditulis salah, kembalikan teks yang sudah dibetulkan.
    Kalau tidak ada yang perlu dibetulkan, kembalikan None.
    """
    m = ANGKA_SELESAI.search(teks)
    if not m or m.group(2).endswith("."):
        return None
    awalan = teks[: m.start(2)]  # berakhir dengan "= " atau "≈ "
    rumus = ambil_rumus(awalan[:-2].rstrip())
    if rumus is None:
        return None
    try:
        benar = hitung(rumus)
    except (ValueError, SyntaxError, ZeroDivisionError):
        return None

    if m.group(1) == "≈":  # hasil pembulatan selalu ditulis 2 angka di belakang koma
        tulisan = f"{float(benar):.2f}"
        sudah_benar = tulisan == m.group(2)
    else:
        tulisan = format_angka(benar, desimal="." in rumus)
        try:
            ditulis = hitung(m.group(2))
            sudah_benar = abs(ditulis - benar) <= Fraction(1, 1000) * max(1, abs(benar))
        except (ValueError, SyntaxError, ZeroDivisionError):
            sudah_benar = False
    if sudah_benar:
        return None
    return awalan + tulisan + m.group(3)
