# pi-top [4] on Trixie

> [!WARNING]
> **EXPERIMENTAL!** These features may work, or they may not. They may also make your pi-top reach Mars, or run away and elope to marry a
> sentient A.I. and have little crypto mining babies.
>
> These features are not made by pi-top. Please don't ask them for help.

<p align="center">
  <img src="docs/experimental.svg" width="800"
       alt="Comic in four panels: a small gadget with a screen shrugs, flies to Mars, marries a sentient A.I. and has crypto mining babies.">
</p>

We are making the pi-top [4] work on Raspberry Pi OS Trixie, 64-bit Lite.

## How this started

We had managed to give the original pi-top laptop a new life with [uChip and his ceed-hub project](https://github.com/uChip/pi-top-ceed-hub),
and that inspired us to try the same with the newer hardware. We also had a practical reason: some projects we want to run on it no longer
support Bookworm, the newest system you can get for the pi-top [4] from pi-top. One of them is
[Little Backup Box](https://github.com/outdoorbits/little-backup-box).

So on Christmas Day, still under the effects of far too much festive food, we went on a crusade to make it work.

*This project is fuelled by reheated Christmas Eve food and antacid.*

The longer version, with photos and a short video: [the Christmas story](docs/story.md) ([original on the pi-top forum](https://forum.pi-top.com/t/a-christmas-experiment-pi-top-4-on-raspberry-pi-os-trixie/2855/4)).
pi-top's CEO answered it: [the answer](docs/story.md#pi-top-answered) ([original on the pi-top forum](https://forum.pi-top.com/t/a-christmas-experiment-pi-top-4-on-raspberry-pi-os-trixie/2855/5)).
What it became next, a backup box: [the show and tell post](docs/show-and-tell.md) ([original in Little Backup Box's discussions](https://github.com/outdoorbits/little-backup-box/discussions/429)).

## Our hardware

- A pi-top [4] with a Raspberry Pi 4 (8 GB)
- Its small built-in screen and four buttons
- Its built-in battery, speaker and fan
- A spare 32 GB microSD card, so that the original card stays untouched

That is the only machine this has been tried on.

## What works

- **Works:** small screen, buttons, pi-top's menu, battery level, fan, speaker, power button, Wi-Fi hotspot.
- **Experimental and flaky:** Bluetooth headphones, phone and mouse. Very flaky. You read the warning.
- **Experimental:** joining a Wi-Fi network, and signing in to Tailscale, from the small screen.
- **Tried once:** an HDMI monitor with the desktop added (not part of the installer), and the menu's Reset Display.
- **Not tested:** VNC, the kit demos with their parts.

## What we added

New in pi-top's menu:

- **Temperature** on the main screen, with its own page under System
- **Fan** setting: Auto, Medium or High
- **Wi-Fi on/off** and **Bluetooth on/off** switches
- $\color{orange}{\textsf{\textbf{EXPERIMENTAL}}}$ section:
  - Join a Wi-Fi network: choose it and enter its password with the four buttons (the password is shown while you type)
  - Forget a saved Wi-Fi network
  - Pair a phone, earphones or a mouse
  - Choose where the sound goes, and change the volume
  - With [Tailscale](INSTALL.md#optional-tailscale) installed: sign the pi-top in to your own account by scanning a code with your phone
  - **Check update:** how many updates are waiting and whether they are likely to undo our fixes (SAFE, LOOK FIRST or WAIT). It installs
    nothing. It needs the internet, and the verdict is our best judgement, not a guarantee
    
    $\color{orange}\boldsymbol{\mathsf{(YOU\ HAVE\ BEEN\ WARNED)}}$ 🚀🤖💸🙈🤷‍♂️💀🔥💥

Fixed so that it behaves on Trixie:

- pi-top's packages now install, and the small screen works with Trixie's newer Python parts
- Games can use the screen again, and Pong no longer loses its ball for good
- Cloudflare DNS and the Wi-Fi hotspot work
- Further no longer restarts when it is switched off, and we added a setup that runs it as a user of its own, without `sudo` and
  without access to your home folder. It still has no password, so [use it only on a network you trust](INSTALL.md#optional-further)

## Before you try it

**[How to try it yourself](INSTALL.md).** You get pi-top's software from pi-top, and our scripts in [`trixie/`](trixie/) change that copy on
your own device. [The technical notes](HANDOVER.md) explain what each one does. After you have fetched pi-top's packages, one command does our
part. We have tried that once on a freshly written card.

**Use a spare card**, so that your original one stays as the way back. Your future self will thank you.

**Start with a freshly written copy of Raspberry Pi OS Trixie Lite (64-bit).** We have not tried it on a system that was already in use, or
on the desktop version.

This is not an official pi-top project. pi-top's own software is at https://github.com/pi-top.

## Who did what

- [munecito](https://github.com/munecito): the ideas, the decisions and the testing on the pi-top.
- [Claude](https://claude.com/claude-code), Anthropic's AI, working in Claude Code: most of the heavy work, the scripts and the documentation.

## Licence

[Apache 2.0](LICENSE) for the original work here. See [NOTICE](NOTICE) about the lines from pi-top's software.
