# Blood Lightning · Generator

Blood grows a fresh lightning channel for every visible strike. Three cloud layers drift behind a fixed 512 × 238 field of ASCII characters. The display and keyboard use the same 60 Hz clock.

In wallpaper mode, one process shares the rendered frame across connected displays. The separate [scientific experiments](science/README.md) measure electric fields, current waveforms and high-speed footage. Their programs and data stay outside the wallpaper.

[Open the accuracy history](science/history.html) by downloading the HTML file and opening it locally. It compares four renderer versions, blind trials and measurements of electrical current. The [camera model](science/camera/README.md) includes a standalone numerical check.

**Contains flashing light.** Wallpaper mode can drive the keyboard to full brightness. Start only one wallpaper instance. For a preview with the keyboard untouched, run `./dist/blood-lightning preview`. See [RUN.txt](RUN.txt) for background mode.

## What makes the lightning different

[The generator](src/bolts.blood) chooses where a strike enters or leaves the sky. It divides a line into smaller segments and bends them using deviations measured at seven distances. An offshoot can grow from the main channel or another branch. Each strike is prepared in the quiet gap. Its shape stays still while the light changes.

Brightness rises quickly. Roughly one in four ordinary visible strikes sends a weaker pulse along the same prepared path 4 to 7 ticks after the first peak. Cloud light and keyboard commands follow both pulses. A separate, rarer six-stage event changes the side branches over time. [The clock](src/weather.blood) sets the entire sequence before playback.

[The light model](src/diffuse.blood) measures distance from the new channel, adds four scales of noise and sets the brightness range using shared statistics. It spreads cloud light from each occupied patch without assigning a stronger glow to every locally brighter piece of the channel. In-cloud flashes illuminate the sky without drawing a channel. The [cloud generator](src/clouds.blood) and [ASCII renderer](src/letters.blood) retain the previous edition's drift, layout and palette.

## Size on ARM64 Linux

| Component | Bytes |
|---|---:|
| Native instructions in the text section | 32,596 |
| Fixed sky calibration | 2,342 |
| Font masks for 94 characters | 412 |
| Channel geometry statistics | 107 |
| Timing, flash intervals and stage boundaries | 940 |
| Other read-only constants including glow coefficients | 1,853 |
| Remaining ELF content and alignment | 8,054 |
| **Executable** | **46,304** |

The combined read-only data section measures 5,654 bytes. [The build](tools/pack_sky.py) stores fifth differences as variable-length integers, which reconstruct all 4,760 bytes of sky profiles exactly on startup. The single-display generator measured 45,112 bytes. Supporting multiple displays added 1,208 bytes, and the projected glow change removed 16 bytes for a net increase of 472 bytes over the 45,832-byte baseline. The glow model has 79 floating-point coefficients, or 316 bytes before compiler optimization. Some constant values are embedded in instructions. File sizes exclude shared libraries, frame buffers and working memory. The previous executable measured 407,192 bytes. The [original comparison guide](https://github.com/xberenguer/blood-lightning/tree/c5095b4bf580abf08f9872302b66b24ef3958d91#what-gets-lost) describes that version.

## Build and check

The native build uses Blood 0.0.22, Python, LLVM, Clang, LLD and the system libraries in [package.blood](package.blood). The build draws its inputs from source code. It needs no images, training files, stored paths or external model.

```sh
python -B build.py --verify
python -B tools/integration.py
python -B tools/integration.py --repeat
python -B tools/integration.py --repeat --displays
python -B tools/test_pack_sky.py
```

The first command checks the code and runs the release tests. The integration tests use Sway, a private D-Bus and a simulated keyboard under Linux. They require Python GObject bindings. An optional `--record` flag uses wf-recorder and preserves the private test directory.

See [measurements and limitations](FIDELITY.md), [photographic credits](CREDITS.txt) and [source catalog](SOURCES.csv). The program contains no camera footage.
