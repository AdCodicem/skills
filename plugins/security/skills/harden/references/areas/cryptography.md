# Cryptography

Requirements: ASVS 5.0 V11 (Cryptography); Top 10:2025 A04 Cryptographic
Failures.

The rule: use the platform's high-level APIs and well-reviewed libraries;
never write a cryptographic construction.

## Checks

| Check | From | Evidence |
| --- | --- | --- |
| No home-made cryptography: no custom encryption scheme, no hand-rolled token signing or password hashing | L1 | Code combining primitives (`Aes`, `HMAC`, `SHA*`) by hand |
| Approved algorithms only: AES-GCM or ChaCha20-Poly1305 for encryption, SHA-256 or better for hashing, HMAC-SHA-256 for MACs, RSA 3072+ or ECDSA P-256+ or Ed25519 for signatures; no MD5, SHA-1, DES, 3DES, RC4, ECB mode | L1 | Detection rule `weak-hash` (MD5 or SHA-1 for non-security uses such as ETags is acceptable: say so) |
| Random values for tokens, identifiers that must be unguessable and keys come from a cryptographically secure generator | L1 | `Random`, `Math.random`, `random.random` used for tokens |
| Keys are generated with enough entropy, stored in a key store or the secret store, never in code; each key has a purpose, a rotation period and a version | L2 | Key material in configuration |
| Data encryption uses envelope encryption with a key in a KMS or HSM where the platform offers it | L3 | Encryption code |
| Secrets compared in constant time | L2 | String equality on tokens, signatures, API keys |
| TLS settings follow [deployment](deployment.md); certificate validation is never disabled | L1 | Detection rule `tls-validation-disabled` |
| A cryptographic inventory lists the algorithms, keys and libraries in use, for crypto agility (post-quantum migration) | L3 | Documentation |

## Fixes

- Replace custom constructions with the platform API (in .NET, the Data
  Protection API for application-level protection of tokens and cookies;
  `AesGcm` only when interoperability needs raw encryption).
- Replace non-cryptographic randomness used for secrets with the platform's
  CSPRNG.
- Move keys to the secret store or KMS, with a rotation procedure.

## Verify

- A search for the forbidden algorithms and insecure random sources returns
  only documented non-security uses.
- Encrypted data written before a key rotation can still be read after it.

## Sources

[OWASP Cryptographic Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html),
[NIST SP 800-131A Rev. 2](https://csrc.nist.gov/pubs/sp/800/131/a/r2/final),
[NIST post-quantum standards (FIPS 203, 204, 205)](https://csrc.nist.gov/projects/post-quantum-cryptography).
