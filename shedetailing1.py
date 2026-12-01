import sqlite3
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk


# =============================================================================
# PENGATURAN TAMPILAN DAN DATA PAKET
# =============================================================================

# --- Warna tema (tipe data: string) ---
BG = "#0B0B0D"          # latar hitam
PANEL = "#1C1C22"       # panel abu gelap
INPUT = "#24242C"       # kotak input
PINK = "#FF3E9A"        # pink terang
PINK_TUA = "#B3146A"    # pink tua
TEKS = "#F5F5F7"        # teks putih
ABU = "#9A9AA8"         # teks abu
HIJAU = "#4ADE80"       # warna sukses
MERAH = "#F87171"       # warna bahaya

FONT = "Segoe UI"       # jenis huruf
DB_FILE = "shedetailing.db"   # nama file database

# --- Array paket layanan (list berisi dictionary) ---
# Harga di bawah adalah harga untuk mobil ukuran Kecil.
PAKET_LAYANAN = [
    {"kode": "WW", "nama": "Wash Wax",  "harga": 100000, "estimasi": "3 jam",
     "deskripsi": "Cuci menyeluruh dan wax. Selesai dalam hitungan jam."},
    {"kode": "SL", "nama": "Salon",     "harga": 450000, "estimasi": "2 hari",
     "deskripsi": "Cuci, poles, dan interior dengan kedetailan cukup."},
    {"kode": "DT", "nama": "Detailing", "harga": 600000, "estimasi": "3 hari",
     "deskripsi": "Cuci, poles, dan interior dengan kedetailan sangat tinggi."},
    {"kode": "IN", "nama": "Interior",  "harga": 250000, "estimasi": "3-4 hari",
     "deskripsi": "Pembersihan kabin menyeluruh: jok, plafon, dan dashboard."},
    {"kode": "EX", "nama": "Exterior",  "harga": 450000, "estimasi": "3-4 hari",
     "deskripsi": "Perawatan body: cuci, poles body, kaca, dan trim."},
]

# --- Tambahan harga berdasarkan ukuran mobil (dictionary) ---
UKURAN_MOBIL = {"Kecil": 0, "Besar": 150000, "Premium": 250000}

# --- Pilihan lain (list) ---
DAFTAR_UKURAN = ["Kecil", "Besar", "Premium"]
DAFTAR_METODE = ["Tunai", "QRIS", "Debit", "Transfer"]


# =============================================================================
# FUNGSI BANTU
# =============================================================================

def rupiah(nilai):
    """Mengubah angka menjadi tulisan rupiah. Contoh: 100000 -> 'Rp 100.000'."""
    hasil = f"{int(nilai):,}"          # 100000 -> '100,000'
    hasil = hasil.replace(",", ".")    # ganti koma jadi titik -> '100.000'
    return "Rp " + hasil


def cari_paket(kode):
    """Mencari satu paket berdasarkan kodenya. Mengembalikan dict atau None."""
    for paket in PAKET_LAYANAN:        # perulangan mengecek satu per satu
        if paket["kode"] == kode:      # pengkondisian
            return paket
    return None


def hitung_harga(kode, ukuran):
    """Menghitung harga akhir = harga dasar paket + tambahan ukuran mobil."""
    paket = cari_paket(kode)
    tambahan = UKURAN_MOBIL[ukuran]
    return paket["harga"] + tambahan


def validasi_telepon(nomor):
    """Nomor dianggap benar jika berupa angka dan panjangnya 10-14 digit."""
    if not nomor.isdigit():
        return False
    if len(nomor) < 10 or len(nomor) > 14:
        return False
    return True


def simpan_struk_pdf(isi_struk, path):
    baris = isi_struk.split("\n")
    isi_teks = ""
    posisi_y = 780
    for b in baris:
        aman = b.replace("\\", "").replace("(", "\\(").replace(")", "\\)")
        isi_teks = isi_teks + "BT /F1 10 Tf 40 " + str(posisi_y) + " Td (" + aman + ") Tj ET\n"
        posisi_y = posisi_y - 14
    objek = []
    objek.append("<< /Type /Catalog /Pages 2 0 R >>")
    objek.append("<< /Type /Pages /Kids [3 0 R] /Count 1 >>")
    objek.append("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 420 820] "
                 "/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>")
    objek.append("<< /Length " + str(len(isi_teks)) + " >>\nstream\n" + isi_teks + "endstream")
    objek.append("<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>")
    hasil = "%PDF-1.4\n"
    posisi = []
    for i in range(len(objek)):
        posisi.append(len(hasil))
        hasil = hasil + str(i + 1) + " 0 obj\n" + objek[i] + "\nendobj\n"
    awal_xref = len(hasil)
    hasil = hasil + "xref\n0 " + str(len(objek) + 1) + "\n0000000000 65535 f \n"
    for pos in posisi:
        hasil = hasil + str(pos).zfill(10) + " 00000 n \n"
    hasil = hasil + ("trailer\n<< /Size " + str(len(objek) + 1) + " /Root 1 0 R >>\n"
                     "startxref\n" + str(awal_xref) + "\n%%EOF")
    with open(path, "wb") as f:
        f.write(hasil.encode("latin-1", "replace"))


