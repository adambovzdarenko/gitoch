import os
import sys
import time
import hashlib
import statistics
from concurrent.futures import ProcessPoolExecutor
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding

KEY = bytes.fromhex("603deb1015ca71be2b73aef0857d77811f352c073b6108d72d9810a30914dff4")
IV = bytes.fromhex("000102030405060708090a0b0c0d0e0f")
NONCE = bytes.fromhex("f0f1f2f3f4f5f6f7")
CHUNK = 65536
WORKERS = 4
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pliki-dla-studentow")


def sha(b):
    return hashlib.sha256(b).hexdigest()[:16]


def distinct_blocks(b):
    return len({b[i:i + 16] for i in range(0, len(b), 16)})


def split(data, size):
    return [(i, data[i:i + size]) for i in range(0, len(data), size)]


def ecb(data):
    e = Cipher(algorithms.AES(KEY), modes.ECB()).encryptor()
    return e.update(data) + e.finalize()


def ecb_job(job):
    return ecb(job[1])


def cbc_dec(iv, data):
    d = Cipher(algorithms.AES(KEY), modes.CBC(iv)).decryptor()
    return d.update(data) + d.finalize()


def cbc_job(job):
    return cbc_dec(job[0], job[1])


def unpad(data):
    u = padding.PKCS7(128).unpadder()
    return u.update(data) + u.finalize()


def ctr(offset, data):
    counter = NONCE + (offset // 16).to_bytes(8, "big")
    e = Cipher(algorithms.AES(KEY), modes.CTR(counter)).encryptor()
    return e.update(data) + e.finalize()


def ctr_job(job):
    return ctr(job[0], job[1])


def zadanie1(pool):
    data = open(os.path.join(DIR, "dane.bin"), "rb").read()
    par = b"".join(pool.map(ecb_job, split(data, CHUNK)))
    seq = ecb(data)
    open("ecb.bin", "wb").write(par)
    print("Zadanie 1 (ECB)")
    print("  identyczne:", par == seq)
    print("  SHA-256:", sha(par))
    print("  rozne bloki:", distinct_blocks(par), "/", len(par) // 16)


def zadanie2(pool):
    c = open(os.path.join(DIR, "cbc.bin"), "rb").read()
    jobs = []
    for o in range(0, len(c), CHUNK):
        iv = IV if o == 0 else c[o - 16:o]
        jobs.append((iv, c[o:o + CHUNK]))
    par = unpad(b"".join(pool.map(cbc_job, jobs)))
    seq = unpad(cbc_dec(IV, c))
    open("cbc_odszyfrowany.txt", "wb").write(par)
    print("Zadanie 2 (CBC)")
    print("  identyczne:", par == seq)
    print("  dlugosc:", len(par))
    print("  SHA-256:", sha(par))
    print("  ostatni wiersz:", par.decode("utf-8").rstrip("\n").split("\n")[-1])


def zadanie3(pool):
    data = open(os.path.join(DIR, "dane.bin"), "rb").read()
    par = b"".join(pool.map(ctr_job, split(data, CHUNK)))
    seq = ctr(0, data)
    open("ctr.bin", "wb").write(par)
    print("Zadanie 3 (CTR)")
    print("  identyczne:", par == seq)
    print("  SHA-256:", sha(par))
    print("  rozne bloki:", distinct_blocks(par), "/", len(par) // 16)


def run_pool(pool, data, size):
    return b"".join(pool.map(ctr_job, split(data, size)))


def pomiar(size):
    data = os.urandom(8 * 1048576)
    mib = len(data) / 1048576
    ref = ctr(0, data)
    print("Pomiar CTR 8 MiB, porcja", size, "B, rdzenie:", os.cpu_count())

    times = []
    for _ in range(3):
        t = time.perf_counter()
        out = ctr(0, data)
        times.append(time.perf_counter() - t)
        assert out == ref
    m = statistics.median(times)
    print(f"  sekwencyjnie: {m:.4f} s, {mib / m:.1f} MiB/s")

    for w in (1, 4):
        proc, total = [], []
        for _ in range(3):
            t0 = time.perf_counter()
            pool = ProcessPoolExecutor(w)
            list(pool.map(ctr_job, [(0, b"\0" * 16)] * w))
            t1 = time.perf_counter()
            out = run_pool(pool, data, size)
            t2 = time.perf_counter()
            pool.shutdown()
            t3 = time.perf_counter()
            assert out == ref
            proc.append(t2 - t1)
            total.append(t3 - t0)
        mp, mt = statistics.median(proc), statistics.median(total)
        print(f"  pula {w}: przetwarzanie {mp:.4f} s ({mib / mp:.1f} MiB/s), "
              f"calosc {mt:.4f} s ({mib / mt:.1f} MiB/s)")


if __name__ == "__main__":
    with ProcessPoolExecutor(WORKERS) as pool:
        zadanie1(pool)
        zadanie2(pool)
        zadanie3(pool)
    pomiar(int(sys.argv[1]) if len(sys.argv) > 1 else 1048576)
