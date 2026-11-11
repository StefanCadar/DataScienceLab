#!/usr/bin/env python3
"""Solution + verification for js-safe-1 (Google CTF 2018 Beginners Quest).

The page accepts a flag CTF{<pw>} and runs an obfuscated VM (x()) over <pw>.
From generate.py we know that VM only checks SHA-256(<pw>) == SHA-256('Passw0rd!'),
so the accepted password is 'Passw0rd!' and the flag is CTF{__WPB_RUNTIME_FLAG_PLACEHOLDER__}.

On success the page AES-CBC-decrypts the embedded `secret` with
key = SHA-256(<pw>) and the embedded iv, revealing the stored content.
This script reproduces that decryption to PROVE the password is correct:
a correct password yields readable plaintext.

Run:  python solve.py   (requires: pip install pycryptodome)
"""
import hashlib
from Crypto.Cipher import AES

# Constants copied verbatim from src/js_safe_1.html
IV = bytes([211,42,178,197,55,212,108,85,255,21,132,210,209,137,37,24])
SECRET = bytes([26,151,171,117,143,168,228,24,197,212,192,15,242,175,113,59,
                102,57,120,172,50,64,201,73,39,92,100,64,172,223,46,189,
                65,120,223,15,34,96,132,7,53,63,227,157,15,37,126,106])

# Recovered from src/generate.py: the VM compares SHA-256(pw) to SHA-256('Passw0rd!')
PASSWORD = "Passw0rd!"

def solve():
    key = hashlib.sha256(PASSWORD.encode()).digest()
    pt = AES.new(key, AES.MODE_CBC, IV).decrypt(SECRET)
    pad = pt[-1]
    if 1 <= pad <= 16:
        pt = pt[:-pad]
    content = pt.decode("utf-8")        # raises if password were wrong -> verification
    return f"CTF{{{PASSWORD}}}", content

if __name__ == "__main__":
    flag, content = solve()
    print("password  :", PASSWORD)
    print("flag      :", flag)
    print("safe says :", content)
    assert content.isprintable() and content, "decryption produced garbage -> wrong password"
    print("\n[OK] password verified: AES-CBC decryption produced readable plaintext.")
