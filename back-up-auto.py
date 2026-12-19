import os
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox

source = ""
backup = ""
pelna = ""
przyrostowa = ""
roznicowa = ""
log_pole = None
etykieta_zrodlo = None
etykieta_backup = None

#ta funkcja wypisuje komunikat w oknie GUI, a jak okna nie ma to na konsole
def log(tekst):
   if log_pole is not None:
       log_pole.config(state="normal")
       log_pole.insert("end", tekst + "\n")
       log_pole.see("end")
       log_pole.config(state="disabled")
   else:
       print(tekst)

#ta funkcja sprawdza czy plik jest nowy albo zmieniony
#porownuje rozmiar i czas modyfikacji z plikiem wzorowym, None znaczy brak wzoru
def czy_zmieniony(sciezka, wzor):
   if wzor is None:
       #brak wzoru czyli plik jest nowy
       return True
   dane = os.stat(sciezka)
   dane_wzoru = os.stat(wzor)
   return dane.st_size != dane_wzoru.st_size or dane.st_mtime_ns != dane_wzoru.st_mtime_ns

#ta funkcja szuka pliku o tej samej nazwie w folderach z listy "zrodla"
#zwraca pierwsza znaleziona sciezke, a jak nigdzie nie ma to zwraca None
def znajdz_wzor(nazwa, zrodla):
   for katalog in zrodla:
       kandydat = os.path.join(katalog, nazwa)
       if os.path.isfile(kandydat):
           return kandydat
   return None

#ta funkcja kopiuje jeden plik do folderu "miejsce" z zachowaniem dat
#jak trzeba to tworzy brakujace foldery po drodze
def kopiuj_plik(sciezka, nazwa, miejsce):
   nowy_plik = os.path.join(miejsce, nazwa)
   os.makedirs(os.path.dirname(nowy_plik), exist_ok=True)
   shutil.copy2(sciezka, nowy_plik)

#ta funkcja szuka plikow zmienionych od kopi pelnej i kopiuje tylko jeden
#czyli ten ktory byl zmieniony jako ostatni (ma najnowszy czas modyfikacji)
def kopiuj_ostatni_zmieniony():
   #najpierw czyscimy stara kopia roznicowa
   if os.path.exists(roznicowa):
       shutil.rmtree(roznicowa)
   #tu zbieramy wszystkie zmienione i nowe pliki
   zmienione = []
   for folder, dirs, files in os.walk(source):
       for file in files:
           sciezka = os.path.join(folder, file)
           nazwa = os.path.relpath(sciezka, source)
           #porownujemy z kopia w PELNA (jak jej nie ma to wzor jest None)
           wzor = os.path.join(pelna, nazwa)
           if not os.path.isfile(wzor):
               wzor = None
           if czy_zmieniony(sciezka, wzor):
               zmienione.append((os.stat(sciezka).st_mtime_ns, nazwa, sciezka))
   #jak nic sie nie zmienilo to nic nie kopiujemy
   if not zmienione:
       log("Brak zmienionych plikow!")
       return
   #bierzemy tylko jeden plik - ten z najwiekszym czasem modyfikacji
   _, nazwa, sciezka = max(zmienione)
   kopiuj_plik(sciezka, nazwa, roznicowa)

#ta funkcja kopiuje do "miejsce" tylko te pliki co sie zmienily albo sa nowe
#"zrodla" to lista folderow gdzie szukamy wzoru (np. PRZYROSTOWA i PELNA)
def kopiuj_zmiany(miejsce, zrodla):
   #idziemy po wszystkich plikach w folderze zrodlowym
   for folder, dirs, files in os.walk(source):
       for file in files:
           sciezka = os.path.join(folder, file)
           nazwa = os.path.relpath(sciezka, source)
           #szukamy wzoru i kopiujemy jak plik jest nowy albo zmieniony
           wzor = znajdz_wzor(nazwa, zrodla)
           if czy_zmieniony(sciezka, wzor):
               kopiuj_plik(sciezka, nazwa, miejsce)

#ta funkcja obsluguje przycisk wyboru folderu zrodlowego
def wybierz_zrodlo():
   global source
   folder = filedialog.askdirectory(title="Wybierz folder zrodlowy")
   if folder:
       source = folder
       etykieta_zrodlo.config(text=source, fg="black")
       log("Wybrano folder zrodlowy: " + source)

#ta funkcja obsluguje przycisk wyboru folderu backupu
def wybierz_backup():
   global backup, pelna, przyrostowa, roznicowa
   folder = filedialog.askdirectory(title="Wybierz folder backupu")
   if folder:
       backup = folder
       os.makedirs(backup, exist_ok=True)
       pelna = backup + r"\PELNA"
       przyrostowa = backup + r"\PRZYROSTOWA"
       roznicowa = backup + r"\ROZNICOWA"
       etykieta_backup.config(text=backup, fg="black")
       log("Wybrano folder backupu: " + backup)

