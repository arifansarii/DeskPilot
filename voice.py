"""DeskPilot voice: mic se sunta hai aur Google speech se text banata hai (internet chahiye).

Libraries: SpeechRecognition aur sounddevice (requirements.txt mein hain).
"""
import array

RATE = 16000          # samples per second
CHUNK = 1600          # 0.1 second ka tukda
MIN_LEVEL = 500       # itni se kam awaaz ko "chup" maante hain (max 32767)
MAX_LEVEL = 1500      # threshold isse upar nahi jayega
SILENCE_END = 1.2     # bolne ke baad itni der chup rahe toh recording band
WAIT_FOR_SPEECH = 6   # itni der tak kuch na bola toh haar maan lo
MAX_SECONDS = 10      # ek command ki sabse lambi recording


class VoiceError(Exception):
    """Voice mein koi dikkat aayi. Message user ko dikhane layak hai."""


def _record() -> bytes:
    """Mic se tab tak record karta hai jab tak bolna band na ho. Raw 16-bit PCM deta hai."""
    try:
        import sounddevice as sd
    except ImportError:
        raise VoiceError("Voice ke liye libraries nahi mili. Terminal mein chalao: pip install -r requirements.txt")
    except OSError as e:
        raise VoiceError(f"Audio library load nahi hui: {e}")

    step = CHUNK / RATE
    frames, levels = [], []
    started, quiet, waited, total = False, 0.0, 0.0, 0.0
    try:
        with sd.RawInputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=CHUNK) as stream:
            while True:
                data, _overflow = stream.read(CHUNK)
                raw = bytes(data)
                level = max(abs(s) for s in array.array("h", raw))
                total += step
                frames.append(raw)

                if len(levels) < 3:  # shuru ke 0.3 second se aas-paas ka shor napte hain
                    levels.append(level)
                # Agar user turant bolna shuru kar de, toh shuru ka "shor" asli mein awaaz hoti hai,
                # isliye threshold ko MAX_LEVEL par rok dete hain.
                threshold = max(MIN_LEVEL, min(2.5 * min(levels), MAX_LEVEL))

                if level >= threshold:
                    started, quiet = True, 0.0
                elif started:
                    quiet += step
                else:
                    waited += step
                    frames = frames[-4:]  # bolne se pehle ke thode tukde rakho, baaki phenk do

                if started and quiet >= SILENCE_END:
                    break
                if not started and waited >= WAIT_FOR_SPEECH:
                    raise VoiceError("Kuch sunai nahi diya. Mic ke paas bolo aur dobara try karo.")
                if total >= MAX_SECONDS:
                    break
    except VoiceError:
        raise
    except Exception as e:
        raise VoiceError(
            f"Mic nahi chal paaya: {e}\n"
            "Windows Settings > Privacy > Microphone mein check karo ki apps ko mic ki ijazat hai."
        )
    return b"".join(frames)


def transcribe(pcm: bytes) -> list:
    """Awaaz ko text mein badalta hai. English-India aur Hindi dono se try karta hai."""
    try:
        import speech_recognition as sr
    except ImportError:
        raise VoiceError("SpeechRecognition install nahi hai. Terminal mein chalao: pip install -r requirements.txt")

    audio = sr.AudioData(pcm, RATE, 2)
    recognizer = sr.Recognizer()
    results = []
    for lang in ("en-IN", "hi-IN"):
        try:
            text = recognizer.recognize_google(audio, language=lang).strip()
        except sr.UnknownValueError:
            continue
        except sr.RequestError as e:
            raise VoiceError(f"Google speech se connect nahi ho paaya. Internet check karo. ({e})")
        if text and text not in results:
            results.append(text)
    if not results:
        raise VoiceError("Awaaz samajh nahi aayi. Thoda saaf aur dhire bolo, dobara try karo.")
    return results


def listen() -> list:
    """Ek command sunta hai. Alag-alag transcripts ki list deta hai (best wala brain chunta hai)."""
    return transcribe(_record())