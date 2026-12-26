# Measuring the generator

The aim is to generate new channels with plausible geometry, lighting and timing while keeping the program small. The earlier renderer measured point-for-point overlap because it started from a known path. For the generator, the useful comparison is the distribution of features over many strikes.

## Sample

We measured the peak of each of 294 visible events in the full-detail artwork. The underlying 299 channel maps include six stages for one event. The reference is processed, cropped, scaled, and retimed. It is also the material used for fitting. These figures describe agreement with that collection. They cannot establish a percentage of physical realism or performance on unseen recordings.

Each native version ran 12,000 simulated events for each of two seeds, 673317 and 20913. Each produced 4,465 and 4,551 visible events respectively. All channel maps were distinct within each run. Cloud-only flashes are excluded from the table. The clocks and selection algorithms can place events in different sequences. Individual numbers in one run do not designate a matching photograph.

| Median at event peak | Reference | Previous | Generator |
|---|---:|---:|---:|
| Cells above 30 | 1,010.5 | 1,009 | 1,003 |
| Cells above 90 | 416.5 | 412 | 427 |
| Cells above 150 | 94 | 93 | 96 |
| Horizontal span in columns | 129 | 126 | 127 |
| Vertical span in rows | 157 | 157 | 145 |
| Lit to dark transitions across adjacent cells | 675 | 664 | 748.5 |
| Extra lit intervals on rows and columns | 61 | 59 | 73 |
| Mean glow along channel, 0 to 255 | 182.29 | 178.71 | 182.16 |
| Time from 10% to 90% of peak in ticks | 4 | 4 | 1 |

A cell is in the trace above level 30. Spans are the differences between extreme coordinates. Counting separated intervals after bridging single-cell gaps gives a rough indicator of branch detail. Loops and disconnected segments can also add intervals. All measurements precede ASCII painting.

The generator is close on overall brightness and local glow. It tends to make shorter vertical spans and has more edge detail at the median. Across core sizes, the largest difference between the reference and generated cumulative distributions was 5.22 percentage points, versus 1.67 for the previous version. For glow along the channel those differences were 4.11 and 5.80 points. The fitted renderer generally reproduces the original distributions more closely. The generator uses 88.7% less space and creates new geometry on every draw.

The timing change is deliberate. The new version produced a second half-brightness crossing in 2,224 of 9,016 visible events. The corresponding counts were 31 in the previous version and one in the 294 reference events. This measures the retimed channel command. It is not an estimate of how often lightning flickers outdoors.

## Reproduction

With an unmodified full-detail source, FFmpeg and Python 3.11 or later with NumPy installed, run the following from the project directory.

```sh
OPENBLAS_NUM_THREADS=1 python -B tools/reference.py "../Blood Lightning Source"
python -B tools/measure.py "../Blood Lightning Source" --seed 673317 --count 12000
python -B tools/measure.py "../Blood Lightning Source" --seed 20913 --count 12000
```

The first check verifies the decoded source hashes and compares the [shape](tools/fit_shape.py), [glow](tools/fit_glow.py) and [pulse](tools/fit_weather.py) measurements against the constants embedded in source. The other commands run the production renderer with an isolated measurement entry point. No physical keyboard or display is used. Native drawing times exclude the compositor and hardware latency.
