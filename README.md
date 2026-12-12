# Hashcover: does dropping P-521 make migration ~20x slower?

Arithmetic check of the size claims behind the Hashcover bounty (Pathways, case `hashcover`).

## Sources (primary only)

- SHRINCS BIP v0.2.0, `SHRINCS.md` — public key 48 B; stateful signature 548–4,619 B;
  stateless signature 5,777 B. https://github.com/SHRINCS/shrincs-bip
- BIP-340 Schnorr signature: 64 B.
- P-521: two 66-byte scalars = 132 B signature.
- Spend sizes (vB) from the bounty brief: Taproot ~154 vB, stateful SHRINCS ~298 vB,
  stateless SHRINCS ~1,605 vB.

## Results

| Comparison | Value | Brief claims |
|---|---|---|
| stateless SHRINCS / P-521 signature | **43.8x** | 29x |
| stateless SHRINCS / P-521+secp256k1 hybrid signature | **29.5x** | 20x |
| P-521 / Schnorr | **2.06x** | ~2x (holds) |
| P-521 hybrid / Schnorr | **3.06x** | ~3x (holds) |
| migration slowdown, stateless vs Taproot spends | **10.4x** | ~20x |

The 10.4x is exactly the vB ratio (1,605 / 154): capacity is linear in witness size, so the
slowdown cannot exceed it without an extra assumption. The 20x figure therefore needs a
baseline of about 289 B per spend; against the spend sizes in the brief the migration is
10.4x slower, not 20x.

## Reproduce

```bash
python3 p521_claim.py
```

`output.txt` is the raw run.
