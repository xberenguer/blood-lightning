# Comparing Blood Lightning with the full-detail edition

The goal is to reproduce the appearance and motion of the 90-minute reference while generating new skies indefinitely. There is no size limit. A pixel match would be the wrong test for a new cloud, so the comparisons separate the shape of the lightning, the motion of the sky and the brightness over time.

## What comes from the artwork

* The 512 × 238 grid, alphabet, palette and character seed are fixed. The three procedural cloud fields move left by one character every 15.04, 17.05 and 13.08 seconds. At 90 minutes they continue into fresh terrain.
* The reference contains 294 visible events and 486 in-cloud events. One event has six channel maps, giving 299 visible channel models. The generator prepares all six paths for that event in the quiet gap. They begin at ticks 0, 20, 23, 25, 28 and 34, measured from the start of its 72-tick pulse. All six share one spatial seed. The other 779 events each hold one light pattern.
* At each of 41,340 source ticks, the data preserves the cloud, channel and keyboard levels together. A slight timing variation between samples keeps maxima, minima and transitions to silence fixed. The original order is discarded. A generated channel stays paired with its source pulse, even when the scheduler replaces a recently seen family.
* A family's fork pattern can eventually recur. Its bends, placement and surrounding light vary. No movie, stored cloud strip or full-resolution lightning image is required for playback.

## Reference checks

These figures compare the actual full-detail source with native Blood output on an M4 MacBook Air running ARM64 Linux. The long runs advance simulated time. They do not represent days of continuous screen recording.

| Measurement | Full-detail source | Procedural |
| --- | ---: | ---: |
| Correlation of mean light with keyboard level, cloud flashes | 0.721 | 0.722 |
| Correlation of mean light with keyboard level, visible bolts | 0.564 | 0.562 |
| Median cells above 90 of 255 in the bolt map | 423 | 415 |
| Median cells above 150 of 255 in the bolt map | 95 | 92 |

**Timing.** A 100,000-event run covered 192.32 simulated hours. The renderer also generated 12,000 light fields, including 4,516 with visible channels. None of the generated glow maps or visible channel maps in that run had identical hashes. Each draw excluded the last 270 bolt families or the last 446 in-cloud families of that type, respectively. This is a finite test, and related shapes can still look familiar.

**Clouds.** The quiet-sky comparison used 16 seeds held out of the most recent calibration and eight phases per seed. The motion comparison sampled four ticks on either side of the old wrap point, with just two reference transitions. Across 42 consecutive generated sections of each cloud layer, the average jump between neighboring columns at a join was no greater than the average inside the layer. The proportion of cells over 36 on the 8-bit sky luminance scale fell from 0.06170% to 0.01092%, versus 0.01108% in the reference. This very small fraction varies considerably by seed. Average relative error in vertical contrast over 48 to 204 rows fell from 16.45% to 12.39%. Texture at medium distances softened slightly. The average error over horizontal and vertical separations of 1, 2, 4, 8, 16, 32, 64 and 128 cells increased from 2.11% to 2.35%.

**Branches.** The fitter retained 52,528 path points across 299 channel maps, up from 26,321. With random positioning disabled for the comparison, the average overlap of bright cores rose from 79.7% to 85.2%. This is the Dice coefficient, twice the number of cells above 90 in both maps divided by the total count in the two masks. It measures alignment of the bolt alone. Normal playback deliberately varies the positions. Some short tips are ambiguous and the generated bends remain smoother than the source.

**Light.** The correlations are Pearson coefficients between a glow map’s mean and the keyboard command at the event peak. They measure the relationship between the two signals, not the physical brightness of the screen or keys. The comparison uses all 780 original events and all 12,000 generated events. The bolt thresholds compare all 299 channel maps with the first 1,495 generated visible bolts. Fine forks can differ and some narrow branches are smoother. The same source artwork supplied both the fitting data and the reference measurements.

**Combined scenes.** Two sets of 20 fresh skies each covered all 780 event peaks. All peak sky, bolt and keyboard commands matched the source. Across the two sets, visible bolts averaged 78.31 and 77.88 in the renderer’s 8-bit cell luminance scale, versus 78.17 in the reference. Cloud-only peaks averaged 60.57 and 60.56, versus 60.75. These measurements precede glyph painting and the vignette. The clouds still illuminate different parts of the screen.

**Playback.** A native 2560 × 1664 drawing test took 7.15 ms at the median for visible bolts across 361 bolt frames. All 1,200 sampled frames including quiet skies and cloud flashes took less than 16.67 ms each to allocate and draw. This excludes GTK presentation, the compositor and hardware latency. A private Wayland run captured all six stages with a simulated keyboard. The keyboard command trace matched the rendered cues. Separate interruption and write-failure tests restored the simulated starting level. The screen and keyboard share the same clock, with no guarantee of simultaneous physical output.

## Reproduce the measurements

The optional tools need Python 3.11 or later, NumPy, FFmpeg and the unmodified full-detail source folder, including its gallery. Run from the procedural project after building.

```sh
python -B tools/reference.py "../Blood Lightning Source"
python -B tools/measure.py "../Blood Lightning Source"
```

The first command verifies the decoded source and glyph bytes, refits channel paths, glow coefficients and timing, and compares those tables byte for byte. It prints the texture measurements used for the hand-tuned cloud generator. The second compiles an isolated Blood entry point and measures the generated light fields. It never opens a display or writes to the keyboard. The separate quiet-sky calibration and desktop captures are local evaluation runs.

## Checking the compact build

Run `python build.py --verify` on ARM64 Linux. [The loader check](compact/verify.py) builds a separate entry point with the production decoder and compares its output with every file in `data/`. The four large tables expand from 357,536 bytes to 972,958 bytes. Four small tables take 794 bytes directly. These are the inputs to the renderer.

The previous procedural build and this build used seeds 340 and 9271. For each seed, the test advanced the scheduler to the first occurrence of each of the 780 profiles and compared the light commands at every tick. All 82,680 sets matched. The test also compared the raw glow and channel maps for every stage, including the six-stage event. All 1,570 pairs matched. The two runs produced identical hashes for 104 quiet and peak frames at 2560 × 1664. This test covers those samples. It does not establish a match to the photographic edition.

## Size on ARM64 Linux

The executable is 407,192 bytes. The [size breakdown](README.md#what-fits-in-407-kb) counts the six XZ streams, four direct tables, machine instructions and remaining file data separately. Shared libraries and runtime allocations are outside this count. The release archive is 400,872 bytes and its contents total 457,326 bytes with licenses and notices. The source ZIP includes the guide and is larger.