def simpan_struk_png(isi_struk, path):
    """Menyimpan teks struk menjadi gambar PNG. Perlu library Pillow."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return False
    baris = isi_struk.split("\n")
    lebar = 400
    tinggi = 30 + len(baris) * 18
    gambar = Image.new("RGB", (lebar, tinggi), "white")
    pena = ImageDraw.Draw(gambar)
    posisi_y = 15
    for b in baris:
        pena.text((15, posisi_y), b, fill="black")
        posisi_y = posisi_y + 18
    gambar.save(path)
    return True


def waktu_sekarang():
    """Mengembalikan waktu saat ini sebagai teks, contoh '2026-11-29 21:30'."""
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# =============================================================================
# CLASS DATA: PELANGGAN, KENDARAAN, PESANAN
# =============================================================================

class Pelanggan:
    """Menyimpan data satu pelanggan."""

    def __init__(self, nama, telepon):
        self.nama = nama.title()       # huruf awal tiap kata jadi kapital
        self.__telepon = telepon       # atribut private (diawali dua garis bawah)

    @property
    def telepon(self):
        """Cara aman membaca nomor telepon dari luar class (enkapsulasi)."""
        return self.__telepon


class Kendaraan:
    """Menyimpan data satu kendaraan."""

    def __init__(self, plat, merek, ukuran):
        self.plat = plat.upper()
        self.merek = merek.title()
        self.ukuran = ukuran


class Pesanan:
    """
    Menggabungkan pelanggan, kendaraan, dan paket menjadi satu pesanan.
    Harga langsung dihitung saat pesanan dibuat.
    """

    def __init__(self, kode, pelanggan, kendaraan, kode_paket):
        self.kode = kode
        self.pelanggan = pelanggan
        self.kendaraan = kendaraan
        self.kode_paket = kode_paket
        self.nama_paket = cari_paket(kode_paket)["nama"]
        self.harga = hitung_harga(kode_paket, kendaraan.ukuran)


# =============================================================================
# DATABASE (menyimpan riwayat transaksi ke file SQLite)
# =============================================================================

class Database:
    """Mengurus semua hubungan dengan file database shedetailing.db."""

    def __init__(self):
        self.conn = sqlite3.connect(DB_FILE)
        self.buat_tabel()

    def buat_tabel(self):
        """Membuat tabel transaksi kalau belum ada."""
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS transaksi (
                no_nota TEXT, nama TEXT, plat TEXT, paket TEXT, ukuran TEXT,
                total INTEGER, metode TEXT, waktu TEXT
            )
        """)
        self.conn.commit()

    def nomor_nota_baru(self):
        """Membuat nomor nota urut, contoh INV-20261129-001."""
        jumlah = self.conn.execute("SELECT COUNT(*) FROM transaksi").fetchone()[0]
        tanggal = datetime.now().strftime("%Y%m%d")
        urut = jumlah + 1
        return f"INV-{tanggal}-{urut:03d}"

    def simpan_transaksi(self, t):
        """Menyimpan satu transaksi ke database."""
        self.conn.execute(
            "INSERT INTO transaksi VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (t["no_nota"], t["nama"], t["plat"], t["paket"],
             t["ukuran"], t["total"], t["metode"], t["waktu"])
        )
        self.conn.commit()

    def ambil_semua(self):
        """Mengambil semua transaksi, terbaru di atas."""
        return self.conn.execute(
            "SELECT * FROM transaksi ORDER BY waktu DESC"
        ).fetchall()


# =============================================================================
# FUNGSI BANTU UNTUK MEMBUAT TAMPILAN
# =============================================================================

def buat_label(parent, teks, font=(FONT, 10), fg=TEKS, bg=BG, **kw):
    """Membuat tulisan (label)."""
    return tk.Label(parent, text=teks, font=font, fg=fg, bg=bg, **kw)


