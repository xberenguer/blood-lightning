# Exposure integration in Blood

This offline test asks whether the brightness sequence from a fast camera predicts the timing of the same event in a slower camera. No recording is needed for the numerical tests. The wallpaper uses neither the model nor the test data.

From the parent science directory run `python3 -B camera_check.py` on little-endian Linux with Blood 0.0.22 on PATH or set BLOOD to its executable path. It builds the isolated program and checks 1,597 synthetic windows against integer overlaps. The tests also cover split intervals, translation, zero coverage, gaps and 15 malformed inputs.

## Calculation

For each slow shutter window, multiply the full-frame gray mean of each overlapping fast exposure by its overlap in seconds. Divide the sum by the covered duration. The missing interval may have any encoded level from 0 to 255. With observed mean m and fraction f, the full-window bounds are mf and mf + 255(1−f). Zero coverage returns a placeholder mean of zero with bounds [0, 255]. Exposure means are held constant within the interval. No sensor response or radiometric calibration is inferred.

The little-endian input begins with three unsigned 64-bit words, 20261230, exposure count and window count. Then send successive binary64 triples of start, end and measured gray level followed by binary64 pairs of window start and end. Both interval lists must be ordered and individually disjoint. Times are seconds relative to a nearby origin within ±2 s. Each output record contains four binary64 numbers in order, covered mean, fraction, lower and upper bound. Invalid requests exit with status 2. See [the numerical checks](../camera_check.py) and [the implementation](src/main.blood).

## Observation limits

Two Guangzhou examples from 3 June 2020 used fast ordinals 760–1239 at 20,000 fps and slow ordinals 490–508 at 1,000 fps. The primary test treated raw tag values as exposure ends with widths 48.393 and 998.684 microseconds. The target was the first largest positive step over slow frames 495–508. Each curve used its own baseline at 490–494 and its own peak above baseline. The estimate had to match the frame exactly with normalized root-mean-square error at most 15%.

The calculated rise was at ordinal 499 against 500 for both, with 37.38% and 32.69% error. The result is conditional on the tag interpretation and export order. Both cameras can see different portions of a flash. Absolute timing remains unresolved. These are two observations in one storm, with F20064's event association provisional. No time shift was fitted. No raw video or individual image is included.

Data by Bin Wu, [F20064](https://zenodo.org/records/14189438) and [F20065](https://zenodo.org/records/8368858), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The summary uses derived brightness and timing measurements. See the associated [F20064 paper](https://doi.org/10.1029/2025GL115892) and [F20065 paper](https://doi.org/10.1029/2023JD039523).
