# pi-top [4] on Trixie

Making the pi-top [4] (Raspberry Pi 4) work on Raspberry Pi OS Trixie, 64-bit Lite.

## Status

Tested on one pi-top [4] (Raspberry Pi 4, 8 GB).

- **Works:** small screen, buttons, pi-top's menu, battery level, fan, speaker, power button, Wi-Fi hotspot.
- **Experimental and flaky:** Bluetooth headphones, phone and mouse.
- **Not tested:** monitor, desktop, VNC, the kit demos with their parts.

There is no one-step installer. The scripts in [`trixie/`](trixie/) change pi-top's own packages on your device, and
[the technical notes](HANDOVER.md) explain what each one does. The steps have not been tried again on a second, clean card.

**Use a spare card**, so that your original one stays as the way back.

This is not an official pi-top project. pi-top's own software is at https://github.com/pi-top.

## Licence

[Apache 2.0](LICENSE) for the original work here. See [NOTICE](NOTICE) about the lines from pi-top's software.
