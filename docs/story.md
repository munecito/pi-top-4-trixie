# The Christmas story

First posted on the [pi-top forum](https://forum.pi-top.com/t/a-christmas-experiment-pi-top-4-on-raspberry-pi-os-trixie/2855/4).
The Backup item it describes is not part of this repository.

Hello pi-top people!

Some people spend Christmas with family, food and naps. I spent it arguing with a screen the size of a postage stamp. I regret nothing. My stomach regrets a little.

<img src="story/7-energy-drinks.jpg" width="320" alt="7-energy-drinks">

***I may or may not have drunk copious amounts of energy drinks while we were going at it. Maybe Claude had at least half of those?***

**The result:** my pi-top \[4\] now runs Raspberry Pi OS Trixie, pi-top's small screen and buttons still work as intended, and it is also a stand-alone backup box. Put in a card, press some buttons, watch the little screen, unplug. No phone, no laptop, no drama. (The drama all happened earlier.)

<img src="story/1-backup.jpg" width="320" alt="1-backup">

## **Chapter 1: the time capsule**

My old card had Raspberry Pi OS **Bullseye**, 32-bit, with an older [Little Backup Box](https://github.com/outdoorbits/little-backup-box) on it, and had not been updated since April 2022. It worked. It was also living in the past.

The current Little Backup Box wants **Trixie**. pi-top has no packages for Trixie. So the obvious, sensible choice was to stop there.

Anyway, I put the old card somewhere safe and started on a spare one.

## **Chapter 2: "No thank you", said the packages**

<img src="story/2-angry-eyes.jpg" width="600" alt="angry-eyes">

***Actual footage of my pi-top \[4\] hearing it was moving to Trixie. Its older sibling, the pi-top \[1\], backing it up: YOU SHOULD NOT BE HERE.***

pi-top's software looked at Trixie and refused to install, mostly because it wanted older versions of a few things. We made local copies that are more relaxed about it. Then we fixed what broke next:

* the small screen drawing code, because a newer image library had dropped a function
* the screen's pin, which the menu was hugging so tightly that no game could use the screen
* **Pong**, which sometimes lost the ball and never gave you a new one. A very short game.

Then the screen lit up, all four buttons answered, and I may have celebrated more than a grown adult should.

## **Chapter 3: "while we're here..."**

The most dangerous words in any project. Each one had a reason:

* **Join network**: change Wi-Fi from the box itself, because a box you carry around meets new Wi-Fi
* **Temperature and fan settings**: because I like to know it isn't cooking
* **Bluetooth devices**: headphones, phone and mouse. It works, but it is flaky, so it lives under **EXPERIMENTAL**
* **Tailscale** with a QR code on the tiny screen: to reach the box from away from home
* **A desktop** for when you plug in a monitor

The pi-top \[4\] part is public, if you want Trixie on yours: https://github.com/munecito/pi-top-4-trixie It is not an official pi-top thing, so keep your original card safe.

## **Chapter 4: the backup box moves in**

Little Backup Box stays **unchanged**, so its updates work as normal. We added a **Backup** item to pi-top's menu that borrows the screen and buttons, does the job, and politely gives them back.

On that little screen you get: from where to where, how many files are new, a warning if a file name clashes, progress, "not enough space" (and it stops by itself), and finally **Safe to unplug**.

Why so fussy? Because these are photos. Every card gets its own folder, so a formatted card does not land on top of last week's pictures. A backup from the buttons never deletes anything from your card.

There is also a **Check update** item, so I can ask "is it safe to update?" *before* breaking everything, for a change.

One of the tests: 894 of 894 files copied from a card in under five minutes. I have never been so happy about two identical numbers.

<img src="story/3-home-screen.jpg" width="320" alt="3-home-screen">

<img src="story/4-experimental.jpg" width="320" alt="4-experimental">

A short video (no sound), from the menu to the Backup item:

<img src="story/5-video.gif" width="320" alt="5-video">

## **About the hours**

About two days, with commits at 3, 5 and nearly 7 in the morning. Dinner was optional. Antacid was not: it is the real hero of this project and should be listed as a contributor.

Santa came to my home and I was still at the computer. He had to work around me. I believe he now thinks I am part of the furniture.

The other contributor is Claude, which helped me with the code and never once told me my ideas were weird. It should have, at least twice.

## **A love letter to pi-top**

I love this hardware. A Pi, a battery, a screen, buttons, a fan, a speaker and a solid case, all in one, ready for whatever odd idea comes along. Years later it still feels clever. I wish I had every other pi-top version too. (My wallet asked me not to publish that.)

And pi-top, if you are reading: **I really hope something is in the works for newer Pi boards.** I will be first in the queue, antacid in hand.

<img src="story/6-wink.jpg" width="600" alt="winky">

***Same pi-top \[4\], after we made friends. That wink means "go to bed". The skull has not forgiven anyone.***

Thanks for reading. I am going to sleep now. Probably. 😄

---

## pi-top answered

On 1 January 2027 Stanley, the CEO of pi-top, [answered on the forum](https://forum.pi-top.com/t/a-christmas-experiment-pi-top-4-on-raspberry-pi-os-trixie/2855/5):

> Hi [munecito]! I’m Stanley, the CEO of pi-top. Thank you for the very kind words, and we love you too! It is very exciting to me when I see someone doing such fun and interesting things with our hardware. Yes, we are considering what comes next for a Gen 5, but with the rapid rate of change in technology and AI development, we are not yet ready to pull the trigger.
>
> Wishing you a very happy New Year!
