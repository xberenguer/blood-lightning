# Blood Lightning · scientific measurements

Blood computes the electric field of prescribed charge regions and grows a 3D conducting channel in that field. A second Blood program evaluates an imposed current pulse independently. Python handles inputs, random draws for replay, fitting, numerical cross-checks and offline reports. The wallpaper runs a separate compact generator. Cloud charge evolution, channel growth, current and light production have yet to be coupled through physical time.

**First results.** The field calculation converges to the analytical answers. The chosen storm model loses to interpolation in every withheld band. The single current pulse fades too quickly. These results do not support forecasting, aircraft or protection design, hazard estimation or certification.

[Electrical relaxation](FLOW.md) now tracks charge, voltage and current over time on a fixed tree, with an interactive intact and broken fork comparison. This experiment runs separately from the growth model.

[Charge retained at a break](CAPACITANCE.md) describes CAP1, a separate fixed-surface calculation in Blood. Link conductance and neutral potential can change at each interval. After opening a contact an isolated piece retains its own charge, while its voltage can still respond to the rest of the network. The tests include a stiff case where a large time step produces the wrong sign.

## Reproduce the results

Use Blood 0.0.22, Python 3.11 or newer with NumPy, and FFmpeg for the camera. Run in this directory on little-endian Linux. Set BLOOD to the compiler path if needed. The checks compile the two programs in private temporary directories and write files to the ignored out/ folder.

```sh
python -B check.py
python -B fetch.py out/records
python -B check.py out/records/TELEX_raw.zip --santis out/records
```

The first command runs the analytical checks and synthetic channel studies offline. To reproduce the seven channel reports, run `python -B leader_render.py`, `python -B leader_report.py`, `python -B tilt_report.py`, `python -B wire_report.py`, `python -B forks_report.py`, `python -B rotation_report.py`, `python -B persistence_report.py` and `python -B direction_report.py` in that order. The renderer uses a temporary copy of the parent project on ARM64 Linux. The optional fetch retrieves about 7.7 MB from the two open Zenodo deposits and verifies SHA-256 digests. It requests two byte ranges for the current instead of the full 240 MB file. The third command runs all checks offline. Keep records and generated files out of Git. The current recording and camera files have attribution and share-alike requirements. The HTML reports are self-contained and their external references are ordinary links.

| Report in out/ | Inputs and scores | What was compared |
|---|---|---|
| Internal voltage gradient | internal-runs.csv, internal-summary.csv, internal-paired.csv, internal-stability.csv | Branch potential, termination and grid sensitivity |
| Where the bends go.html | directions-runs.csv, directions-summary.csv, directions-score.csv | Fixed and rotated candidate sets, with variable and equal steps |
| Direction and distance.html | persistence-runs.csv, persistence-summary.csv, persistence-score.csv | End-to-end displacement over 1 km, resolution, stability and projected shapes |
| Turning the storm.html | rotation-links.csv, rotation-summary.csv, framed-links.csv, framed-summary.csv, rotation-trees.csv | First-step eligibility and whole-tree rotation tests |
| Branching by distance.html | forks-runs.csv, forks-summary.csv, forks-score.csv | Fork rates, height and positive charge across 768 runs and three orientations of the shifted storm |
| Charge and branches.html | wire.csv, segment-study.csv, wire-frozen.csv | Exact tapered body, electrical resolution on identical branches and growth across grid sizes |
| Growing a leader.html | leader-verify.csv, leader-sensitivity.csv, leader-radius.csv | Charge conservation, branch selection, resolution and charge representation |
| Upward paths.html | leader-tilt.csv | Inclination in synthetic storms and six radio-mapped flashes |
| Flight 41.html | predictions.csv, sources.csv, flight41.csv, bands.csv, pairs.csv, magnitudes.csv, strength.csv | Vertical field, total and horizontal strength, sensitivity and a label-hidden diagnostic |
| Tower pulse.html | pulse.csv, current.csv | Measured current and fitted pulse, with a 200 µs interval withheld |
| Camera sequence.html | optical.csv, footprints.csv | Selected high-speed frames and relative light signal from the same archived event |
| Analytical verification | verification.csv, boundary.csv | Exact solutions and sensitivity to the boundaries of the domain |

## Does a voltage drop halt growth?

