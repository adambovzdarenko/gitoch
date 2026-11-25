import os
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

OAEP = padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None)

def czytaj(sciezka):
    with open(sciezka, "rb") as f:
        return f.read()

def odszyfruj(dane, prywatny):
    k = prywatny.key_size // 8
    if len(dane) < 2:
        raise ValueError("brak naglowka")
    L = int.from_bytes(dane[:2], "big")
    if L != k:
        raise ValueError("bledne L")
    if len(dane) < L + 30:
        raise ValueError("plik uciety")
    klucz_aes = prywatny.decrypt(dane[2:2 + L], OAEP)
    nonce = dane[2 + L:2 + L + 12]
    return L, AESGCM(klucz_aes).decrypt(nonce, dane[2 + L + 12:], None)

def zaszyfruj(tekst, publiczny):
    klucz_aes = AESGCM.generate_key(bit_length=256)
    nonce = os.urandom(12)
    zk = publiczny.encrypt(klucz_aes, OAEP)
    return len(zk).to_bytes(2, "big") + zk + nonce + AESGCM(klucz_aes).encrypt(nonce, tekst, None)

prywatny = serialization.load_pem_private_key(czytaj("pliki-dla-studentow/klucz_prywatny.pem"), b"Lab8-cwiczenie")
paczka = czytaj("pliki-dla-studentow/paczka.bin")
L, tekst = odszyfruj(paczka, prywatny)
tekst = tekst.decode("utf-8")
print("L paczka.bin =", L)
print(tekst)

for linia in tekst.splitlines():
    if "kontrolne" in linia:
        slowo = linia.split(":")[-1].strip()
publiczny = serialization.load_pem_public_key(czytaj("pliki-dla-studentow/klucz_prowadzacego.pem"))
odp = zaszyfruj(f"{slowo}\nadambovzdarenko".encode("utf-8"), publiczny)
with open("odpowiedz.bin", "wb") as f:
    f.write(odp)
print("L odpowiedz.bin =", int.from_bytes(odp[:2], "big"), ", rozmiar =", len(odp), "B")

kopia = bytearray(paczka)
kopia[-20] ^= 1
try:
    odszyfruj(bytes(kopia), prywatny)
    print("zmieniony kryptogram: przyjety")
except Exception as ex:
    print("zmieniony kryptogram: odrzucony", type(ex).__name__)
try:
    odszyfruj(paczka[:100], prywatny)
except Exception as ex:
    print("uciety plik: odrzucony", ex)
