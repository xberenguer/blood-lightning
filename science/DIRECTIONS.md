# Separating fixed bearings from link length

The previous distance rule reduced the spread of 1 km displacements but left about one third of fine-grid tip steps perfectly straight. Is that excess a property of the restricted directions? These numerical controls use three prescribed geometries. No camera, radio or balloon observations enter fitting. No assumption that real lightning never travels straight.

## Treatment and controls

Extend FRK3 as FRK4. Reuse the initial field-aligned 26 choices at the origin and leave them unchanged for the whole discharge. Elsewhere use four settings.

| Setting | Candidate axes at a new vertex | Link lengths |
|---|---|---|
| fixed | original orientation | h, √2 h, √3 h |
| rotate | independent rotation of the 26 directions | h, √2 h, √3 h |
| length | original orientation | 1.35 h |
| both | independent rotation | 1.35 h |

The first two are primary. The last two isolate a length change. 1.35 is near the previously measured mean length per h. FRK4 draws a uniform unit quaternion by normalizing four independent standard-normal values in a separate stream and applies it in the seed-field frame. All 26 directions at a vertex stay fixed after creation. Test identity quaternions against FRK3 for unchanged lengths, including the original zero-memory limit. Retain 250 m tip persistence, 1000 m branch spacing, two electrical panels, 1 m numerical radius and 80 kV/m threshold. The candidate menu is finite even when orientations vary.

Use the same clearance calculation for the four settings. Exclude endpoints closer than h/2 to any existing vertex. For segments without a common vertex, require a separation of at least h/4 over the full segments. For segments sharing the start, require both other endpoints to be at least h/4 from the opposite segment. This is a numerical exclusion distance, not a measured leader radius. Verify against a separate closest-point calculation. Test actual selections, charge history and weights with an independent dense solve. Check symmetry about vertical for oblique sources, polarity, zero field, malformed and truncated requests.

## Locked evaluation

For each of the three geometries in PERSISTENCE.md and h of 50, 100 and 200 m, use seeds 13810–13825 for A, 13910–13925 for B and 14010–14025 for C. Pair the same selection stream for all cases within a geometry and seed. Use an independent orientation stream initialized by the seed and 41073. Keep its prefix fixed on refinement. Include the first entire link crossing 10 km summed branch length. Count all failures and report missing outcomes. Show first seeds without curation. Use per-run summaries then seed medians. These are 576 runs over synthetic input conditions.

Primary test at 50 m compares the fraction of true tip turns below 5° and the fraction from 5° through under 30° between rotate and fixed. Also report turns below 0.1°, mean angle and the longest contiguous stretch keeping all individual bends below 5° along any ancestral path, including through forks. Require the median paired reduction for under 5° to exceed 10 percentage points, its 95% lower bound above zero and the median share in 5° to 30° to increase in all three storms. This guards against merely making aligned steps infinitesimally crooked. Require absolute change of the median 1 km advance below 10% at 50 m in each case as a separate preservation check.

Independently, repeat the 100 to 50 m stability criteria on median advance, height, positive charge and forks per kilometre. All must change by less than 10% with full reach. Report paired endpoint gaps (200 vs 50 m) and angle-limit activity. Use deterministic paired percentile bootstrap on 4096 draws of whole seeds per geometry, RNG 743. Treat intervals as marginal on these sources. Fixed length is exploratory. Do not choose a primary variant after looking at the results. Numerical consistency cannot establish physical accuracy or make a wallpaper deployment decision.