[Study plan and equation](INTERNAL.md) · [Implementation](src/segments.blood) · [Independent verification](internal_check.py) · [Experiment](internal_study.py) · [Scoring](internal_score.py)

FRK5 accepts the FRK4 settings plus `gradient=500.` in V/m. Each panel has a potential prescribed relative to the floating, neutral reference. See `tree.offsets` for the relative values and `tree.potentials(n)` for the absolute potentials at the first n sites when the tree had n sites. The sign is fixed at link creation. This is a deliberately simplified model inspired by [Mansell et al. (2002), paragraphs 19 and 28](https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2000JD000244). It has no current or heating equation.

Zero gradient reproduced the FRK4 histories exactly in the checks. Independent replay reproduced 288 decisions. The worst panel voltage discrepancy was 1.22 × 10⁻⁶ V. Relative charge error and charge imbalance stayed below 1.2 × 10⁻¹⁴ and 4.7 × 10⁻¹⁶ respectively.

All 324 runs reached the computational cap. The test at 100 m used 36 paired starts across three prescribed storms. The first different link occurred at a median index of 19.5 for 500 V/m and 13.5 for 1000 V/m. At 20 km summed length, median paired positive charge changed by −0.204 C with a 95% bootstrap interval of −0.355 to +0.140 C for 500 V/m. No storm and gradient combination met all four grid stability requirements. We have no evidence yet of a physical end time. The stopping mechanism and critical field need independent testing with paths that can actually terminate. Reaching the cap alone does not show what will happen at greater lengths.

## Can a tip make a gentle turn?

[Locked plan](DIRECTIONS.md) · [Blood implementation](src/directions.blood) · [Independent checks](direction_check.py) · [Runs](direction_study.py) · [Scoring](direction_score.py)

FRK4 gives each new point a separate orientation for its 26 candidates. The origin retains the original field frame. The program checks clearance along the full segments. Give `segments.grow` the FRK3 arguments and `frames=segments.orientations(n,seed)`. An identity frame at each point and the original lengths recover FRK3 in our checks. The optional constant ratio changes non-origin link lengths independently.

All 576 synthetic discharges reached 10 km of summed branch length. The previous menu allowed no turns strictly between 0° and 35.26°. At 50 m the revised rule introduced gentle bends in every configuration and met the separate 10% criterion for preserving displacement over 1 km. Figures are medians over 16 runs per condition. The paired reduction uses matched runs and is in percentage points.

| Storm | Under 5° before → after | Paired reduction (95% interval) | 5° to under 30° after | Change in advance | Checks passed at 100 vs 50 m |
|---|---|---|---|---|---|
| A | 30.3% → 1.5% | 28.9 (28.1–30.6) | 40.8% | −0.5% | 3 of 4 |
| B | 33.6% → 1.8% | 31.2 (29.9–34.9) | 41.9% | +4.5% | 2 of 4 |
| C | 34.3% → 0.8% | 33.5 (31.1–36.0) | 42.8% | −1.4% | 2 of 4 |

The revised rule failed the grid test for positive charge in A and C, height in B, and fork density in B and C. Changing link length alone produced no gentle turns. The 36 examples replay the first preselected seed in each group through the same display renderer. Neither rendering nor numerical consistency establishes the observed frequency of these turns. The field remains prescribed, the stopping length arbitrary and the growth clock unspecified.

## What if a growing tip remembers its direction over a distance?

[Locked plan](PERSISTENCE.md) · [Blood implementation](src/persistence.blood) · [Independent checks](persistence_check.py) · [Paired runs](persistence_study.py) · [Scoring](persistence_score.py)

FRK3 shifts the weights of viable links at a growing tip until the direction is sufficiently persistent or the correction reaches its cap. This preserves the total weight at each tip before grouping. The branching rule uses the revised mean extension length. Use `segments.grow(rotate=True,spacing=1000.,persistence=250.)` with distances in metres. A zero persistence value reproduces FRK2. Positive values leave the initial step and lateral choices unmodified before the groups are mixed. The 250 m assumption is a numerical experiment.

All 648 cases reached 10 km of **summed** branch length with usable tip histories. Within each run we measured how far apart two points were along the same ancestry when separated by exactly 1 km of channel. We averaged over eligible tip extensions. The table gives the median absolute disagreement between matched 50 and 200 m runs over 24 seeds. Each storm uses three rules at three resolutions. Storm C has a new configuration and new seeds. A and B share a seed schedule.

