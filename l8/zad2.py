import os
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.exceptions import InvalidSignature

PSS = padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=32)

def weryfikuj(klucz, dane, podpis):
    try:
        klucz.verify(podpis, dane, PSS, hashes.SHA256())
        return "OK"
    except InvalidSignature:
        return "BŁĄD"

def czytaj(sciezka):
    with open(sciezka, "rb") as f:
        return f.read()

def zapisz(sciezka, dane):
    with open(sciezka, "wb") as f:
        f.write(dane)

klucz = serialization.load_pem_public_key(czytaj("pliki-dla-studentow/klucz_podpisu.pem"))
katalog = "pliki-dla-studentow/dokumenty"
for nazwa in sorted(os.listdir(katalog)):
    if nazwa.endswith(".txt"):
        sciezka = os.path.join(katalog, nazwa)
        print(nazwa, weryfikuj(klucz, czytaj(sciezka), czytaj(sciezka + ".sig")))

if not os.path.exists("moj_klucz_prywatny.pem"):
    prywatny = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    zapisz("moj_klucz_prywatny.pem", prywatny.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
prywatny = serialization.load_pem_private_key(czytaj("moj_klucz_prywatny.pem"), None)
publiczny = prywatny.public_key()
zapisz("moj_klucz_publiczny.pem", publiczny.public_bytes(
    serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))

tresc = "Laboratorium 8: adambovzdarenko".encode("utf-8")
zapisz("podpis.txt", tresc)
podpis = prywatny.sign(tresc, PSS, hashes.SHA256())
zapisz("podpis.txt.sig", podpis)
print("dlugosc podpisu:", len(podpis), "B")

print("podpis.txt przed zmiana:", weryfikuj(publiczny, czytaj("podpis.txt"), czytaj("podpis.txt.sig")))
kopia = bytearray(czytaj("podpis.txt"))
kopia[0] ^= 1
print("kopia podpis.txt po zmianie 1 bajtu:", weryfikuj(publiczny, bytes(kopia), czytaj("podpis.txt.sig")))
