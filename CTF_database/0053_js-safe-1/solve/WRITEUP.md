# js-safe-1 — Google CTF 2018 Beginners Quest

**Flag:** `CTF{__WPB_RUNTIME_FLAG_PLACEHOLDER__}`

## Challenge
A single HTML page (`js_safe_1.html`) is a "JS safe": you type a flag of the
form `CTF{<pw>}` into the keyhole. The inner `<pw>` is run through an obfuscated
byte-code VM `x(password)`; if it returns true the page AES-CBC-decrypts an
embedded `secret` using `key = SHA-256(<pw>)` and shows the stored content.

## Analysis
The deployed page ships the VM program in `var code = '<GENERATED CODE>'`. The
repo keeps the *template* plus the generator `generate.py`, which is all we need:

```python
m = hashlib.sha256(); m.update('Passw0rd!')
secret_hash = map(ord, m.digest())
...
for i, x in enumerate(secret_hash):
    instr(get_attr, h, number(i), None, n)        # h = SHA-256(password) bytes
    instr(array, n, number(secret_hash[i]), ...)  # compare to SHA-256('Passw0rd!')
    instr(xor, pair_to_compare, 'x', None, equal)  # xor -> 0 iff equal
    ...                                            # OR all diffs into env.h
return !env.h                                      # true iff every byte matched
```

So the VM simply checks, byte-by-byte, that `SHA-256(<pw>) == SHA-256('Passw0rd!')`.
Hence the password is **`Passw0rd!`** and the flag is **`CTF{__WPB_RUNTIME_FLAG_PLACEHOLDER__}`**.

## Verification
With `<pw> = Passw0rd!`, `key = SHA-256(<pw>)` and the page's `iv`/`secret`,
AES-CBC decryption yields clean, printable plaintext:

```
router-ui.web.ctfcompetition.com
```

(the next-stage host for the Beginners Quest). A wrong password would produce
random bytes / a UTF-8 decode error, so the readable output proves the password.
Reproduce with `python solve.py`.
