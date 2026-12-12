"""Проверка арифметики «Hashcover / P-521» для баунти AIBTC.

Вопрос баунти: правда ли, что отказ от P-521 замедляет миграцию примерно в 20 раз
и что stateless SHRINCS стоит 29x от подписи P-521 (и 20x от гибрида)?

Все размеры — из первоисточников, ссылки в SIZES. Скрипт ничего не выдумывает:
он пересчитывает заявленные отношения и показывает, какие из них держатся.
"""

from __future__ import annotations

import json

# --- размеры в байтах (первоисточники) -------------------------------------
SIZES = {
    # SHRINCS BIP v0.2.0 (github.com/SHRINCS/shrincs-bip, SHRINCS.md):
    # "Public key 48 bytes", "Stateful signature 548-4619", "Stateless 5777".
    "shrincs_pk": 48,
    "shrincs_sf_min": 548,
    "shrincs_sf_max": 4619,
    "shrincs_sl": 5777,
    # BIP-340 Schnorr: 64-байтная подпись.
    "schnorr_sig": 64,
    # P-521: две координаты по 66 байт.
    "p521_sig": 132,
    # Гибрид P-521 + secp256k1: обе подписи в одном листе.
    "p521_hybrid_sig": 132 + 64,
}

# --- vbytes спенда из брифа баунти AIBTC (Pathways, case tradeoffs) --------
# "a Taproot spend is about 154 vB, a stateful SHRINCS spend about 298 vB,
#  and a stateless one about 1,605 vB"
VBYTES = {"taproot": 154, "shrincs_stateful": 298, "shrincs_stateless": 1605}

# --- модель миграции ------------------------------------------------------
# Сколько выходов нужно перевести и какая доля блочного пространства отдана.
EXPOSED_OUTPUTS = 15_000_000  # 15 млн раскрытых выходов (оценка Pathways)
BLOCK_VBYTES = 4_000_000 // 4  # 1M vB в блоке (4M WU)
BLOCKS_PER_DAY = 144


def ratio(a: float, b: float) -> float:
    return a / b


def main() -> dict:
    s = SIZES
    checks = {
        "stateless_SHRINCS / P-521 sig (заявлено 29x)": ratio(s["shrincs_sl"], s["p521_sig"]),
        "stateless_SHRINCS / гибрид P-521+secp (заявлено 20x)": ratio(s["shrincs_sl"], s["p521_hybrid_sig"]),
        "P-521 / Schnorr (заявлено 2x)": ratio(s["p521_sig"], s["schnorr_sig"]),
        "гибрид P-521 / Schnorr (заявлено 3x)": ratio(s["p521_hybrid_sig"], s["schnorr_sig"]),
        "stateful SHRINCS / P-521 (min)": ratio(s["shrincs_sf_min"], s["p521_sig"]),
        "stateful SHRINCS / stateless (min)": ratio(s["shrincs_sf_min"], s["shrincs_sl"]),
    }

    # Ёмкость блока и время миграции при доле блочного пространства.
    rows = []
    for share in (0.25, 1.0):
        capacity = BLOCK_VBYTES * share
        for name, vb in VBYTES.items():
            per_block = capacity / vb
            blocks = EXPOSED_OUTPUTS / per_block
            rows.append(
                {
                    "space_share": share,
                    "scheme": name,
                    "vbytes": vb,
                    "spends_per_block": round(per_block, 1),
                    "days": round(blocks / BLOCKS_PER_DAY, 2),
                }
            )

    slow = rows[[r["scheme"] for r in rows].index("shrincs_stateless")]["days"] / rows[
        [r["scheme"] for r in rows].index("taproot")
    ]["days"]

    print("=== отношения размеров ===")
    for name, value in checks.items():
        print(f"  {name:58s} {value:7.2f}x")
    print()
    print("=== миграция 15 000 000 выходов ===")
    for row in rows:
        print(
            f"  доля {row['space_share']:.0%} | {row['scheme']:18s} "
            f"{row['vbytes']:5d} vB | {row['spends_per_block']:8.1f} в блок | {row['days']:8.2f} дней"
        )
    print()
    print(f"=== stateless против Taproot при полном блоке: {slow:.1f}x медленнее ===")
    return {"ratios": checks, "migration": rows, "slowdown_full_block": slow}


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False, indent=2))
