# Pixel Crowd

A pixel art crowd that dances to your set. It reads your decks from rekordbox, so they know when the drop is coming, cheer a clean blend and let you know when you train wreck.

![Pixel Crowd](screenshot.png)

**[Download for Mac](../../releases/latest/download/Pixel-Crowd.zip)** (free, Apple Silicon, macOS 14.2 or later)

## Install

1. Unzip it and drag Pixel Crowd into Applications.
2. The app isn't notarized by Apple, so the first time you open it macOS will block it. Go to System Settings > Privacy & Security and click Open Anyway.
3. Open rekordbox in Performance mode with two decks.
4. Set up opens on first launch. Allow what it asks for: Accessibility is needed to read the decks, Screen Recording (for the open playlist) and audio are optional.

A DDJ-FLX4 is picked up when it's plugged in. Other controllers work through what rekordbox shows.

## Privacy

Your library is only read, from a copy, and stays on your Mac. If you pick a city, the weather comes from Open-Meteo. If you add your own NVIDIA key, about ten seconds of audio go to NVIDIA twice a minute so the crowd can comment on it. It's off without a key.

Every download is built on GitHub from the code in this repo. To check yours:

    gh attestation verify Pixel-Crowd.zip --repo xvgordy/pixel-crowd

## Build

Needs Python 3.14 and Node.

    tools/build.sh

Not affiliated with rekordbox, AlphaTheta or Pioneer DJ. Fonts are under the SIL Open Font License, see `ui/fonts.txt`.
