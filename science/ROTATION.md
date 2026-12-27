# Can turning the same test storm block the first step?

Follow-up prompted by the eight possible horizontal bearings in the distance study. This tests the ability to grow from an imposed seed, not atmospheric initiation. No use of observations.

Set z = 6000 m. Place the two 1500 m spheres at the same height, with centers at ±2000 m along a horizontal direction. Use equal and opposite strengths. The positive sphere is on the negative side. The grounded plane is invariant under rotation about the vertical. For each orientation set the field at the seed to a fixed multiple R of the 80 kV/m threshold. The required charge magnitude is

    Q = 4πε E / [2 (1/d² − d/(d²+4z²)^(3/2))]

where d is 2000 m. A direct probe must measure the target vector to relative error below 1e−10. Evaluate the exact mean field along a straight horizontal link in the imposed direction as an off-grid witness. If that exceeds threshold, an admissible direction exists. Record how often FRK1 blocks all directions despite the witness. Require the decision to stay the same under azimuth rotation for a numerical symmetry pass.

Use R = 0.95, 1.01, 1.05, 1.10, 1.25 and h = 50, 100 and 200 m. Test 180 azimuths per condition over [0°,90°) in 0.5° increments. Use one step at most and fixed draw 0.28125. Recompute all 26 link fields independently. Check counts, signed selections and weights. Include the analytical limit for a locally uniform horizontal field, where the strongest projected component is E cos(delta) for the nearest horizontal bearing, delta ≤ 22.5°. This yields a limiting blocked fraction max(0,1−acos(1/R)/(π/8)) above threshold. No interpretation as a physical failure probability.
