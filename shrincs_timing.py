"""Время генерации ключа и подписи SHRINCS на этой машине.

Берём таблицы SHA-256-компрессий из BIP v0.2.0 и умножаем на измеренную скорость
хэширования — получаем, сколько ждать пользователю кошелька.
"""

from __future__ import annotations

import hashlib
import time

# Таблицы BIP SHRINCS v0.2.0: ключ-генерация и подпись, в компрессиях SHA-256.
KEYGEN = {
    "UXMSS depth 31 (budget 32)": 309_054,
    "UXMSS depth 255 (budget 256)": 425_982,
    "BXMSS depth 5 (budget 25)": 309_054,
    "BXMSS depth 10 (budget 210)": 826_878,
    "BXMSS depth 12 (budget 212)": 2_430_462,
    "BXMSS depth 16 (budget 216)": 34_502_142,
    "BXMSS depth 20 (budget 220)": 547_649_022,
}
SIGN = {
    "stateless": 1_707_229,
    "stateful UXMSS d31": 16_510,
    "stateful BXMSS d10": 534_341,
    "stateful BXMSS d20": 547_356_475,
}


def measure_compressions_per_second(samples: int = 64) -> float:
    """Пропускная способность SHA-256: 1 МиБ буфера = 16 384 компрессии, без накладных."""
    block = b"a" * (1 << 20)
    hashlib.sha256(block).digest()
    started = time.perf_counter()
    for _ in range(samples):
        hashlib.sha256(block).digest()
    elapsed = time.perf_counter() - started
    compressions = samples * len(block) // 64
    return compressions / elapsed


def seconds(cost: int, rate: float) -> float:
    return cost / rate


def human(value: float) -> str:
    if value < 1:
        return f"{value * 1000:.0f} мс"
    if value < 90:
        return f"{value:.1f} с"
    if value < 5400:
        return f"{value / 60:.1f} мин"
    return f"{value / 3600:.1f} ч"


def main() -> None:
    rate = measure_compressions_per_second()
    print(f"измерено на этой машине: {rate / 1e6:.1f} млн компрессий SHA-256/с\n")

    # Скорости медленных устройств: SHA-NI кошелёк и микроконтроллер без ускорения.
    devices = {
        "эта машина (Python hashlib)": rate,
        "аппаратный кошелёк с SHA-NI (~30 млн/с)": 30e6,
        "микроконтроллер без ускорения (~0.2 млн/с)": 0.2e6,
    }

    print("=== генерация ключа ===")
    for name, cost in KEYGEN.items():
        row = " | ".join(f"{human(seconds(cost, r)):>9s}" for r in devices.values())
        print(f"  {name:32s} {row}")

    print("\n=== подпись ===")
    for name, cost in SIGN.items():
        row = " | ".join(f"{human(seconds(cost, r)):>9s}" for r in devices.values())
        print(f"  {name:32s} {row}")

    print("\nколонки:", ", ".join(devices))


if __name__ == "__main__":
    main()