| Storm | Previous | Step-count rule | Distance rule | Reduction vs previous, 95% interval | 100 to 50 m checks passed |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 239 m | 229 m | 44 m | 194 m [174, 227] | 3 / 4 |
| B | 248 m | 248 m | 80 m | 168 m [122, 212] | 1 / 4 |
| C | 244 m | 251 m | 77 m | 167 m [109, 203] | 4 / 4 |

All six paired bootstrap intervals for the reduction in disagreement on this distance measure exclude zero. These are pointwise intervals conditional on the imposed storms. Both rules using directional memory are identical at 100 m by construction. The independent dense check used 315 decisions. A separate normalized Newton solve reproduced the activation counts, recomputed class probabilities and selections. Rotation, translation, charge scaling, polarity, blocked seeds and malformed inputs also passed.

**The overall resolution test failed.** In A the median forks per kilometre increased by 11.84% between 100 and 50 m. In B displacement, height and positive charge fell by 10.25%, 11.57% and 24.36% respectively. In C agreement on forks per km across 200 and 50 m was worse than the step-count control. The fine-grid median straight-step proportion increased to 32–35% from 5–6%. The correction still fell short of its target for 1.8–5.5% of eligible tip distributions across the nine distance-rule groups. Sampling on just 26 directions may bias the appearance.

The report uses the first seed in each case. It projects the actual simulated links through the wallpaper in a temporary renderer with identical camera, lighting and sky. The control affects shapes only. The display clock has no physical interpretation. The images are synthetic diagnostic projections. No measured optical or radio channel was used to choose the correction, and none of these results establish physical accuracy or perceptual quality.

## Does turning the charge regions change the discharge?

[First-step protocol](ROTATION.md) · [Follow-up protocol](FRAME.md) · [Blood basis](src/frame.blood) · [Full-tree tests](frame_check.py)

We rotated the prescribed charge regions around a vertical line through a seed at 6 km. Above a flat ground plane, a rotation should carry the electric field along with it. On a fixed grid the strongest available direction can be 22.5° away from a horizontal field. Near the growth threshold that can prevent every first step.

The new FRK2 option `segments.grow(spacing=1000.,rotate=True)` orients the 26 allowed directions once using the external field at the seed. The charge sources and the ground plane stay in world coordinates. Exactly vertical and vanishing fields retain the original axes. The original FRK1 protocol is unchanged.

| Diagnostic | FRK1 fixed grid | FRK2 aligned grid |
| --- | ---: | ---: |
| Above-threshold cases missed despite a valid path | 394 / 2,160 | 0 / 2,160 |
| Below-threshold cases blocked | 540 / 540 | 540 / 540 |
| Constant growth decision under rotation | 9 / 15 groups | 15 / 15 groups |
| Whole-tree agreement after rotating back | 0 / 128 | 128 / 128 |

The horizontal first-step sweep informed the change. In separate oblique tests, two source configurations × eight random sequences × eight nonzero rotations each were compared to their own 0° runs. The same draws had to reproduce parent links, stopping, positions, signed fields and charge history. Maximum FRK2 displacement was below 6 × 10⁻¹³ m, maximum relative charge error below 1.1 × 10⁻¹⁵ and maximum signed-field difference below 1.1 × 10⁻⁹ V/m. These are floating-point comparisons within the model. A separate dense solution checked the decisions in one oblique tree. The plots show seed 13410. The match counts use all seeds and unrounded 3D data.

The experiment establishes symmetry for the tested inputs. The imposed starting point, threshold, point limit, field sources and 26 directions still constrain the result. The lattice cannot follow subsequent bends in the local field. The vertical limit has no preferred azimuth. The earlier resolution results below describe FRK1. We have yet to establish resolution independence for FRK2 or compare its predictions with real lightning.

## What changed when we varied side branching with distance?

[Locked design](FORKS.md) · [Blood selection](src/forks.blood) · [Independent replay](forks_check.py) · [Run design](forks_study.py) · [Paired analysis](forks_score.py)