def buat_entry(parent, variabel, sembunyi=False):
    """Membuat kotak input. Jika sembunyi=True, teks ditutup bintang (*)."""
    tanda = "*" if sembunyi else ""        # operator kondisi singkat
    return tk.Entry(parent, textvariable=variabel, font=(FONT, 11),
                    bg=INPUT, fg=TEKS, insertbackground=PINK, relief="flat",
                    show=tanda)


def buat_tombol(parent, teks, perintah, bg=PINK, fg="#0B0B0D"):
    """Membuat tombol dari Label agar warnanya bisa diatur bebas."""
    tombol = tk.Label(parent, text=teks, bg=bg, fg=fg, font=(FONT, 10, "bold"),
                      padx=14, pady=8, cursor="hand2")
    tombol.bind("<Button-1>", lambda event: perintah())
    return tombol


def buat_tabel(parent, kolom):
    """Membuat tabel (Treeview). 'kolom' adalah list (judul, lebar)."""
    judul_kolom = []
    for judul, lebar in kolom:
        judul_kolom.append(judul)
    tabel = ttk.Treeview(parent, columns=judul_kolom, show="headings", height=12)
    for judul, lebar in kolom:             # atur tiap kolom
        tabel.heading(judul, text=judul)
        tabel.column(judul, width=lebar)
    return tabel


# =============================================================================
# APLIKASI UTAMA
# =============================================================================

