# Measuring the generator

The aim is to generate new channels with plausible geometry, lighting and timing while keeping the program small. The earlier renderer measured point-for-point overlap because it started from a known path. For the generator, the useful comparison is the distribution of features over many strikes.

## Projected cloud light

The new version uses the same distance offset for every occupied 4 × 4 patch and recalibrates the glow at three spatial scales. The old distance depended on the brightest channel cell in each patch. Very bright channel sections were too often surrounded by bright cloud. At the peak of 274 Brixton recordings the median within-channel correlation of cell intensity and local glow is 0.0210. It was 0.2335 in the prior build. It is 0.0214 here. This is an image statistic in a processed archive. It does not identify a physical scattering coefficient.

We compared 6,003 visible peaks in 16,000 scheduled events on two fresh seeds (84197531 and 88654311). Channel bytes and timing commands matched the prior build. We measured mean and standard deviation of glow on channel cells, correlation with the bolt, contrast between the brighter and dimmer portions, excess above the frame mean and the mean and standard deviation of the decrease at 6, 24 and 80 grid cells in four directions. The mean maximum difference between empirical cumulative distributions across the 11 metrics fell from 13.36 to 8.65 percentage points. The baseline scored 13.34 and the stored paths 9.02. Two component gaps grew, for excess glow and variation of the decrease at 24 cells. Including the 20 artwork cases, the older nine-metric average grew from 5.07 to 5.37 due to the glow term.

Four AI observers each saw 32 previously unused camera examples. Versions rotated among judges. Both the prior and updated builds yielded 14 correct camera identifications in 24 wallpaper pairs and seven in eight on black. The baseline scored 11 and seven, and stored paths ten and five. Some previous stored-path trials could have used variants of these lightning shapes. There is no demonstrated perceptual advantage. The sample is small and comes from the same site used for calibration.

The executable now measures 46,304 bytes. After 20 warm-up frames, alternating the two versions on one CPU core for 900 frames gave median draw times of 6.896 and 6.917 ms respectively. These are offline render timings on one machine.

## Earlier sample before the projected glow update

We measured the peak of each of 294 visible events in the full-detail artwork. The underlying 299 channel maps include six stages for one event. The reference is processed, cropped, scaled, and retimed. It is also the material used for fitting. These figures describe agreement with that collection. They cannot establish a percentage of physical realism or performance on unseen recordings.

Of the 294 visible events, 274 came from Brixton. The sample strongly favors one location. Another 486 events light the clouds without a visible channel.

Each native version ran 12,000 simulated events for each of two seeds, 673317 and 20913. Each produced 4,465 and 4,551 visible events respectively. All channel maps were distinct within each run. Cloud-only flashes are excluded from the table. The clocks and selection algorithms can place events in different sequences. Individual numbers in one run do not designate a matching photograph.

| Median at event peak | Processed reference | Stored traces | Generator baseline | Current generator |
|---|---:|---:|---:|---:|
| Cells above 30 | 1,010.5 | 1,009 | 1,003 | 951.5 |
| Cells above 90 | 416.5 | 412 | 427 | 398 |
| Cells above 150 | 94 | 93 | 96 | 90 |
| Horizontal span in columns | 129 | 126 | 127 | 129 |
| Vertical span in rows | 157 | 157 | 145 | 155 |
| Lit to dark transitions across adjacent cells | 675 | 664 | 748.5 | 710 |
| Extra lit intervals on rows and columns | 61 | 59 | 73 | 68 |
| Mean glow along channel, 0 to 255 | 182.29 | 178.71 | 182.16 | 181.33 |
| Time from 10% to 90% of peak in ticks | 4 | 4 | 1 | 1 |

A cell is in the trace above level 30. Spans are the differences between extreme coordinates. Counting separated intervals after bridging single-cell gaps gives a rough indicator of branch detail. Loops and disconnected segments can also add intervals. All measurements precede ASCII painting.

For each of the three brightness counts, two spans, thickness, transitions, extra intervals and local glow, measure the largest gap in cumulative fractions across all values. The average of those nine gaps was 2.55 percentage points for stored traces, 6.56 for the generator baseline and 4.79 for the current generator. The gap for vertical extent fell from 6.64 to 3.15 points. The gap for cells above 30 worsened from 6.56 to 6.68 points. Each summary describes these samples. No percentage of physical realism follows from it.

The dual-display executable in that test measured 46,320 bytes, 88.6% less than the stored-trace renderer and 488 bytes above the original 45,832-byte generator.

The timing change is deliberate. Both generator versions produced a second half-brightness crossing in 2,224 of 9,016 visible events. The corresponding counts were 31 in the previous version and one in the 294 reference events. This measures the retimed channel command. It is not an estimate of how often lightning flickers outdoors.

## Earlier label-hidden camera comparisons

Three AI judges each chose which member of 24 pairs showed a processed camera channel inside the same wallpaper renderer. They also judged 24 isolated pairs. The camera side was identified in 44 of 72 wallpaper decisions and 59 of 72 isolated decisions. The judges shared the same pairs and underlying AI family. These are repeated decisions on 24 examples per condition. This is a still-image comparison using the fitting collection. It provides neither an independent human assessment nor a test on new storms. Artificially consistent width and brightness remain visible, particularly without the clouds.

[Scientific validation](science/README.md) examines separately measured physical quantities. The wallpaper does not solve those equations.

## Reproduction

With an unmodified full-detail source, FFmpeg and Python 3.11 or later with NumPy installed, run the following from the project directory.

```sh
OPENBLAS_NUM_THREADS=1 python -B tools/reference.py "../Blood Lightning Source"
python -B tools/measure.py "../Blood Lightning Source" --seed 673317 --count 12000
python -B tools/measure.py "../Blood Lightning Source" --seed 20913 --count 12000
```

The first check verifies the decoded source hashes and compares the [shape](tools/fit_shape.py), [glow](tools/fit_glow.py) and [pulse](tools/fit_weather.py) measurements against the constants embedded in source. The other commands run the production renderer with an isolated measurement entry point. No physical keyboard or display is used. Native drawing times exclude the compositor and hardware latency.
