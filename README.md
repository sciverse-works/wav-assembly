# WAV Assembly

Join spoken segments or other PCM WAV clips in the supplied order and insert optional silence between them. The standard-output JSON timeline contains each clip's starting frame and length. Divide frame counts by the sample rate to get seconds.

```sh
python wav_assembly.py intro.wav chapter.wav outro.wav -o episode.wav --gap-ms 500 > timeline.json
```

Requires Python 3.10+ and no third-party dependencies. Inputs must have matching channel counts, sample rates, and sample widths. An existing output is preserved. Audio is processed in chunks. Standard WAV files up to the RIFF size limit are supported. Use exit status 2 to detect invalid input or output errors.
