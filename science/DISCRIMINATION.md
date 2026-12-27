# Exploratory label-hidden test · TELEX 41

The measured answer key for this flight is already known to the developer. This exercise tests one fixed numerical rule. It cannot produce an independent human blind test or establish performance on an unseen storm. The nine pairs are correlated.

For each of the nine withheld 400 m bands, compare the balloon vertical field with the frozen Blood 200 m grid estimate at identical locations. Randomize left and right using a seeded shuffle. Give the decision rule only two arrays of field values and shared altitudes. No model labels, timing, band identities or correctness feedback. Unmask only after all decisions. Count points only once in each band.

Use a four-bin comparison to reduce sensitivity to instrument noise and unequal sampling. Average each trace within each successive 100 m interval in the band. Omit a pair with any empty interval and disclose the count. The rule picks the trace with the larger root mean square second difference (curvature), with no scaling or fitted threshold. Ties get half credit. Test a second version after centring and scaling each four-point trace to unit RMS, leaving constant traces at zero. This checks whether the same cue works after removing mean and amplitude. Apply the same rules to the interpolation baseline as a control. Report both results whatever the outcome.

The detector may distinguish measurement noise, unresolved variations, the sampling and reconstruction method, or model errors. This tests separability of these particular outputs. It does not test whether a bolt looks real, how an observer would vote, or which physical process is missing. A score near chance by a limited detector cannot demonstrate equivalence.
