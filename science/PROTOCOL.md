# Electric field verification protocol · 1

## Claim to test

For a static three-dimensional charge density with known face potentials in a homogeneous dielectric, the Blood solver should converge to the electrostatic solution. Use SI units and a cubic, node-centred Cartesian mesh. The model has no physical clock. The iteration count is numerical.

These criteria are internal numerical checks, with no claims about required tolerances for any application. The solution tests are fixed before comparing the grid sequence. The smoke test used a different nine-node cube.

1. Preserve fixed faces exactly. Match a constant field with nonzero components on all three axes and a uniform charge with quadratic potential. Target relative root mean square vector error below 1e-7.
2. Compare with a smooth three-dimensional sine potential with different frequencies along y and a point charge above a grounded plane with the point outside the computational cube. Use 17, 33 and 65 nodes on a side on the same 8 km box. Require the error order log2(error on coarser grid / error on finer grid) to exceed 1.7 on the last pair for both potential and field. Include faces in errors. Normalize by the root mean square exact quantity, using the vector norm for the field.
3. Check the final discrete Poisson equation independently, using an absolute charge density residual below 1.1e-18 C/m³ on interior nodes. Compare net interior charge with flux evaluated on the faces of the corresponding interior control volumes. Check signed field direction and superposition.
4. Require exact repeatability on this machine for duplicate input. Reject bad dimensions, invalid coefficients, nonfinite numbers, incomplete payloads and iteration exhaustion. Exhaustion must return no field.
5. Report a second, predictive boundary test separately. Conceal the correct side and top face potentials in a synthetic known charge case and see how predictions change. A low solver residual cannot establish the correctness of those boundaries.

Document failing cases and revisions. Independent instrument data is required for physical validation.

## First instrument comparison · TELEX flight 41

This exploratory test measures interpolation in one archived balloon profile. Before fitting, inspect only the format, first two rows and last row. Predict withheld vertical electric-field readings, in the file's polarity convention. Use the reported balloon locations as inputs. The balloon moves through an evolving storm. This experiment deliberately tests the limitations of a static field and cannot verify a forecast.

- Use the merged CSV from Stock et al. (Zenodo 17048214). Require finite Ez, longitude, latitude and altitude, valid coordinates, absolute Ez below the sentinel magnitude 999999 V/m and altitude in [1000, 10000) m. Report exclusions.
- Withhold the middle 400 m of each 1 km altitude interval starting at 1000 m, including 1300 m and excluding 1700 m in the first interval. Exclude an extra 100 m on each side from training. Freeze these nine test blocks before examining their fields.
- Approximate ground by 400 m altitude. Place nine compact spherical charge regions on a fixed vertical axis at the median training location with heights 1500 through 9500 m above ground, spacing 1000 m and radius 1250 m. Fit signed charges and a uniform vertical background using least squares on training Ez. The geometry and stationarity are hypotheses. Ground is a flat conducting plane. Keep side and top boundary potentials consistent with the assumed charge distribution.
- Solve on a 12.8 km cube with 65 nodes per side and check grid sensitivity at 33. Evaluate at balloon locations by trilinear interpolation. Compare to a zero-field prediction and to straight-line interpolation between measured altitude levels using only training observations. Score RMSE, MAE, bias, polarity agreement, correlation and RMSE divided by observed RMS. Report individual blocks as clustered measurements. Do not retune on this flight or treat the blocks as independent storms.

## Secondary diagnostic on the same flight

Added after the vertical comparison. Freeze the nine source coefficients and the 65-node Blood solution. Do not use either horizontal component in the fit. Use the same test rows, excluding any nonfinite or sentinel horizontal readings. Before evaluating, choose the Euclidean magnitude of all three components as the main diagnostic and horizontal magnitude as a secondary one. Rotation in the horizontal plane preserves both. Use horizontal magnitude with caution due to instrument swing. Compare with linear interpolation between magnitudes on the training side, which has the advantage of extra measured components. Include a control using the absolute value of the Blood vertical estimate alone. Do not use this comparison to infer a measured horizontal direction, a separate storm or intrinsic EFM uncertainty.

As a sensitivity check on the original comparison, remove each altitude band from the score in turn with no refit. Report the range and the count of bands where the model beats interpolation. This is a diagnostic of dependence on these groups, not a confidence interval.
