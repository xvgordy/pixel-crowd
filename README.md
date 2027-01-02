# Pixel Crowd

A pixel art crowd that dances to your set. It reads your decks from rekordbox, so they know when the drop is coming, cheer a clean blend and let you know when you train wreck. Every drop gets its own laser show, and you can design them yourself. Open a pit and they run in circles until it lands.

![Pixel Crowd](screenshot.png)

**[Download for Mac](../../releases/latest/download/Pixel-Crowd.zip)** (free, Apple Silicon, macOS 14.2 or later)

## Install

1. Unzip it and drag Pixel Crowd into Applications.
2. The app isn't notarized by Apple, so the first time you open it macOS will block it. Go to System Settings > Privacy & Security and click Open Anyway.
3. Open rekordbox in Performance mode with two decks.
4. Set up opens on first launch. Allow what it asks for: Accessibility is needed to read the decks, Screen Recording (for the open playlist) and audio are optional.

A DDJ-FLX4 is picked up when it's plugged in. Other controllers work through what rekordbox shows.

## Privacy

Your library is only read, from a copy, and stays on your Mac. If you pick a city, the weather comes from Open-Meteo. If you add your own NVIDIA key, the crowd uses it for four things:

- the title, artist, tempo and genre of songs you load or point at, once each, so they know how to take them
- about ten seconds of audio twice a minute, so they can comment on it
- notes on a set: its tempos, keys and genres, not the song names
- the group chat after a set: its song names and how the crowd felt

It's off without a key.

To check a download, compare it with the SHA-256 on the release page:

    shasum -a 256 Pixel-Crowd.zip

## Build

Needs Python 3.14 and Node.

    tools/build.sh

Not affiliated with rekordbox, AlphaTheta or Pioneer DJ. Fonts are under the SIL Open Font License, see `ui/fonts.txt`.
