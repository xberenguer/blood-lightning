# Electrical relaxation on a prescribed channel

RCF1 is an independent Blood mode. Run the compiled storm-field through flow.solve or use python -B flow_check.py and python -B flow_report.py after building. The interactive replay in out/How charge moves.html uses actual solver samples. The fixed straight and forked geometries do not grow. The clock, line conductivity and thresholds are synthetic controls. The model cannot predict a flash, engineering loads, atmospheric lifetimes or certification margins.

## Test

The test uses the project's frozen Conduction reference and fixtures, included as flow_reference.py and flow_fixtures.csv. They predate the transfer-coordinate implementation. The Python oracle solves a separate initial-value problem by diagonalizing a matrix in neutral coordinates. An additional unequal fork uses an endpoint-distance kernel and a dense junction calculation. These test the numerical implementation against the same underlying assumptions. No camera or atmospheric data enter the solver.

The two 25 m models start uncharged at 6 km with a uniform upward field of 1 V/m, 1 m softening radius, line conductivity K of 0.01 S m and a ground image. Each upper tip has a probe 100 m above it. The external field is imposed. The ground plane is not electrically connected. A straight 800 m channel and a fork with a 400 m trunk and two 300 m arms have different total lengths and heights. The intact and interrupted forks have identical geometry.

| Numerical comparison | Straight | Fork |
|---|---:|---:|
| Error in charge at one slow time, 4 steps | 6.36% | 6.28% |
| Same comparison, 256 steps | 0.1090% | 0.1075% |
| Observed time order on last doubling | 0.998 | 0.998 |
| Field discrepancy at 56.667 µs for 100 m vs 6.25 m panels | 2.430% | 2.199% |
| Same comparison for 25 m vs 6.25 m panels | 0.531% | 0.499% |
| Field discrepancy for 25 m panels vs exact time integration on that same mesh | 0.052% | 0.053% |
| Field after 32 slow times, V/m | 4.694 | 3.886 |

The 6.25 m spacing is a finer comparison, not ground truth. At 25 m the observed spatial discrepancy of this field is about ten times the time integration discrepancy. Coarse spacing can change a threshold decision. The replay instead uses a common 1 µs step on both trees through 320 µs. At 10 µs the third case sets K to zero on section 13, retains its charge, and recomputes current without changing any geometry. The field at the last frame drops from 3.878 V/m in the intact fork to 2.980 V/m in the interrupted one. Use the slider for exact sample times. Values are rounded for display.

## Method

Each panel has total charge q. Its midpoint voltage is v = φ + Pq. WIR1 integrates a softened line charge at a target point. RCF1 divides its coefficients by 4πε and averages the matrix with its transpose to form P. This deliberately alters the raw fork operator. A separate WIR1 test preserves the original unsymmetrized equilibrium. The one-way probe retains the original integral. Reject systems without a positive quadratic form on all tested neutral directions, including directions blocked by a break.

A panel of length l has half-panel conductance g = 2K/l. An open panel couples electrostatically but carries no current. Every conducting vertex voltage is the conductance-weighted mean of the incident midpoint voltages. At each vertex choose one conducting panel as a return. Each other conducting panel contributes a column of C that adds one unit to that panel and subtracts one from the return. R contains the return half-resistance for columns sharing a vertex plus the individual half-resistance on the diagonal. A backward Euler step solves

    (Cᵀ P C + R / Δt) x = −Cᵀ v
    q_next = q + C x.

A Cholesky factor is reused until topology or coefficients change. The paired transfers conserve charge separately in disjoint components. The energy F = qᵀPq / 2 + (φ − φ₀)ᵀq falls each step by Joule power at the end of the step times Δt plus numerical damping ΔqᵀPΔq / 2. These are reported separately. F is relative to the initial uncharged state, not absolute storm energy. An increasing forward field and decreasing F can coexist.

## Interface and bounds

The 64-byte little-endian header in flow.py holds RCF1 as a padded integer, n, dt in s, ε in F/m, radius in m, ignition threshold in V/m, ground flag and propagation threshold in V/m. Payload starts with the step count, origin vertex, target xyz in m and two ambient potentials in V at origin and target. Supply n+1 unique vertices, then n zero-based parent indices, then n rows of midpoint ambient voltage, K and starting charge in C. Panel i starts at parent[i] ≤ i and ends at vertex i+1. At most 192 panels and 4096 steps, with product ≤ 262144. Require global neutrality, panel lengths at least four radii and a noncoincident probe. Supply a physically separate probe and a nonintersecting tree. The adapter does not find all segment intersections.

Rows include the initial state. Columns are q, midpoint v, vertex u, signed current into each panel at each end in A, F in J, power in W, damping in J, signed forward field, propagation excess, signed ambient field, ignition excess and a validity flag. Both excesses use max(|field| − threshold,0). A disconnected origin has no propagation test. The adapter masks unavailable voltages and fields with NaN. These diagnostics do not choose a direction or a growth time. The frozen tests use ε = 8.8541878128 × 10⁻¹² F/m. Default calls use field.EPS0.

See out/flow-checks.csv, flow-time.csv, flow-mesh.csv and flow-tips.csv. Keep this mode independent of the FRK growth controls until a multi-site restart test and empirical validation.

## RCF2 · multiple directions on the same state

Use flow.solve_many to investigate directions without repeating charge integration. Each probe has an origin node, a target position and two ambient voltages. Multiple probes can start at one junction. Provide nodes as a one-dimensional array of vertex indices and probes as an m by 3 array. Ambient source_V and target_V and optional polarity can each be a scalar or a vector of length m. All previously documented physics, constraints and units apply. The four field outputs have shape (steps+1, m). Disconnected origins have NaN for forward and prop_weight, including when seed_weight is positive.

The forward field is (vertex voltage − total potential at the target) / distance. A requested polarity of +1 accepts only forward > prop. A value of −1 accepts only forward < −prop. The default 0 uses either sign. These are selection rules for the voltage difference along a displacement, without a prescribed law for leader polarity. All probes retain the original signed field. The independent ignition excess is always based on the magnitude of the ambient difference. No probe affects charge evolution.

On the wire use the RCF1 header with magic RCF2. Supply two little-endian unsigned 64-bit counts for steps and m, followed by m descriptors. Each descriptor starts with the sign tag (0 either, 1 positive, 2 negative) and an origin index, then five doubles for target xyz, source ambient voltage and target ambient voltage. The tree and panel data follow as in RCF1. Limits are 1–256 probes and m × steps ≤ 131072 in addition to the original panel and history bounds. Each output row starts with the same 5n+4 state words, then m consecutive five-word groups of field, propagation excess, ambient field, ignition excess and validity. The legacy single-ray byte format is unchanged.

After building run python -B ray_check.py for parity, permutations, signs, open circuits, malformed input and size limits. The legacy controls still run via flow_check.py. The new mode reuses the same factorization and charge history. Additional directions require one potential integral per panel up front and a dot product per step. Measurements of the time saved by batching include avoided process startup, transfer and repeated integration.
