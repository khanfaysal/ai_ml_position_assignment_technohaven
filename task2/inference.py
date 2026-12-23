import sys
import time

from faster_whisper import WhisperModel

model = WhisperModel("small", device="cpu", compute_type="int8")


def transcribe(path):
    start = time.perf_counter()
    segments, info = model.transcribe(
        path, beam_size=1, temperature=0, max_new_tokens=120
    )
    text = " ".join(segment.text.strip() for segment in segments)
    latency_ms = round((time.perf_counter() - start) * 1000)
    return {"transcription": text, "language": info.language, "latency_ms": latency_ms}


if __name__ == "__main__":
    print(transcribe(sys.argv[1]))