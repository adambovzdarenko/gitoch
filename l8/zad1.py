import time

def potega(a, b, n):
    wynik = 1
    a = a % n
    while b > 0:
        if b % 2 == 1:
            wynik = wynik * a % n
        a = a * a % n
        b = b // 2
    return wynik

def faktoryzacja(n):
    if n % 2 == 0:
        return 2
    i = 3
    while i * i <= n:
        if n % i == 0:
            return i
        i += 2
    return None

assert potega(4, 13, 497) == 445
assert potega(7, 0, 11) == 1
print("Test potegowania: OK")

dane = {}
for linia in open("pliki-dla-studentow/male_rsa.txt", "rb").read().decode().splitlines():
    if "=" in linia:
        k, v = linia.split("=")
        dane[k.strip()] = v.strip()
n = int(dane["n"])
e = int(dane["e"])
c = [int(x) for x in dane["c"].split(",")]

t = time.perf_counter()
p = faktoryzacja(n)
t = time.perf_counter() - t
q = n // p
assert p * q == n
phi = (p - 1) * (q - 1)
d = pow(e, -1, phi)
assert e * d % phi == 1

tekst = b"".join(potega(x, d, n).to_bytes(4, "big") for x in c).decode("utf-8")
print("p =", p)
print("q =", q)
print("phi =", phi)
print("d =", d)
print("(e*d) mod phi =", e * d % phi)
print(f"czas faktoryzacji = {t:.4f} s")
print("tekst:", tekst)