class Aplikasi(tk.Tk):
    """Jendela utama aplikasi Shedetailing."""

    def __init__(self):
        super().__init__()
        self.title("Shedetailing - Sistem Manajemen Salon Mobil")
        self.geometry("1040x660")
        self.configure(bg=BG)
        # Data yang dipakai selama aplikasi berjalan
        self.database = Database()
        self.antrean = []                  # antrean kendaraan (list biasa)
        self.nomor_pesanan = 1
        self.percobaan_login = 0
        self.atur_gaya_tabel()
        self.tampilkan_login()

    def atur_gaya_tabel(self):
        """Mengatur warna tabel agar cocok dengan tema pink-hitam."""
        gaya = ttk.Style(self)
        gaya.theme_use("clam")
        gaya.configure("Treeview", background=PANEL, fieldbackground=PANEL,
                       foreground=TEKS, rowheight=28, font=(FONT, 10))
        gaya.configure("Treeview.Heading", background=PINK, foreground="#0B0B0D",
                       font=(FONT, 10, "bold"))
        gaya.map("Treeview", background=[("selected", PINK_TUA)])

    def hapus_semua(self):
        """Menghapus semua widget yang sedang tampil di jendela."""
        for widget in self.winfo_children():
            widget.destroy()

    # =========================================================================
    # HALAMAN LOGIN
    # =========================================================================

    def tampilkan_login(self):
        self.hapus_semua()
        # Panel kiri berwarna pink sebagai hiasan
        kiri = tk.Frame(self, bg=PINK_TUA)
        kiri.place(relx=0, rely=0, relwidth=0.5, relheight=1)
        buat_label(kiri, "SHE", (FONT, 44, "bold"), "#FFFFFF", PINK_TUA).place(relx=0.15, rely=0.32)
        buat_label(kiri, "DETAILING", (FONT, 30, "bold"), "#FFD6EC", PINK_TUA).place(relx=0.15, rely=0.42)
        buat_label(kiri, "Salon & Detailing Mobil", (FONT, 12), "#FFD6EC", PINK_TUA).place(relx=0.15, rely=0.52)
        # Panel kanan berisi form login
        kanan = tk.Frame(self, bg=BG)
        kanan.place(relx=0.5, rely=0, relwidth=0.5, relheight=1)
        kotak = tk.Frame(kanan, bg=PANEL)
        kotak.place(relx=0.5, rely=0.5, anchor="center", width=320, height=340)
        buat_label(kotak, "Login Admin", (FONT, 16, "bold"), TEKS, PANEL).pack(pady=(34, 20))
        buat_label(kotak, "Username", (FONT, 9), ABU, PANEL).pack(anchor="w", padx=34)
        self.login_user = tk.StringVar(value="admin")
        buat_entry(kotak, self.login_user).pack(padx=34, pady=(2, 14), fill="x", ipady=5)
        buat_label(kotak, "Password", (FONT, 9), ABU, PANEL).pack(anchor="w", padx=34)
        self.login_pass = tk.StringVar()
        kotak_pass = buat_entry(kotak, self.login_pass, sembunyi=True)
        kotak_pass.pack(padx=34, pady=(2, 10), fill="x", ipady=5)
        self.label_pesan = buat_label(kotak, "", (FONT, 9), MERAH, PANEL)
        self.label_pesan.pack(pady=4)
        buat_tombol(kotak, "MASUK", self.proses_login).pack(ipadx=30, pady=6)
        buat_label(kotak, "Default: admin / admin123", (FONT, 8), ABU, PANEL).pack(pady=6)
        kotak_pass.bind("<Return>", lambda e: self.proses_login())

    def proses_login(self):
        username = self.login_user.get()
        password = self.login_pass.get()
        # pengecekan bertingkat
        if username == "" or password == "":
            self.label_pesan.config(text="Username dan password wajib diisi.")
        elif username == "admin" and password == "admin123":
            self.percobaan_login = 0
            self.tampilkan_menu_utama()
        else:
            self.percobaan_login += 1
            sisa = 3 - self.percobaan_login
            if sisa > 0:
                self.label_pesan.config(text=f"Login salah. Sisa percobaan: {sisa}")
            else:
                self.label_pesan.config(text="Terlalu banyak percobaan salah.")

    # =========================================================================
    # MENU UTAMA (SIDEBAR + ISI)
    # =========================================================================

    def tampilkan_menu_utama(self):
        self.hapus_semua()
        sidebar = tk.Frame(self, bg=PANEL, width=190)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        buat_label(sidebar, "SHEDETAILING", (FONT, 14, "bold"), PINK, PANEL).pack(pady=(26, 6))
        buat_label(sidebar, "Admin", (FONT, 9), ABU, PANEL).pack(pady=(0, 20))
        # Daftar menu (list berisi pasangan nama dan fungsi)
        daftar_menu = [
            ("Dashboard", self.tampilkan_dashboard),
            ("Reservasi", self.tampilkan_reservasi),
            ("Antrean", self.tampilkan_antrean),
            ("Kasir", self.tampilkan_kasir),
            ("Riwayat", self.tampilkan_riwayat),
            ("Laporan", self.tampilkan_laporan),
        ]
        for nama, fungsi in daftar_menu:       # buat satu tombol per menu
            buat_tombol(sidebar, nama, fungsi, PANEL, TEKS).pack(fill="x", padx=12, pady=3, ipady=4)
        buat_tombol(sidebar, "Keluar", self.tampilkan_login, "#3B1416", MERAH).pack(
            side="bottom", fill="x", padx=12, pady=16, ipady=4)
        self.isi = tk.Frame(self, bg=BG)
        self.isi.pack(side="left", fill="both", expand=True)
        self.tampilkan_dashboard()

    def bersihkan_isi(self, judul):
        """Mengosongkan area isi lalu menuliskan judul halaman."""
        for widget in self.isi.winfo_children():
            widget.destroy()
        buat_label(self.isi, judul, (FONT, 18, "bold")).pack(anchor="w", padx=24, pady=(20, 10))

    def buat_kartu_statistik(self, parent, judul, nilai, warna):
        """Membuat satu kotak statistik berwarna di dashboard."""
        kartu = tk.Frame(parent, bg=PANEL, width=200, height=90)
        kartu.pack_propagate(False)
        tk.Frame(kartu, bg=warna, height=4).pack(fill="x")
        buat_label(kartu, judul, (FONT, 9, "bold"), ABU, PANEL).pack(anchor="w", padx=14, pady=(12, 0))
        buat_label(kartu, nilai, (FONT, 18, "bold"), TEKS, PANEL).pack(anchor="w", padx=14)
        return kartu

    # =========================================================================
    # HALAMAN DASHBOARD
    # =========================================================================

    def tampilkan_dashboard(self):
        self.bersihkan_isi("Dashboard")
        # Hitung pendapatan hari ini
        hari_ini = datetime.now().strftime("%Y-%m-%d")
        pendapatan = 0
        jumlah = 0
        for t in self.database.ambil_semua():      # menjumlahkan transaksi
            if t[7].startswith(hari_ini):          # cek tanggal
                pendapatan = pendapatan + t[5]
                jumlah = jumlah + 1
        # Baris kartu statistik
        baris = tk.Frame(self.isi, bg=BG)
        baris.pack(anchor="w", padx=24, pady=6)
        k1 = self.buat_kartu_statistik(baris, "KENDARAAN DI ANTREAN", str(len(self.antrean)), PINK)
        k1.grid(row=0, column=0, padx=(0, 14))
        k2 = self.buat_kartu_statistik(baris, "TRANSAKSI HARI INI", str(jumlah), HIJAU)
        k2.grid(row=0, column=1, padx=(0, 14))
        k3 = self.buat_kartu_statistik(baris, "PENDAPATAN HARI INI", rupiah(pendapatan), PINK)
        k3.grid(row=0, column=2)
        # Daftar harga paket
        buat_label(self.isi, "Daftar Harga Paket (per ukuran mobil)",
                   (FONT, 11, "bold"), PINK).pack(anchor="w", padx=24, pady=(20, 6))
        tabel = buat_tabel(self.isi, [("Paket", 140), ("Kecil", 110),
                                      ("Besar", 110), ("Premium", 110), ("Estimasi", 110)])
        tabel.pack(anchor="w", padx=24)
        for paket in PAKET_LAYANAN:                # perulangan luar: tiap paket
            baris_harga = [paket["nama"]]
            for ukuran in DAFTAR_UKURAN:           # perulangan dalam: tiap ukuran
                baris_harga.append(rupiah(hitung_harga(paket["kode"], ukuran)))
            baris_harga.append(paket["estimasi"])
            tabel.insert("", "end", values=baris_harga)

    # =========================================================================
    # HALAMAN RESERVASI
    # =========================================================================

    def tampilkan_reservasi(self):
        self.bersihkan_isi("Reservasi Baru")
        form = tk.Frame(self.isi, bg=BG)
        form.pack(anchor="w", padx=24)
        # Variabel untuk menampung isian
        self.res_nama = tk.StringVar()
        self.res_telepon = tk.StringVar()
        self.res_plat = tk.StringVar()
        self.res_merek = tk.StringVar()
        self.res_ukuran = tk.StringVar(value="Kecil")
        # Kolom input teks (list berisi pasangan label dan variabel)
        kolom_input = [
            ("Nama Pelanggan", self.res_nama),
            ("No. Telepon", self.res_telepon),
            ("Plat Nomor", self.res_plat),
            ("Merek Mobil", self.res_merek),
        ]
        for i in range(len(kolom_input)):
            teks, variabel = kolom_input[i]
            buat_label(form, teks, (FONT, 9), ABU).grid(row=i, column=0, sticky="w", pady=4)
            buat_entry(form, variabel).grid(row=i, column=1, sticky="ew", padx=10, pady=4, ipady=3)
        # Pilih ukuran mobil
        buat_label(form, "Ukuran Mobil", (FONT, 9), ABU).grid(row=4, column=0, sticky="w", pady=4)
        pilih_ukuran = ttk.Combobox(form, textvariable=self.res_ukuran,
                                    values=DAFTAR_UKURAN, state="readonly")
        pilih_ukuran.grid(row=4, column=1, sticky="ew", padx=10, pady=4)
        # Pilih paket layanan
        buat_label(form, "Paket Layanan", (FONT, 9), ABU).grid(row=5, column=0, sticky="w", pady=4)
        nama_paket = []
        for paket in PAKET_LAYANAN:                # buat daftar pilihan paket
            nama_paket.append(paket["kode"] + " - " + paket["nama"])
        self.pilih_paket = ttk.Combobox(form, values=nama_paket, state="readonly")
        self.pilih_paket.grid(row=5, column=1, sticky="ew", padx=10, pady=4)
        self.pilih_paket.current(0)               # pilih paket pertama
        # Label total harga
        self.label_total = buat_label(self.isi, "", (FONT, 14, "bold"), PINK)
        self.label_total.pack(anchor="w", padx=24, pady=16)
        # Setiap kali pilihan berubah, total dihitung ulang
        pilih_ukuran.bind("<<ComboboxSelected>>", lambda e: self.hitung_total_reservasi())
        self.pilih_paket.bind("<<ComboboxSelected>>", lambda e: self.hitung_total_reservasi())
        self.hitung_total_reservasi()
        buat_tombol(self.isi, "Simpan & Masuk Antrean", self.simpan_reservasi).pack(anchor="w", padx=24)

    def kode_paket_terpilih(self):
        """Mengambil dua huruf kode dari pilihan, contoh 'WW - Wash Wax' -> 'WW'."""
        teks = self.pilih_paket.get()
        return teks[:2]

    def hitung_total_reservasi(self):
        """Menghitung dan menampilkan total harga sesuai paket dan ukuran."""
        kode = self.kode_paket_terpilih()
        ukuran = self.res_ukuran.get()
        paket = cari_paket(kode)
        total = hitung_harga(kode, ukuran)
        self.label_total.config(text=paket["deskripsi"] + "   |   Total: " + rupiah(total))

    def simpan_reservasi(self):
        nama = self.res_nama.get()
        telepon = self.res_telepon.get()
        plat = self.res_plat.get()
        merek = self.res_merek.get()
        # validasi isian
        if nama == "" or plat == "" or merek == "":
            messagebox.showwarning("Belum lengkap", "Nama, plat, dan merek wajib diisi.")
            return
        if not validasi_telepon(telepon):
            messagebox.showwarning("Telepon salah", "Nomor telepon harus 10-14 digit angka.")
            return
        # Buat objek-objek (OOP) lalu masukkan ke antrean
        pelanggan = Pelanggan(nama, telepon)
        kendaraan = Kendaraan(plat, merek, self.res_ukuran.get())
        kode = "SD-" + f"{self.nomor_pesanan:03d}"
        self.nomor_pesanan = self.nomor_pesanan + 1
        pesanan = Pesanan(kode, pelanggan, kendaraan, self.kode_paket_terpilih())
        self.antrean.append(pesanan)               # masuk antrean (list: tambah di belakang)
        messagebox.showinfo("Berhasil",
                            "Kode Pesanan : " + kode + "\n" +
                            "Total        : " + rupiah(pesanan.harga) + "\n" +
                            "Nomor antrean: " + str(len(self.antrean)))
        self.tampilkan_reservasi()                 # bersihkan form

    # =========================================================================
    # HALAMAN ANTREAN
    # =========================================================================

    def tampilkan_antrean(self):
        self.bersihkan_isi("Antrean Kendaraan")
        self.tabel_antrean = buat_tabel(self.isi, [("No", 40), ("Kode", 90),
                                        ("Nama", 140), ("Plat", 110),
                                        ("Paket", 110), ("Ukuran", 90), ("Total", 120)])
        self.tabel_antrean.pack(fill="both", expand=True, padx=24)
        # Isi tabel dari antrean (list)
        nomor = 1
        for pesanan in self.antrean:
            self.tabel_antrean.insert("", "end", iid=pesanan.kode, values=(
                nomor, pesanan.kode, pesanan.pelanggan.nama, pesanan.kendaraan.plat,
                pesanan.nama_paket, pesanan.kendaraan.ukuran, rupiah(pesanan.harga)))
            nomor = nomor + 1
        # Info kendaraan paling depan
        if len(self.antrean) == 0:
            info = "Antrean kosong."
        else:
            depan = self.antrean[0]
            info = "Berikutnya: " + depan.pelanggan.nama + " (" + depan.kendaraan.plat + ")"
        buat_label(self.isi, info, (FONT, 11, "bold"), PINK).pack(anchor="w", padx=24, pady=10)
        # Tombol-tombol aksi
        baris = tk.Frame(self.isi, bg=BG)
        baris.pack(anchor="w", padx=24)
        buat_tombol(baris, "Proses ke Kasir", self.tampilkan_kasir).pack(side="left")
        buat_tombol(baris, "Batalkan", self.batalkan_antrean, "#3B1416", MERAH).pack(side="left", padx=8)

    def batalkan_antrean(self):
        pilih = self.tabel_antrean.selection()
        if len(pilih) == 0:
            messagebox.showwarning("Pilih dulu", "Pilih kendaraan di tabel yang mau dibatalkan.")
            return
        kode = pilih[0]
        # cari pesanan dengan kode itu lalu keluarkan dari list
        for i in range(len(self.antrean)):
            if self.antrean[i].kode == kode:
                self.antrean.pop(i)
                break
        self.tampilkan_antrean()

    # =========================================================================
    # HALAMAN KASIR
    # =========================================================================

    def tampilkan_kasir(self):
        self.bersihkan_isi("Kasir")
        if len(self.antrean) == 0:
            buat_label(self.isi, "Antrean kosong. Tidak ada yang perlu dibayar.",
                       (FONT, 11), ABU).pack(anchor="w", padx=24)
            return
        pesanan = self.antrean[0]                  # ambil pesanan paling depan
        self.kasir_pesanan = pesanan
        # Tampilkan detail pesanan
        detail = ("Kode      : " + pesanan.kode + "\n" +
                  "Pelanggan : " + pesanan.pelanggan.nama +
                  " (" + pesanan.pelanggan.telepon + ")\n" +
                  "Kendaraan : " + pesanan.kendaraan.merek +
                  " - " + pesanan.kendaraan.plat + "\n" +
                  "Paket     : " + pesanan.nama_paket +
                  " (" + pesanan.kendaraan.ukuran + ")\n" +
                  "Total      : " + rupiah(pesanan.harga))
        tk.Label(self.isi, text=detail, font=(FONT, 11), fg=TEKS, bg=PANEL,
                 justify="left", padx=14, pady=14).pack(anchor="w", padx=24, pady=6)
        # Form pembayaran
        form = tk.Frame(self.isi, bg=BG)
        form.pack(anchor="w", padx=24, pady=10)
        self.kasir_metode = tk.StringVar(value="Tunai")
        self.kasir_bayar = tk.StringVar()
        buat_label(form, "Metode Bayar", (FONT, 9), ABU).grid(row=0, column=0, sticky="w")
        ttk.Combobox(form, textvariable=self.kasir_metode, values=DAFTAR_METODE,
                     state="readonly").grid(row=0, column=1, padx=10, pady=4)
        buat_label(form, "Uang Bayar", (FONT, 9), ABU).grid(row=1, column=0, sticky="w")
        buat_entry(form, self.kasir_bayar).grid(row=1, column=1, padx=10, pady=4, ipady=3)
        buat_tombol(self.isi, "Proses Pembayaran", self.proses_bayar).pack(anchor="w", padx=24)

    def proses_bayar(self):
        pesanan = self.kasir_pesanan
        metode = self.kasir_metode.get()
        total = pesanan.harga
        # kalau tunai, uang harus cukup. Kalau non-tunai, dianggap pas.
        if metode == "Tunai":
            teks_bayar = self.kasir_bayar.get()
            if not teks_bayar.isdigit():
                messagebox.showwarning("Salah", "Masukkan uang bayar berupa angka.")
                return
            uang = int(teks_bayar)
            if uang < total:
                messagebox.showwarning("Kurang", "Uang kurang. Total " + rupiah(total))
                return
            kembalian = uang - total
        else:
            uang = total
            kembalian = 0
        # Simpan transaksi ke database
        nota = self.database.nomor_nota_baru()
        transaksi = {
            "no_nota": nota, "nama": pesanan.pelanggan.nama, "plat": pesanan.kendaraan.plat,
            "paket": pesanan.nama_paket, "ukuran": pesanan.kendaraan.ukuran,
            "total": total, "metode": metode, "waktu": waktu_sekarang(),
        }
        self.database.simpan_transaksi(transaksi)
        self.antrean.pop(0)                        # keluar dari antrean (ambil yang paling depan)
        self.tampilkan_struk(transaksi, uang, kembalian)
        self.tampilkan_kasir()                     # lanjut ke pesanan berikutnya

    def tampilkan_struk(self, transaksi, uang, kembalian):
        """Menampilkan struk pembayaran di jendela kecil."""
        jendela = tk.Toplevel(self)
        jendela.title("Struk " + transaksi["no_nota"])
        jendela.configure(bg=BG)
        garis = "=" * 36
        isi_struk = (
            garis + "\n" +
            "        SHEDETAILING\n" +
            "     Salon & Detailing Mobil\n" +
            garis + "\n" +
            "No Nota : " + transaksi["no_nota"] + "\n" +
            "Waktu   : " + transaksi["waktu"] + "\n" +
            "Nama    : " + transaksi["nama"] + "\n" +
            "Plat    : " + transaksi["plat"] + "\n" +
            "Paket   : " + transaksi["paket"] + "\n" +
            "Ukuran  : " + transaksi["ukuran"] + "\n" +
            garis + "\n" +
            "Total   : " + rupiah(transaksi["total"]) + "\n" +
            "Bayar   : " + rupiah(uang) + "\n" +
            "Kembali : " + rupiah(kembalian) + "\n" +
            garis + "\n" +
            "    Terima kasih :)\n" +
            garis
        )
        tk.Label(jendela, text=isi_struk, font=("Consolas", 11), bg="#FFF5FA",
                 fg="#1A1A1A", justify="left", padx=16, pady=16).pack(padx=16, pady=16)
        baris_tombol = tk.Frame(jendela, bg=BG)
        baris_tombol.pack(pady=(0, 16))
        buat_tombol(baris_tombol, "Download PDF",
                    lambda: self.download_struk(isi_struk, "pdf")).pack(side="left", padx=4)
        buat_tombol(baris_tombol, "Download PNG",
                    lambda: self.download_struk(isi_struk, "png")).pack(side="left", padx=4)
        buat_tombol(baris_tombol, "Tutup", jendela.destroy).pack(side="left", padx=4)

    def download_struk(self, isi_struk, jenis):
        """Menyimpan struk ke file PDF atau PNG sesuai pilihan pengguna."""
        path = filedialog.asksaveasfilename(
            defaultextension="." + jenis,
            filetypes=[(jenis.upper(), "*." + jenis)],
            initialfile="struk." + jenis)
        if path == "":
            return
        if jenis == "pdf":
            simpan_struk_pdf(isi_struk, path)
        else:
            if not simpan_struk_png(isi_struk, path):
                messagebox.showwarning("Gagal",
                                       "PNG membutuhkan library Pillow.\nJalankan: pip install pillow")
                return
        messagebox.showinfo("Berhasil", "Struk berhasil disimpan di:\n" + path)

    # =========================================================================
    # HALAMAN RIWAYAT
    # =========================================================================

    def tampilkan_riwayat(self):
        self.bersihkan_isi("Riwayat Transaksi")
        tabel = buat_tabel(self.isi, [("Nota", 150), ("Nama", 130), ("Plat", 100),
                           ("Paket", 100), ("Ukuran", 80), ("Total", 110),
                           ("Metode", 90), ("Waktu", 130)])
        tabel.pack(fill="both", expand=True, padx=24)
        total_semua = 0
        for t in self.database.ambil_semua():      # isi tabel dari database
            total_semua = total_semua + t[5]
            tabel.insert("", "end", values=(t[0], t[1], t[2], t[3], t[4],
                                            rupiah(t[5]), t[6], t[7]))
        buat_label(self.isi, "Total semua transaksi: " + rupiah(total_semua),
                   (FONT, 11, "bold"), PINK).pack(anchor="e", padx=24, pady=10)

    # =========================================================================
    # HALAMAN LAPORAN
    # =========================================================================

    def tampilkan_laporan(self):
        self.bersihkan_isi("Laporan Pendapatan")
        semua = self.database.ambil_semua()
        # Hitung total, serta rekap per paket dan per metode
        total = 0
        per_paket = {}
        per_metode = {}
        for t in semua:                            # perulangan rekap
            total = total + t[5]
            nama_paket = t[3]
            nama_metode = t[6]
            if nama_paket in per_paket:
                per_paket[nama_paket] = per_paket[nama_paket] + t[5]
            else:
                per_paket[nama_paket] = t[5]
            if nama_metode in per_metode:
                per_metode[nama_metode] = per_metode[nama_metode] + t[5]
            else:
                per_metode[nama_metode] = t[5]
        # Rata-rata (hindari pembagian dengan nol)
        if len(semua) > 0:
            rata = total / len(semua)
        else:
            rata = 0
        # Tampilkan ringkasan
        buat_label(self.isi, "Jumlah transaksi : " + str(len(semua)), (FONT, 12)).pack(
            anchor="w", padx=24, pady=2)
        buat_label(self.isi, "Total pendapatan : " + rupiah(total),
                   (FONT, 12, "bold"), PINK).pack(anchor="w", padx=24, pady=2)
        buat_label(self.isi, "Rata-rata        : " + rupiah(rata), (FONT, 12)).pack(
            anchor="w", padx=24, pady=2)
        # Rekap per paket
        buat_label(self.isi, "Pendapatan per Paket", (FONT, 11, "bold"), PINK).pack(
            anchor="w", padx=24, pady=(18, 4))
        for nama in per_paket:
            buat_label(self.isi, "- " + nama + " : " + rupiah(per_paket[nama]),
                       (FONT, 10), ABU).pack(anchor="w", padx=24)
        # Rekap per metode
        buat_label(self.isi, "Pendapatan per Metode Bayar", (FONT, 11, "bold"), PINK).pack(
            anchor="w", padx=24, pady=(16, 4))
        for nama in per_metode:
            buat_label(self.isi, "- " + nama + " : " + rupiah(per_metode[nama]),
                       (FONT, 10), ABU).pack(anchor="w", padx=24)


# =============================================================================
# MENJALANKAN APLIKASI
# =============================================================================

if __name__ == "__main__":
    aplikasi = Aplikasi()
    aplikasi.mainloop()