#ta funkcja obsluguje przycisk kopi pelnej
def zrob_pelna():
   if not source or not os.path.isdir(source):
       messagebox.showwarning("Uwaga", "Najpierw wybierz poprawny folder zrodlowy!")
       return
   if not backup:
       messagebox.showwarning("Uwaga", "Najpierw wybierz folder backupu!")
       return
   try:
       #usuwamy stare kopie zeby nie zostaly stare pliki
       for folder in [pelna, przyrostowa, roznicowa]:
           if os.path.exists(folder):
               shutil.rmtree(folder)
       #kopiujemy caly folder source do PELNA
       shutil.copytree(source, pelna)
       log("Kopia pelna wykonana!")
       messagebox.showinfo("Gotowe", "Kopia pelna wykonana!")
   except OSError as blad:
       log("Blad kopi pelnej: " + str(blad))
       messagebox.showerror("Blad", "Nie udalo sie wykonac kopi pelnej:\n" + str(blad))

#ta funkcja obsluguje przycisk kopi przyrostowej
def zrob_przyrostowa():
   if not os.path.isdir(pelna):
       messagebox.showwarning("Uwaga", "Najpierw wykonaj kopie pelna!")
       return
   try:
       kopiuj_zmiany(przyrostowa, [przyrostowa, pelna])
       log("Kopia przyrostowa wykonana!")
       messagebox.showinfo("Gotowe", "Kopia przyrostowa wykonana!")
   except OSError as blad:
       log("Blad kopi przyrostowej: " + str(blad))
       messagebox.showerror("Blad", "Nie udalo sie wykonac kopi przyrostowej:\n" + str(blad))

#ta funkcja obsluguje przycisk kopi roznicowej
def zrob_roznica():
   if not os.path.isdir(pelna):
       messagebox.showwarning("Uwaga", "Najpierw wykonaj kopie pelna!")
       return
   try:
       kopiuj_ostatni_zmieniony()
       log("Kopia roznicowa wykonana!")
       messagebox.showinfo("Gotowe", "Kopia roznicowa wykonana!")
   except OSError as blad:
       log("Blad kopi roznicowej: " + str(blad))
       messagebox.showerror("Blad", "Nie udalo sie wykonac kopi roznicowej:\n" + str(blad))

#ta funkcja pokazuje ekran powitalny na chwile przed glownym oknem
def pokaz_ekran_powitalny():
   splash = tk.Tk()
   splash.overrideredirect(True)
   szerokosc = 520
   wysokosc = 240
   x = (splash.winfo_screenwidth() - szerokosc) // 2
   y = (splash.winfo_screenheight() - wysokosc) // 2
   splash.geometry(f"{szerokosc}x{wysokosc}+{x}+{y}")
   splash.configure(bg="#1f3b57")
   tk.Label(splash, text="KOPIE ZAPASOWE", font=("Segoe UI", 26, "bold"), fg="white", bg="#1f3b57").pack(pady=(45, 10))
   tk.Label(splash, text="GUI i ekran powitalny zrobione przez AI", font=("Segoe UI", 13), fg="#d6e4f0", bg="#1f3b57").pack()
   tk.Label(splash, text="Pelna  |  Przyrostowa  |  Roznicowa", font=("Segoe UI", 10), fg="#9fc2e0", bg="#1f3b57").pack(pady=(20, 0))
   splash.after(2500, splash.destroy)
   splash.mainloop()

#ta funkcja buduje glowne okno programu z przyciskami i logiem
def zbuduj_okno():
   global log_pole, etykieta_zrodlo, etykieta_backup
   root = tk.Tk()
   root.title("Kopie zapasowe - GUI")
   root.geometry("640x480")
   ramka = tk.Frame(root, padx=12, pady=12)
   ramka.pack(fill="both", expand=True)

   tk.Label(ramka, text="Folder zrodlowy:").pack(anchor="w")
   etykieta_zrodlo = tk.Label(ramka, text="Nie wybrano", fg="gray", anchor="w")
   etykieta_zrodlo.pack(fill="x")
   tk.Button(ramka, text="Wybierz folder zrodlowy...", command=wybierz_zrodlo).pack(anchor="w", pady=(2, 8))

   tk.Label(ramka, text="Folder backupu:").pack(anchor="w")
   etykieta_backup = tk.Label(ramka, text="Nie wybrano", fg="gray", anchor="w")
   etykieta_backup.pack(fill="x")
   tk.Button(ramka, text="Wybierz folder backupu...", command=wybierz_backup).pack(anchor="w", pady=(2, 12))

   przyciski = tk.Frame(ramka)
   przyciski.pack(anchor="w", pady=(0, 12))
   tk.Button(przyciski, text="Kopia pelna", command=zrob_pelna).pack(side="left", padx=(0, 6))
   tk.Button(przyciski, text="Kopia przyrostowa", command=zrob_przyrostowa).pack(side="left", padx=(0, 6))
   tk.Button(przyciski, text="Kopia roznicowa", command=zrob_roznica).pack(side="left")

   tk.Label(ramka, text="Komunikaty:").pack(anchor="w")
   log_pole = tk.Text(ramka, height=10, state="disabled")
   log_pole.pack(fill="both", expand=True)

   tk.Button(ramka, text="Wyjscie", command=root.destroy).pack(anchor="e", pady=(10, 0))
   root.mainloop()

pokaz_ekran_powitalny()
zbuduj_okno()
