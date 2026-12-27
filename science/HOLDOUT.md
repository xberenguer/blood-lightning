# August 2016 tower current experiment · protocol 1

Freeze before inspecting current samples. Use [Rachidi and Rubinstein](https://doi.org/10.5281/zenodo.1208637), CC BY 4.0. Filenames and header metadata are known, as is the published description of the [three upward negative flashes](https://doi.org/10.1029/2018JD028295). All at Säntis, two dates, two flashes less than five minutes apart. This is a distinct recording set at the same site. It uses the upper 82 m PEM channel, versus the lower channel of the 2021 positive flash. Time between samples is 20 ns, much shorter than the instrument response. Do not extrapolate to another type of flash, to current at the ground or to independent storms in general.

- Verify archive member size, CRC, voltage header and step. Use dgtz1_ch1.dat. Convert to sensor amperes using (gain × count + offset) × 20000. Preserve sign. No inter-sensor timing. Require finite samples, 120,000,000 counts and no digital endpoint clipping in the selected window. Report instrument saturation as unresolved without rail specifications.
- Within each complete recording choose the strongest absolute mean over 25 nonoverlapping samples (0.5 µs), relative to the median first 100 ms level. Require a full window from −200 to +230 µs. Use the extreme raw count in the selected bin as zero time. This conditions on peak timing. One example per file by rule, without manual reselection. Report peak time, amplitude and polarity. Do not classify the selected pulses as strokes without further evidence.
- Use the 2021 experiment's local background, training and test times. Reflect around the local background if needed to use the same sign in fitting. Score original signed results. Compare the original single smooth pulse and one adjustable Heidler pulse with separate onset, scale, exponent, front and decay times. Keep the same three controls, including the exponential extrapolation from the last 20 µs of training. Use least squares with a fixed grid and local refinement based exclusively on training. No use of hidden responses for model selection. The published six-term first-stroke test is purely numerical and uses a different flash type.
- Primary outcome is the unweighted average of individual flash tail RMS errors (A). Show each flash. Include signed charge above local baseline (C), integral of squared excess current (A²s), MAE and fitted parameters. Compare with the best control, and report all results. Declare a consistent improvement only if the candidate beats the first model and all controls on every file. A 3/3 score still cannot establish population performance. Rerun the locked calculation byte for byte on the retained windows. No retuning after opening the measurements.

## Frozen results

The three files passed their size, CRC and channel-header checks. The initial output displayed corrupt times relative to the start of each file. The excerpt writer stored the index as little-endian after a big-endian instrument header. The first reader interpreted the index as big-endian. Reading the index separately fixed the times and the selected sample locations were verified against the source. The time index was used for reporting only. The scores and individual predictions remained byte-identical after repair. See the earlier and corrected hashes in the lab.

| File order | Peak time within file, s | Measured peak, kA | Single pulse RMS, A | Heidler RMS, A | Exponential RMS, A |
|---|---:|---:|---:|---:|---:|
| 1 | 1.40601862 | 16.704 | 3,167.0 | 3,069.4 | 3,284.9 |
| 2 | 1.28339274 | 16.032 | 886.2 | 869.0 | 757.8 |
| 3 | 1.04200640 | 10.441 | 2,443.8 | 3,948.9 | 521.2 |
| Equal weight per file | | | 2,165.6 | 2,629.1 | 1,521.3 |

The Heidler fit failed the consistency criterion. The third fit reached the 2 ms upper limit on decay and nearly the earliest possible onset. The predicted current remained close to the starting level. The exponential control had the best average and the smallest errors on the second and third recordings. Each test contains a single selected pulse. More pulses in the same files cannot count as independent unseen storms. Future work should separate pulse types and obtain data from another site.

The numerical excerpts and derived scores use [Rachidi & Rubinstein, Lightning Data at Säntis Tower (August 2016)](https://doi.org/10.5281/zenodo.1208637), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes include channel selection, unit conversion, peak alignment, averaging, clipping in time and comparison with models.
