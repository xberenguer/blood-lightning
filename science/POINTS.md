# Direct sampling of the static field

For the prescribed smooth spheres, a flat grounded lower plane and uniform background only, compute the continuous field at requested positions. This avoids solving for unused grid values every time the parameters change. Keep the grid path for arbitrary interior charge and nontrivial boundary data. A different numerical solution to the same model cannot fix an incorrect charge layout.

## Checks decided before comparison

Use SI throughout. Require relative L2 errors below 1e-11 against the existing continuous Python solution for both potential and vector. Check zero ground potential and tangential field. Exercise the centre, surface, exterior, overlapping sources, mirror image, a uniform background and mixed signs. Compare negative central differences of potential to all three field components and integrate electric flux on spheres completely above the plane around one source to check enclosed charge. Require both relative errors below 1e-6. Include invalid input and repeatability tests. On the existing two-source benchmark, require smaller 65-node error than 33-node error at the same off-grid probes.

Use TELEX flight 41 and its frozen nine charge coefficients to time a paired calculation at the original positions. Measure the median of five calls each, including Python-to-Blood round trip and interpolation to all positions, with one warmup per method. Exclude compilation and fitting. Report the discrepancy between numerical methods and the withheld RMSE against measured Ez separately. The flight is already known. This is a regression check, not a new validation case.

Keep the Nanchang electric fields withheld. Only use navigation metadata. Match the two trajectories on unique common whole seconds in column C. Exclude isolated out-of-order jumps, positions adjacent to impossible time steps or apparent speeds over 100 m/s, and duplicate seconds from both records. Show the horizontal distance over the shared 6–12 km band, the height difference and how many samples are unavailable. No infilling or absolute time conversion. Treat metres as an interpretation of the source height and state the datum uncertainty.
