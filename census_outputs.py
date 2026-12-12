"""Свежая выборка выходов из последних блоков: где пересылка дороже самого выхода.

Задача баунти (hashcover, пункт c): посчитать выходы, у которых стоимость пересылки при
10/50/200 sat/vB превышает сам выход, для каждого типа подписи.

Метод: берём последние блоки, случайно выбираем транзакции, у каждой смотрим выходы
(value + тип скрипта). Для каждого выхода считаем vB пересылки в P2MR с данной подписью и
сравниваем с его стоимостью.
"""

from __future__ import annotations

import json
import random
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

API = "https://mempool.space/api"
UA = {"User-Agent": "m2m-agent/0.1"}

# Базовый расход на вход P2MR с Schnorr (154 vB) — из брифа баунти.
BASE_VB = 154
# Прирост к vB для каждой схемы: (байты подписи сверх 64) / 4.
SCHEMES = {
    "k1": 154,
    "p521": BASE_VB + round(68 / 4),          # 132 B подпись против 64
    "hybrid": BASE_VB + round(132 / 4),       # 132 B P-521 + 64 B k1
    "shrincs_stateful": 298,                  # из брифа
    "shrincs_stateless": 1605,                # из брифа
}
FEERATES = (10, 50, 200)
SAMPLE_PER_BLOCK = 120
BLOCKS = 2


def get_json(url: str, retries: int = 3) -> dict | list:
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as response:
                return json.loads(response.read().decode())
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                time.sleep(5 * (attempt + 1))
                continue
            raise
        except Exception:  # noqa: BLE001
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"не удалось получить {url}")


def main(seed: int = 20261212) -> int:
    tip = get_json(f"{API}/blocks/tip/height")
    print("tip:", tip)
    blocks = get_json(f"{API}/v1/blocks/{tip}") or []
    hashes = [b["id"] for b in blocks[:BLOCKS]]
    print("блоки:", hashes)

    rng = random.Random(seed)
    outputs: list[dict] = []
    for block_hash in hashes:
        txids = get_json(f"{API}/block/{block_hash}/txids")
        sample = rng.sample(txids, min(SAMPLE_PER_BLOCK, len(txids)))
        for txid in sample:
            try:
                tx = get_json(f"{API}/tx/{txid}")
            except Exception:  # noqa: BLE001
                continue
            for index, out in enumerate(tx.get("vout", [])):
                kind = out.get("scriptpubkey_type") or ""
                if kind in ("op_return", "nulldata"):
                    continue
                outputs.append({"txid": txid, "vout": index, "value": out.get("value") or 0, "type": kind})

    print("выходов в выборке:", len(outputs))
    total_sats = sum(o["value"] for o in outputs)

    rows = []
    for name, vb in SCHEMES.items():
        for feerate in FEERATES:
            cost = vb * feerate
            stranded = [o for o in outputs if o["value"] < cost]
            rows.append(
                {
                    "scheme": name,
                    "vbytes": vb,
                    "feerate": feerate,
                    "stranded_count": len(stranded),
                    "stranded_pct": round(100 * len(stranded) / len(outputs), 2),
                    "stranded_sats": sum(o["value"] for o in stranded),
                }
            )

    result = {
        "tip": tip,
        "blocks": hashes,
        "sample_outputs": len(outputs),
        "sample_sats": total_sats,
        "rows": rows,
    }
    out = Path(__file__).with_name("census.json")
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    for row in rows:
        print(
            f"  {row['scheme']:18s} {row['vbytes']:5d} vB @ {row['feerate']:3d} sat/vB | "
            f"застрянет {row['stranded_count']:5d} ({row['stranded_pct']:5.1f}%) | "
            f"{row['stranded_sats'] / 1e8:10.4f} BTC"
        )
    print("файл:", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