The field model is unchanged. FRK1 distinguishes extending an end from growing a side branch at an existing internal point. When both are possible, a mixture of their length distributions targets one lateral event per kilometre in the main experiment. This distance is an assumed test value. Field strength above threshold still sets relative odds within each group. A side branch on a previous fork adds no new fork site. The [literature on negative leader development](https://doi.org/10.1029/2019JD031360) motivates distinguishing side growth from tip growth. We do not model the attachment dynamics in that paper.

Result files encode the old rule as 0, the fixed 25% control as −1, and physical length trials as 500, 1000 and 2000 m. Each FRK1 step also records end and side weight sums, their conditional mean distances, probability of lateral growth and the number of active ends. The signed column uses the field at formation. A candidate absent from one group forces the other. We counted 1,801 forced end choices across the 768 runs and no forced side choices. All 768 reached the 10 km cutoff with growth still possible. The independent calculation matched all 315 checked decisions. Original SGM1 controls reproduce unchanged.

The main comparison uses the median absolute difference between each seed's 200 m and 50 m outcomes. The first 32 seeds use aligned spheres. For a separate 16 seeds we move the upper region horizontally by 1 km and average over 0°, 22.5° and 45° before pairing. Confidence intervals cover the reduction in that difference and use 4,096 paired resamples. They describe simulation variability only.

| Storm | Measure | Original gap | Distance rule | Reduction | 95% interval for reduction |
|---|---|---:|---:|---:|---:|
| Aligned | Forks/km | 3.047 | 0.293 | 90.4% | 2.698–2.926 forks/km |
| Aligned | Vertical span | 1,300 m | 950 m | 26.9% | 125–550 m |
| Aligned | Positive charge | 1.578 C | 1.261 C | 20.1% | 0.160–0.527 C |
| Shifted | Forks/km | 3.052 | 0.306 | 90.0% | 2.556–2.944 forks/km |
| Shifted | Vertical span | 1,450 m | 1,083 m | 25.3% | 92–550 m |
| Shifted | Positive charge | 1.733 C | 1.347 C | 22.3% | 0.009–0.601 C |

Both conditions met the joint improvement criterion. **Both failed the stability criterion.** With the new rule, halving 100 m to 50 m changed median fork rate, span and positive charge by 12.6%, 25.0% and 35.0% in the aligned case. In the shifted case the changes were 7.1%, 27.6% and 34.4%. The goal was under 10% for each. The aligned constant control still yielded 2.99, 1.48 and 0.70 forks/km at 50, 100 and 200 m. The angular grid permits only eight horizontal bearings. The 50 m grid still has very large local turns. Test persistence versus physical distance and rotational dependence separately before making physical claims. The simulated sky and width in the report illustrate the geometry and remain outside the measurements.

## What improved when the charge was spread along lines?

[Exact conductor](WIRE.md) · [Growth design](SEGMENTS.md) · [Fixed shapes](FROZEN.md) · [Line integration in Blood](src/wire.blood) · [Growth in Blood](src/segments.blood)

The field executable now supports two additional calculations. WIR1 solves for charge and a shared potential on prescribed segments. SGM1 redistributes charge while links grow. It uses one, two or four constant-density elements per link, an incremental triangular factorization for unequal segments, exact integrals of the reduced line kernel, and a grounded image. It checks that the elements are sufficiently long relative to the test radius and rejects bad pivots. Element charge histories remain available after each iteration. The compact wallpaper stays independent.

**Straight conductor.** The ideal test is a 2 km prolate spheroid in a uniform field. For the exact exterior solution see [Biswas, equation 12](https://arxiv.org/pdf/1801.09990#page=2). The earlier point approximation has an artificial radius proportional to spacing. The line calculation has access to the test body's true radius at each midpoint. It solves the charge without seeing the exact density. Comparisons assess the combined representation and radius change. They do not isolate integration alone. None of the test radii are estimates for real lightning. See [Skeltved et al., appendix A](https://doi.org/10.1002/2016JD026206) for limits of reduced formulations.

At 128 and 256 intervals the line method passed both 1% targets at all three radii. The worst dipole and field errors at 128 were below 0.005% and 0.023% respectively at the specified 50 m evaluation distance. The worst field error at 1 m was 0.533%. At 256 intervals the corresponding 1 m error was 0.214%. Independent endpoint-distance integrals and a dense solve gave a maximum relative charge discrepancy below 5.6 × 10⁻¹⁴. Ground reflection, sign, scaling, endpoint order and constant-voltage checks passed, as did 12 rejections. This is numerical verification.

**Growing discharges.** All 189 choices in three small test trees agreed with an independent replay. For the 224 runs in the sensitivity study the median absolute difference between the paired 200 and 50 m runs was as follows. The 50 m nominal electrical element case reuses existing runs at one, two and four elements per link as the growth interval increases.

| Model | Vertical span | Positive charge | Fork count |
|---|---:|---:|---:|
| LDR1 scaled radius | 1,350 m | 4.256 C | 29 |
| LDR1 fixed radius | 900 m | 0.936 C | 28 |
| SGM1 one element | 1,250 m | 1.619 C | 29.5 |
| SGM1 two elements | 1,250 m | 1.642 C | 30.5 |
| SGM1 nominal 50 m elements | 1,375 m | 1.684 C | 29.5 |

**The growth trial failed.** Two elements per link failed to beat both controls on any of the three metrics. From 100 to 50 m steps, median span changed 31.25% and positive charge 47.68%, above the 10% limits. All 224 runs crossed the 10 km length target with growth still possible. A step limit has no physical interpretation as a final flash. The replay uses seed 13010 at the same scale. The projected paths show the effect in the wallpaper renderer. Brightness and atmosphere remain illustrative.

**Fixed branches.** On 16 more synthetic trees, varying only charge resolution gave much smaller differences. Four versus eight elements per link changed positive charge by 0.248% and the probability distribution of the next link by 0.053% in median total variation. Worst values were 0.296% and 0.075% respectively. Four elements met the 1% goals. The identical random quantile still chose a different link on three trees because small shifts can cross a boundary between cumulative weights. Eight elements provide a numerical comparison only.

The distance experiment above tests whether repeated opportunities for a fork at every grid node contribute to the growth failure. The six earlier radio paths remain descriptive. None of the sensitivity or agreement metrics are physical validation.

## Growing a channel in a prescribed field

[Growth assumptions and protocol](LEADER.md) · [Blood solver](src/leader.blood) · [independent verification](leader_check.py) · [radius control](RADIUS.md) · [tilt comparison](TILT.md)

Starting at 6 km between two static charge regions, the solver redistributes charge so connected nodes have the same potential while retaining zero net charge. At each iteration only neighboring locations above threshold compete to grow. The random draw favors stronger fields. Each new point changes subsequent choices. The field rule draws on [Riousset et al. 2007](https://doi.org/10.1029/2006JD007621). The boundary solver, prescribed charge geometry and numerical representation differ.

The independent dense solve reproduced all 190 choices in two 96-node tests plus the blocked root case. Worst relative charge difference was 1.71 × 10⁻¹⁵ or less. The largest net charge defect relative to total absolute charge was below 2.24 × 10⁻¹⁶. This checks the equations as implemented. It cannot establish agreement with a storm. The replay shows the first specified seed, 12710, in seven conditions. The right image uses the wallpaper drawing routines at a fixed view and exposure. Charge colors, glow, width and playback speed are illustrative.

**112 runs, 16 per condition.** Doubling the threshold from 80 to 160 kV/m blocked every first link. All 96 other runs reached their computation limit. The table gives medians for three of the seven conditions, with the numerical radius set to 35% of grid spacing. The length sums all segments in the tree.

| Spacing | Nodes | Total length | Vertical span | Forks | Positive charge |
|---|---:|---:|---:|---:|---:|
| 50 m | 192 | 13.21 km | 1.525 km | 52.5 | 1.65 C |
| 100 m | 96 | 13.22 km | 2.250 km | 27 | 3.95 C |
| 200 m | 48 | 12.82 km | 3.100 km | 12 | 7.34 C |

**96 additional controls.** Each run reached 10 km of total length and still had eligible links. With the numerical radius held at 20 m the median spans were 1.40, 1.75 and 2.20 km at 50, 100 and 200 m. Coarse minus fine differences were positive in 16/16 pairs under each rule. With a fixed radius they ranged from 0.35 to 1.25 km, median 0.85 km. With radius proportional to spacing they ranged from 1.00 to 1.75 km, median 1.375 km. The model is sensitive to both the charge representation and the growth grid. Heights and branching are unreliable.

**32 new paths, examined at two lengths.** [Lyu et al. 2016, Table 1](https://doi.org/10.1002/2016GL069267) report six upward leaders with a median overall tilt of 14° and a median of the individual paths’ mean segment inclinations of 30°. At 256 nodes the corresponding sampled values were 19.4° and 43.7° for the vertically aligned sources and 32.2° and 43.2° after shifting the upper region 1 km east. All 16 runs in each group qualified at a 265 m sampling distance. At 96 nodes only 6 and 3 did. In the aligned case changing sampling distance from 200 to 350 m moved median segment tilt from 46.5° to 37.5° with 16 and 14 qualifying runs respectively. Pulse locations are irregular, and actual cloud charges are unknown. This is an exploratory discrepancy, unsuitable as an accuracy score.

Use these first LDR1 results as frozen controls for the segment experiments above. Keep independent balloon tests separate.

## Electric field

[Protocol](PROTOCOL.md) · [Blood solver](src/field.blood) · [charge density](src/cloud.blood) · [analytic checks](verify.py) · [flight model](telex.py)

The solver uses −∇²φ = ρ/ε and **E** = −∇φ. Nodes use a cubic mesh with second-order finite differences, red-black successive over-relaxation, fixed potentials on all six faces and a direct check of the remaining charge imbalance after each four sweeps or at the limit. Iteration has no physical time. The [vacuum permittivity](https://physics.nist.gov/cgi-bin/cuu/Value?ep0) approximates a homogeneous atmosphere. In the charge model each sphere of radius R contains a density 105Q/(32πR³) × (1 − r²/R²)² inside and zero outside. A reflected charge of opposite sign below the plane sets the exact grounded boundary conditions for this idealization. The [continuous comparison](clouds.py) uses enclosed charge to evaluate the field independently of the grid.

All 12 tests of four exact problems at three grid sizes passed. The uniform and quadratic references have relative RMS errors below 1e−7. On the 65³ grid with 125 m spacing, the sine test gave 0.113% relative field error and the external point charge plus image gave 0.0346%. The final refinement orders for field were 2.25 and 2.19. Face values, flux balance, symmetry, superposition, signs, repeatability, invalid inputs and exhaustion are checked independently. In a separate two-sphere example, ground-field error at 97³ nodes was 0.261% with the correct boundaries and 29.38% with side walls and top forced to zero. Both discrete solutions converged. These figures only quantify numerical accuracy for known inputs.

### Flight 41 · 29 June 2004

The merged balloon profile has 2,298 rows. Removing 876 invalid locations and then 232 altitudes outside 1–10 km leaves 1,190. The split fixes 453 fit readings, 264 buffer readings and 473 hidden readings across nine 400 m bands. Fit nine unknown charges in a stationary vertical stack and a vertical background by least squares, using only training Ez. Prediction uses the recorded balloon position. The assumed ground altitude is 400 m. Horizontal distances use a local spherical projection. The [protocol](PROTOCOL.md) gives dimensions and exclusions.

| Vertical field estimate | RMS error (kV/m) | Mean absolute error (kV/m) | Correct sign |
|---|---:|---:|---:|
| Zero | 35.26 | 22.65 | 0.0% |
| Straight-line interpolation | 11.00 | 6.69 | 88.2% |
| Blood, 400 m grid | 27.57 | 18.09 | 66.2% |
| Blood, 200 m grid | 26.78 | 17.63 | 63.0% |
| Same charges, continuous solution | 26.67 | 17.50 | 63.2% |

The 200 m model differs from the continuous solution by 0.657 kV/m RMS at the test positions. That difference includes the grid and sampling interpolation. It is not an additive part of the 26.78 kV/m RMS error. Within 5.3–5.7 km altitude the balloon averaged −134.5 kV/m and Blood estimated −42.2 kV/m. Those 18 readings account for 46.2% of the model's squared error. Omitting one band at a time without refitting gives 20.02–29.78 kV/m for Blood and 6.98–12.15 for interpolation. This sensitivity range is not a confidence interval.

[Secondary diagnostics](diagnose.py) kept the solution fixed. The total field magnitude had 30.80 kV/m RMS error and the horizontal magnitude had 23.76 kV/m. Interpolating measured magnitudes gave 10.90 and 5.36 kV/m, respectively, with access to additional training components. Horizontal measurements are sensitive to instrument swing. An [exploratory rule](DISCRIMINATION.md) found the instrument trace in six of nine label-hidden pairs against Blood, and the same number against interpolation. These comparisons share a single trajectory. They cannot establish indistinguishability, a general error rate or a unique charge configuration. Altitude interpolation uses data from both sides of each gap.

## Tower current and camera · 24 July 2021

[Protocol](CURRENT.md) · [Blood pulse](pulse/src/main.blood) · [decoder and fit](current.py) · [camera measurements](camera.py)

The raw minimum of the selected 45 ms window on the lower PEM channel is −12.152 kA. Its time anchors the test. The first model is a squared exponential rise multiplied by exponential decay plus a constant. It uses 220 training averages at 0.5 µs spacing through 30 µs after the peak. The next 400 averages are hidden. Its fitted rise parameter reached the imposed 80 µs upper limit. The 39.8 µs decay time and other coefficients describe this constrained fit only. The error on training averages was 0.330 kA.

| Hidden 200 µs | RMS error (kA) | Mean absolute error (kA) | Charge (C) | Integral of squared current (A²s) |
|---|---:|---:|---:|---:|
| Tower | — | — | −1.380 | 10,181 |
| Blood single pulse | 4.344 | 4.106 | −0.558 | 3,157 |
| Pre-pulse level | 7.135 | 6.898 | 0 | 0 |
| Last 5 µs average | 3.896 | 3.443 | −2.068 | 21,390 |
| Single exponential, last 20 µs | 1.919 | 1.797 | −1.022 | 6,265 |

Charge and squared current use the same pre-pulse offset and only the hidden time interval. The first model underestimated charge magnitude by 59.5% and the integral of squared current by 69.0%. That integral is not energy in joules. The reference is a measured current in one tower, affected by sensors, noise and structure. The test conditions on the main peak and does not predict when lightning strikes.

The MP4 contains 1,890 frames at a playback rate of 30 fps. The burned-in timestamps span 171,426 µs across 1,889 intervals, averaging 90.75 µs per frame. The timestamp clock differs from the recorded event UTC and the inferred interval does not exactly match the nominal rates in the paper. Treat these observations as a separate camera sequence. Do not synchronize the current and video by aligning their maxima. No measured light-to-current law is inferred.

Frame 407 maximized the positive sum of 8-bit luma changes from frame zero over the upper 478 rows. The later local minimum (417) and rebound (422) were chosen after inspection. Their signals were 6.28% and 20.14% of the peak. All 1,212 pixels brighter than the initial level by over 48 code units in frame 422 were within the 4,362 such pixels at peak. Intersection divided by union was 27.79%. The four chosen thresholds gave 19.81–27.79%. Exposure, image clipping, apparent reflected copies and compression make this a description of the recorded frames. No statement about current or channel diameter follows.

## Data and licensing

- Michael Stock, Eric Bruning, Kristin Calhoun, Edward Mansell, Vanna Chmielewski, Jacquelyn Ringhausen, Sean Waugh and Stephanie Weiss. [Balloon-borne Electric Field Meter](https://doi.org/10.5281/zenodo.17048214), 2025, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). TELEX flight 41 merged CSV, filtered and split into altitude bands. [Instrument and tilt analysis](https://doi.org/10.1175/JTECH-D-25-0015.1).
- Toma Oregel-Chaumont, Antonio Šunjerga, Jérôme Kasparian, Marcos Rubinstein and Farhad Rachidi. [Mt. Säntis upward positive flash](https://doi.org/10.5281/zenodo.14035777). The excerpts, camera frames and adaptations in these reports retain [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Changes include unit conversion, clipping time windows, averages, descriptive statistics, plotted comparisons and slower playback. [Published analysis](https://doi.org/10.1029/2024JD042754).

## Current model extension

[Heidler verification](HEIDLER.md) implements the published sum of Heidler functions and analytic derivative in Blood. Its six-term example checks the implementation independently of field recordings. See heidler.csv and reference-pulse.csv in out/.

[Three new flashes](HOLDOUT.md) uses a single fitted Heidler term, the first Blood pulse and three simple controls. Run the following from science/ to re-extract the retained windows. Only download if needed. The three selected compressed members total about 272 MB. Unpacking needs a temporary 240 MB per member, one at a time. This requires bsdtar and a RAR-compatible decoder. The recorded run used UnRAR 7.30.

```sh
python -B archive2016.py out/2016
python -B holdout.py out/2016 --extract
python -B comparison.py
```

For the existing saved data use holdout.py with the directory containing the three .window files and omit --extract. Directory paths can differ between a restored archive and the original worktree. Rebuilding the HTML does not require downloading the entire archive.

## New Mexico current test

[Independent site protocol](LANGMUIR.md) · [locked file hashes](langmuir.sha256) · [data and license](https://doi.org/10.5281/zenodo.8030739)

Place the original polarity_asymmetries_data.zip from the deposit in an input directory. No extraction or MATLAB installation is required. The reader checks identity, MAT layout, dimensions and columns. The source clock contains small variations. The new explicit-time input to Blood evaluates and integrates directly on this clock. Python estimates coefficients from the visible part. The reporting code reads the resulting CSVs offline.

```sh
python -B build.py
sha256sum -c langmuir.sha256
python -B external.py
python -B external.py out/records
python -B external_report.py
```

One flash per date, hidden sampled times from roughly +32 to +228 µs relative to the supplied peak. Absolute excursions above or below a local background were scored, without a signed charge inference. RMS current errors in A follow.

| Flash | Two terms | One term | Exponential | Last two mean | Background | Two-term area error |
|---|---:|---:|---:|---:|---:|---:|
| 2014-08-15 | 293.6 | 1,251.7 | 785.0 | 4,366.6 | 2,995.5 | −10.22% |
| 2012-07-23 | 233.5 | 249.2 | 249.0 | 181.2 | 250.3 | −85.17% |

**The two-term candidate failed the preselected criterion.** In 2014 the area discrepancy narrowly exceeded 10%. In 2012 the second surge near +148 µs reached 671 A above background while the model gave 17 A. Both fitted slow terms reached the 80 µs lower bound. The clipping screens gave no warning. No instrument-level guarantee against clipping is available. The earlier field solver and the desktop are unchanged. Keep these two flashes as evaluated cases. Explore mechanisms for renewed current and evolving background on other storms. Guard against adding a pulse at a peak found in a withheld period.

Derived from C. L. da Silva, W. P. Winn, M. C. Taylor, G. D. Aulich, S. J. Hunyady, K. B. Eack, H. E. Edens, R. G. Sonnenfeld, P. R. Krehbiel, E. M. Eastvedt and J. J. Trueblood (2023), [two Langmuir flashes, v1](https://doi.org/10.5281/zenodo.8030739), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes include column and time selection, local baseline subtraction, absolute values, alignment and model comparison.

## Fast field samples along a path

[Protocol](POINTS.md) · [Direct evaluator in Blood](src/points.blood) · [Checks](points.py)

With prescribed compact spherical charges above a flat grounded plane, the enclosed charge gives a direct solution at any point. The new PTS1 request accepts a list of positions. Run `python -B points.py out/records/TELEX_raw.zip` after the full checks to repeat the benchmark with the original nine fitted charges. Use the original grid solver for general interior charge distributions or prescribed boundary arrays. Both solvers describe static fields. Neither models the development of a storm.

The probe results agree with the continuous Python reference to relative L2 errors below 4 × 10⁻¹⁶. The gradient check gave 8.70 × 10⁻¹¹ and the charge integral agreed within 1.34 × 10⁻¹⁵. At 1,751 off-grid positions the grid vector error fell from 6.25% to 1.60% on refinement from 33 to 65 nodes per axis.

On this M4, evaluating potential and all three field components at 1,190 TELEX positions took 0.457 ms with direct sampling and 390.695 ms with the 65-node solve and interpolation. These are five-call medians including process overhead. The measurements exclude fitting and compilation. The ratio of 855 applies only to this calculation. Held-out vertical RMSE was 26.675 kV/m directly and 26.777 kV/m on the grid. Linear interpolation was better at 10.998 kV/m. The difference between those two field calculations was 0.657 kV/m RMS. Removing the numerical grid error leaves the main prediction problem unsolved.
