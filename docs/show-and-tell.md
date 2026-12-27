# Little Backup Box on a pi-top [4]: screen, buttons and battery all built in 🎉

First posted in Little Backup Box's [Show and tell](https://github.com/outdoorbits/little-backup-box/discussions/429).
The Backup item it describes is not part of this repository.

Hello everyone!

I'm really happy to share this one: Little Backup Box is running on a **pi-top [4]**, and you can back up a card without a phone or a computer, using only the box itself.

<img width="360" alt="The Backup item on the pi-top's small screen" src="story/1-backup.jpg" />

## Why the pi-top [4] is such a good home for it

It isn't the cheapest way to build a box, but it is a very, very, very good one. **(That said, at today's prices it is probably the cheapest way to have Little Backup Box on a Pi 4 in a rugged box that you can also use for other things: a 4 GB Pi 4 board alone costs more than the whole kit, before you buy a case, a screen, a battery or cables. No 3D printing and no wiring up components.)** It already has almost everything:

- a Raspberry Pi 4 (mine has 8 GB) inside a proper case
- its own battery and power button
- a small OLED screen and four buttons
- a fan, a speaker and USB ports for cards, sticks, cameras and SSDs

No soldering, no screen to wire up, no 3D-printed case. Pick it up and go.

If you have never seen one, here is a [pi-top [4] with its Foundation Kit](https://thebrainary.com.au/products/pi-top-4-foundation-kit-raspberry-pi-4-a-whole-lot-more?variant=46548729495808) at The Brainary, an Australian shop, which listed it as available when I looked. That one comes with a Raspberry Pi 4B (4 GB) already installed. **I am not associated with pi-top or The Brainary, and I bought the hardware with my own money.**

A tip on price, as of 27 December 2026: if you are in Australia, or can get it sent to you, this kit makes a lot of sense. At $149.95 AUD including GST (plus shipping) it costs less than I found a 4 GB Raspberry Pi 4 on its own, so you get the Pi at a discount and the purpose-made case, battery, screen, pin connectors and accessory kit for free. Prices and stock can change. The 4 GB Pi 4 makes a good computer for this project: the [Little Backup Box hardware page](https://github.com/outdoorbits/little-backup-box/wiki/02.-Hardware) says it shouldn't make a big difference whether you use 2, 4 or 8 GB. I have only tested on my 8 GB pi-top, not on the 4 GB one.

## How it's put together

- **Raspberry Pi OS Lite (Trixie), 64-bit.** pi-top has no packages for Trixie yet, so getting its screen, buttons, battery and menu working was the first adventure. That part is public: https://github.com/munecito/pi-top-4-trixie
- **Little Backup Box, unchanged.** No fork, and its installer and updates work as normal.
- **A "Backup" item in pi-top's menu.** A small program borrows the screen and buttons, starts Little Backup Box's own `backup.py` as a separate service, shows what is happening, then hands the screen back. You can leave the screen during a copy and come back later.
- **A "Check update" item**, which says whether it looks safe to update before you do.

<img width="300" alt="Home screen: battery, temperature and IP address" src="story/3-home-screen.jpg" /> <img width="300" alt="The EXPERIMENTAL section of the menu" src="story/4-experimental.jpg" />

*The home screen, and the EXPERIMENTAL section where our items live.*

## What the little screen tells you

A short video (no sound), from the menu to the Backup item:

<img width="300" alt="From the menu to the Backup item" src="story/5-video.gif" />

- which drive you are copying **from** and **to**, before anything starts
- whether it will make a **new folder** or use an existing one, with how many files are new and how many are already there
- a **clash warning** if a file name is already taken by a different file
- **progress** while it copies
- **not enough space**, and it stops by itself
- **Safe to unplug**, only when the job has ended and no drive is still in use

## How we keep the files safe

- Started from the box, a backup never deletes anything from the card.
- Every card gets **its own folder**, so two similar cards, or one card after formatting, don't end up on top of each other.
- A locked card that can't be marked gets a warning first.
- Stopping is done with two button presses, so one accidental press doesn't end a copy.

## Tested, for real

- card and stick to SSD (894 of 894 files from one card)
- SSD to SSD, for a second copy (552 files, 7.1 GB, the copy itself in about a minute)
- a Sony a6300 on a cable, in Mass Storage mode
- stopping, leaving and coming back, running out of space, and the gallery

We checked the copies by file name and size.

## Next

I'm going to try your Android app, **LBB Scanner**, with the box.

And most of all: **thank you** for keeping this project alive. It does the hard work so well that we could concentrate on making it feel at home on the pi-top. It has been a great feeling to see it all come together!

If anyone would like more photos or videos, just ask.

P.S. I should probably sleep more and have less fun making this thing work, but I am happy to have had Claude helping me with the coding and giving shape to my weird ideas. 😄

EDIT: If you feel like reading even more of how I made the Pi-top 4 behave for this project there is a post in their forums: https://forum.pi-top.com/t/a-christmas-experiment-pi-top-4-on-raspberry-pi-os-trixie/2855
