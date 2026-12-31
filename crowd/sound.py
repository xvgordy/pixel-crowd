"""Where the crowd's hearing comes from: rekordbox itself, the Mac's microphone, or a practice song."""

from __future__ import annotations

import threading
import time

import numpy as np

from .ear import Ear


class SoundProblem(Exception):
    pass


class Sound:
    def __init__(self, ear: Ear):
        self.ear, self.kind, self.problem, self.detail = ear, "", "", ""
        self.lock = threading.Lock()
        self._stop = None
        self.last = 0.0  # when sound last came in
        self.clip = np.zeros(0, np.float32)  # the last seconds, for the AI, at 16 kHz
        self._clip_parts: list[np.ndarray] = []
        self._clip_len = 0

    def take(self, x: np.ndarray, rate: float) -> None:
        x = np.asarray(x, np.float32)
        mono = x.mean(axis=1) if x.ndim == 2 else x
        with self.lock:
            self.last = time.monotonic()
            self.ear.feed(mono, int(rate))
            step = rate / 16000
            k = max(1, int(step))
            soft = np.convolve(mono, np.ones(k, np.float32) / k, "same") if k > 1 else mono
            small = np.interp(np.arange(0, len(mono), step), np.arange(len(mono)), soft).astype(np.float32) if len(mono) else mono
            self._clip_parts.append(small)
            self._clip_len += len(small)
            while self._clip_len - len(self._clip_parts[0]) > 16000 * 12:
                self._clip_len -= len(self._clip_parts.pop(0))

    def recent(self, secs: float = 10) -> np.ndarray:
        with self.lock:
            return (np.concatenate(self._clip_parts) if self._clip_parts else self.clip)[-int(16000 * secs):]

    def stop(self) -> None:
        stop, self._stop, self.kind, self.detail = self._stop, None, "", ""
        if stop:
            try:
                stop()
            except Exception:
                pass

    def start(self, kind: str) -> None:
        self.stop()
        self.problem = ""
        try:
            {"rekordbox": self._rekordbox, "mic": self._mic, "practice": self._practice}[kind]()
            self.kind = kind
        except SoundProblem as exc:
            self.problem = str(exc)
        except Exception as exc:
            self.problem = f"The sound could not be opened ({type(exc).__name__})."

    def _rekordbox(self) -> None:
        """Only what rekordbox plays, and from a controller only the main output, not what you hear in your headphones."""
        import catap
        from .screen import APP
        procs = [p for p in catap.list_audio_processes() if (p.bundle_id or "") == APP or p.name.lower() == "rekordbox"]
        if not procs:
            raise SoundProblem("rekordbox is not making sound yet. Open it, then press Listen.")
        ways = []
        for d in catap.list_audio_devices():
            if d.output_streams and "ddj" in d.name.lower():
                ways.append((f"{d.name}, main output", lambda d=d: catap.record_device(d, stream=d.output_streams[0].stream_index, include=procs[0], on_buffer=self._buffer)))
        ways.append(("everything rekordbox plays", lambda: catap.record_process(procs[0], on_buffer=self._buffer)))
        last: Exception | None = None
        for name, make in ways:
            try:
                s = make()
                s.start()
                self._stop, self.detail = s.stop, name
                return
            except Exception as exc:
                last = exc
        raise SoundProblem("macOS has not let Pixel Crowd hear rekordbox. Allow it in System Settings, Privacy & Security, Screen & System Audio Recording.") from last

    def _buffer(self, b) -> None:
        f = b.format
        if f.is_float:
            x = np.frombuffer(b.data, np.float32 if f.bits_per_sample == 32 else np.float64)
        else:
            x = np.frombuffer(b.data, {16: np.int16, 32: np.int32}.get(f.bits_per_sample, np.int16)) / float(2 ** (f.bits_per_sample - 1))
        x = x.reshape(-1, max(1, f.num_channels))
        self.take(x[:, :2], f.sample_rate)  # 1 and 2 are the main output; 3 and 4 are the headphones

    def _mic(self) -> None:
        import AVFoundation as AV
        state = AV.AVCaptureDevice.authorizationStatusForMediaType_(AV.AVMediaTypeAudio)
        if state in (1, 2):
            raise SoundProblem("Allow the microphone in System Settings, Privacy & Security, Microphone.")
        if state == 0:
            AV.AVCaptureDevice.requestAccessForMediaType_completionHandler_(AV.AVMediaTypeAudio, lambda ok: None)
            raise SoundProblem("macOS is asking for the microphone. Allow it, then press Listen again.")
        engine = AV.AVAudioEngine.alloc().init()
        node = engine.inputNode()
        form = node.outputFormatForBus_(0)
        rate = form.sampleRate()

        def on(buf, when):
            n = buf.frameLength()
            ch = buf.floatChannelData()
            if n and ch:
                self.take(np.array(ch[0][:n], np.float32), rate)
        node.installTapOnBus_bufferSize_format_block_(0, 2048, form, on)
        ok, err = engine.startAndReturnError_(None)
        if not ok:
            raise SoundProblem("The microphone did not start.")
        self._engine = engine
        self._stop = lambda: (node.removeTapOnBus_(0), engine.stop())
        self.detail = "the Mac's microphone"

    def _practice(self) -> None:
        from . import synth
        x = synth.song(126, seed=int(time.time()) % 1000)
        player = None
        try:
            import io
            import wave
            import AVFoundation as AV
            import Foundation as F
            f = io.BytesIO()
            with wave.open(f, "wb") as w:
                w.setnchannels(1), w.setsampwidth(2), w.setframerate(synth.SR)
                w.writeframes((x * 32767 * .6).astype("<i2").tobytes())
            raw = f.getvalue()
            player, _ = AV.AVAudioPlayer.alloc().initWithData_error_(F.NSData.dataWithBytes_length_(raw, len(raw)), None)
            player.setNumberOfLoops_(-1)
            player.play()
        except Exception:
            player = None
        on = threading.Event()
        on.set()

        def feed():
            t0, at, step = time.monotonic(), 0, synth.SR // 40
            while on.is_set():
                self.take(x[at % len(x):at % len(x) + step], synth.SR)
                at += step
                time.sleep(max(0, t0 + at / synth.SR - time.monotonic()))
        threading.Thread(target=feed, daemon=True).start()
        self._stop = lambda: (on.clear(), player and player.stop())
        self.detail = "a practice song"
