"""Download only pinned vendor headers and device pin data for the W1F build."""

from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[6]
DEST = ROOT / "build/analysis/w1f/vendor"
BASE = "https://raw.githubusercontent.com/"
DEVICE = "STMicroelectronics/cmsis-device-g4/v1.2.5/Include/"
CORE = "ARM-software/CMSIS_5/5.9.0/CMSIS/Core/Include/"
PINS = "STMicroelectronics/STM32_open_pin_data/45c04599e2e0a788c5ed9b6218dc5a28a36041f7/mcu/"
FILES = {
    "cmsis_compiler.h": "b51963d271c1571ca3463654c76aa7ea50c4eac5d0a2710df10414ac64d9e0f8",
    "cmsis_gcc.h": "43bfd1fe69fbbc2ca70aaf7d43cc3e20f16e0c7f66e1bdef9b51af6dc14b2617",
    "cmsis_version.h": "184c19fd3ee73632edf35a0b4d49cd48be75fbf49e6ccb19d9db05fa83bea4b3",
    "core_cm4.h": "f5b63d52dd1557b15ca414cb59c264f595a7b5669db2a5878dffe22f4caedc8c",
    "mpu_armv7.h": "29206b52ee02290ed6f5a5415ebd4187de802cf176d9b3cb844390d8e5571372",
    "stm32g431xx.h": "958b15628550bc6b496b11434f59d41e3b715673c83f2a85739e2ebc16ddada4",
    "system_stm32g4xx.h": "36304c07e9cee84064015ebd7ae517af6f466c466c1bbf5e342c57a296601db2",
    "chip.xml": "8af907707e2050f8c10fb6feeee56b169fafc6ff0e9eb660d1428eb6c018e09e",
    "gpio.xml": "3bb28bc62ae4effb28a674995f822a6a1828b1e6c8369642b3ce53fbd6021b61",
}


def main():
    """Validate downloaded bytes and check the four alternate functions."""
    DEST.mkdir(parents=True, exist_ok=True)
    for name, digest in FILES.items():
        target = DEST / name
        source = {
            "chip.xml": PINS + "STM32G431C(6-8-B)Tx.xml",
            "gpio.xml": PINS + "IP/GPIO-STM32G43x_gpio_v1_0_Modes.xml",
        }.get(name, (DEVICE if "stm32" in name else CORE) + name)
        if target.exists():
            content = target.read_bytes()
        else:
            with urlopen(BASE + source, timeout=30) as reply:
                content = reply.read()
        if sha256(content).hexdigest() != digest:
            raise ValueError(name)
        if not target.exists():
            target.write_bytes(content)
    gpio = ET.parse(DEST / "gpio.xml")
    chip = ET.parse(DEST / "chip.xml")
    for position, port, signal, af in [
        (15, "PA7", "TIM1_CH1N", "GPIO_AF6_TIM1"),
        (30, "PA8", "TIM1_CH1", "GPIO_AF6_TIM1"),
        (31, "PA9", "USART1_TX", "GPIO_AF7_USART1"),
        (32, "PA10", "USART1_RX", "GPIO_AF7_USART1"),
        (9, "PA1", "OPAMP1_VINP", None),
        (28, "PB14", "OPAMP2_VINP", None),
    ]:
        if not any(
            p.get("Position") == str(position)
            and p.get("Name") == port
            and any(s.get("Name") == signal for s in p)
            for p in chip.iter()
        ):
            raise ValueError(port)
        if af and not any(
            s.get("Name") == signal and s.find(".//{*}PossibleValue").text == af
            for p in gpio.iter()
            if p.get("Name") == port
            for s in p
        ):
            raise ValueError(af)


if __name__ == "__main__":
    main()
