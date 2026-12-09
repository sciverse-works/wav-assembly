"""Join PCM WAV clips and print a JSON timeline."""

import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import wave


def assemble(inputs, output, gap_ms):
    with ExitStack() as stack:
        sources = [stack.enter_context(wave.open(str(path), "rb")) for path in inputs]
        formats = {(item.getnchannels(), item.getsampwidth(), item.getframerate())
                   for item in sources}
        if len(formats) != 1:
            raise ValueError("All clips must have the same channels, sample width and rate")
        channels, width, rate = formats.pop()
        stride = width * channels
        gap = (gap_ms * rate + 500) // 1000
        total = sum(item.getnframes() for item in sources) + gap * (len(sources) - 1)
        if total * stride > 0xFFFFFFFF - 36:
            raise ValueError("Output exceeds the standard WAV size limit")

        timeline = []
        cursor = 0
        silence = (b"\x80" if width == 1 else b"\x00" * width) * channels
        created = False
        try:
            with output.open("xb") as stream:
                created = True
                with wave.open(stream, "wb") as target:
                    target.setparams((channels, width, rate, total, "NONE", "not compressed"))
                    for index, (path, source) in enumerate(zip(inputs, sources)):
                        if index:
                            for start in range(0, gap, 65536):
                                target.writeframesraw(silence * min(65536, gap - start))
                            cursor += gap
                        frames = source.getnframes()
                        timeline.append({"file": str(path), "start_frame": cursor, "frames": frames})
                        for start in range(0, frames, 65536):
                            count = min(65536, frames - start)
                            data = source.readframes(count)
                            if len(data) != count * stride:
                                raise ValueError(f"Truncated audio data: {path}")
                            target.writeframesraw(data)
                        cursor += frames
        except (OSError, ValueError, EOFError, wave.Error):
            if created:
                output.unlink()
            raise
    return {"sample_rate": rate, "total_frames": total, "clips": timeline}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path, nargs="+")
    parser.add_argument("-o", "--output", type=Path, required=True)
    parser.add_argument("--gap-ms", type=int, default=0)
    args = parser.parse_args()
    if args.gap_ms < 0:
        parser.error("--gap-ms must be nonnegative")
    try:
        timeline = assemble(args.inputs, args.output, args.gap_ms)
    except (OSError, ValueError, EOFError, wave.Error) as error:
        parser.error(str(error))
    print(json.dumps(timeline, indent=2))


if __name__ == "__main__":
    main()
