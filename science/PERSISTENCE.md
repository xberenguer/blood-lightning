# Can tip direction persist over distance as the grid changes?

## Model and motivation

A preceding diagnostic at 50 and 200 m found comparable tip turns and 36–42% less straight-line progress over the same 1 km on fine grids. The following tests numerical consistency in prescribed storms. No optical, radio or atmospheric measurements are used for fitting. The scale below is a hypothesis and is not inferred from the target data.

Keep the FRK2 seed frame, 26 allowed directions, spacing L = 1000 m, 80 kV/m threshold and equilibrium calculation. Introduce FRK3. At a non-origin vertex with exactly one incident edge and an eligible outgoing link j, compute the cosine c of its turn from the incoming direction, and d, half the sum of incoming and outgoing length. This is the distance between their midpoints along the path. Use the score

    a_j = c_j − exp(−d_j/P)

The original positive field weights w are adjusted within this one tip by multiplying by exp(k a_j), with total weight at that tip restored. For k=0 leave weights alone if the mean score is already nonnegative. Otherwise find the smallest k ≥ 0 making the weighted mean score zero, capped at 12. The derivative is the weighted variance, so bisection applies. Record cases still below target at the cap. Never activate an ineligible link. Keep the origin and lateral choices unchanged. Recompute the end and side class probabilities from the adjusted mean lengths. P=0 must exactly reproduce FRK2. Check rotational symmetry, sign, scale, translation, blocked inputs and a separate dense replay with independently computed probabilities.

## Locked comparisons

Use the two unrotated oblique geometries of FRAME.md, each with seeds 13610–13633, h = 50, 100, 200 m and three rules. The reference uses FRK2. The primary hypothesis uses P = 250 m, one quarter of the 1 km observation distance. A step-count control uses P = 2.5 h. The latter equals the primary exactly at h = 100 m. All other defaults match the tip diagnostic, two electrical subdivisions, 1 m radius, first whole link crossing 10 km total, record failures. Do not pool the two storms. These source configurations were used for the diagnostic. Test separately on a third configuration with lower and upper horizontal positions (410, −680) and (−370, 980) m, seeds 13710–13733. No adjustment after seeing outcomes. Use the first seed of each case for displays.

For each run take equal weight per tip extension with at least 1 km of ancestry, excluding the origin and lateral creation. Interpolate at exactly 1 km along its ancestors and average straight-line distances. Mark any missing run. Record height, positive charge, forks/km, nearly straight (turn below 0.1°) proportion among all tip extensions and length per link. Assess directions hitting the cap as a fraction of active non-root tip distributions examined. Large straight fractions may create visible grid runs.

For each storm compare 200 to 50 m absolute gaps paired by seed for displacement, height, positive charge and forks/km. Report median gap reduction vs FRK2 and step-count control with 95% percentile intervals from 4096 paired resamples by seed, RNG seed 739. Primary evidence for distance scaling requires both lower bounds above zero for displacement in all storms. Quantify other outcomes separately. Each estimate is marginal. Require every run to reach the target and less than 10% change in medians for all four metrics from 100 to 50 m before calling the rule stable. A passing result still cannot establish physical accuracy. Reject use on the desktop without separate optical evidence.
