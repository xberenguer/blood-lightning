# Straight channel verification before testing new growth

## Question

What happens when only the number of charge elements changes? Freeze the body, imposed field and observation locations. The original LDR1 solver uses the local voltage of a point charge at an artificial distance 0.35 times the grid spacing. Test a second representation, uniform charge on each straight segment. This is an electrostatic diagnostic. No camera or balloon data enter it.

## Exact solution

Use an isolated conducting prolate spheroid with vertical semi-axis c = 1,000 m and transverse semi-axis b = 0.1, 0.5 or 1.0 m, centered at zero. Prescribe upward E = 80,000 V/m in free space. These are test dimensions. A lightning channel has no assumed spheroidal cross section. Take the focal half-length f = sqrt(c²−b²). The density on the focal line is λ(s) = k s over −f ≤ s ≤ f. Reflecting the half-ellipsoid in [Biswas, equation 12](https://arxiv.org/pdf/1801.09990#page=2) and taking background potential −E z gives

    k = 4πε E / [ 2 log((c+f)/b) − 2 f/c ]
    positive charge on the equivalent line = k f²/2
    dipole moment = 2 k f³/3
    axial field at z > c = E + k [2 f z/(z²−f²) − log((z+f)/(z−f))] / (4πε)

The last formula follows by differentiating the integral for the potential. Check the boundary independently with the primitive for a linear source at off-axis points. Check the axial derivative numerically. The line charge is an equivalent source. The exterior field and dipole are the targets. Do not interpret charge on a half-line as measured surface charge.

## Numerical models

Use 8, 16, 32, 64, 128 and 256 equal intervals spanning the foci. Control 1 uses the original node rule at both ends and all internal vertices. Control 2 uses point charges at interval centers and the same self term. Both omit ground images only for this free-space test. The trial distributes each unknown charge uniformly throughout its interval and tests voltage at the physical surface over the midpoint. For a point x, axial distances u and u−l to the ends, segment length l and perpendicular distance d, the average kernel is

    [asinh(u/d) − asinh((u−l)/d)] / l.

For straight axial sources the radial test distance is b sqrt(1−z²/c²). This calculation uses the known shape alone, never the analytical density. Charge and common potential must be solved simultaneously with zero total charge. Check the reduced approximation only where intervals exceed the test radius by at least a factor of four. The geometry of a cloud leader and the instability of fine axial discretizations are discussed by [Skeltved et al., 2017, appendix A](https://doi.org/10.1002/2016JD026206). This trial is distinct from their full surface calculation.

## Checks and thresholds decided before the runs

Report relative error of dipole, positive equivalent charge, axial fields 1, 10, 50 and 100 m above the tip, surface potential between collocation points and neutrality defect. At 128 and 256 intervals aim for <1% absolute relative error in dipole and field 50 m ahead at every radius. Require better accuracy than both point controls in those two quantities at 128 and 256. Report failures including near-tip errors. Check polarity, scale, zero field, order reversal, ground images and a bent wire. Use a dense independent solve and independent quadrature or log distances for the integrated kernel. Require charge agreement within 1e−9 relative and neutrality below 1e−10. Reject malformed, singular, under-resolved and nonfinite inputs. Keep all original studies frozen. A successful ideal conductor test does not validate branching, breakdown or storm predictions.
