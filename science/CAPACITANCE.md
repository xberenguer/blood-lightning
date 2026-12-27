# Charge retained by fixed conducting pieces

CAP1 is an offline Blood mode for a prescribed network of 2–32 conducting bodies. Each body is an equipotential internally. A time-varying link can carry current without changing the geometry. The Maxwell capacitance matrix C is constant in farads, symmetric, has positive row sums and nonpositive mutual entries. The external input b is the vector of voltages in volts each body would have if separately neutral. The node charges q in coulombs determine U = b + C⁻¹q. A grounded reference does not give a conducting path to ground. The initial total charge can be nonzero.

## Step and energy

Take b at the beginning of each interval and hold it and the edge conductances constant until its end. Let L be the graph Laplacian with weights g in siemens. Use s=1 for backward Euler or s=½ for implicit midpoint. Start with q unchanged across a switch and solve

    (C + s Δt L) v = q + C b
    Δq = −Δt L v
    U_end = b + C⁻¹(q + Δq)

The implementation subtracts the common offset b₀ before the stage solve, uses Cholesky factors and applies equal and opposite transfers explicitly. The stage potential v is the weighted average of the start and end potentials after the drive changes. A disconnected node keeps its charge exactly but its voltage can change through mutual capacitance.

Use F = ½ qᵀ C⁻¹ q + bᵀ q, the charge-dependent part of the energy in joules. A step changing b by Δb satisfies

    ΔF = qᵀΔb − Δt Σ gᵢⱼ(vᵢ−vⱼ)² − (s−½) Δqᵀ C⁻¹ Δq

The last term is algorithmic damping. Only the middle term represents the Joule loss estimate. F excludes energy solely in the applied sources. Opening a conducting path differs from physically deleting a charged component. A different geometry requires new C, new b and a model of charge and energy transfer.

## Interface

Use capacitance.solve(C, q, baseline, dt, drives, conductance, theta) from Python. The baseline gives b before the first step, dt is a vector in seconds, drives has one voltage row per interval and conductance one row in upper triangular order (0,1), (0,2), …, (1,2), … . The result has one row per interval, with end q, end voltage, stage voltage, reduced energy and per-interval work, heat and damping. No initial row is inserted. Repeated requests must pass the last q and drive to continue a history. See capacitance_check.py for examples.

Prefer capacitance.resolved for new experiments. It returns the entire midpoint history, substep durations and indices of the original interval endpoints. For positive row sums rᵢ of C and incident conductance dᵢ, the largest decay rate is at most maxᵢ 2dᵢ/rᵢ. This follows by writing C as a positive diagonal plus a graph Laplacian and bounding (xᵢ−xⱼ)² by 2(xᵢ²+xⱼ²). Each interval is split until its duration times this bound is at most the requested resolution, default 0.1, allowed up to 1. This prevents sign reversal of an individual scalar decay mode through undersampling. Mixed modes can change sign physically. Check accuracy under further refinement. Fixed midpoint at Δt times decay rate 20 produces a spurious factor −0.81818 compared with the positive exact exp(−20). The default subdivision gives 200 steps and 2.027×10⁻⁹ versus 2.061×10⁻⁹.

The binary protocol uses field.HEADER with CAP1, interval count, theta, three zeros, node count, zero. Send row-major C, q, baseline, then each duration, drive and upper-triangular conductance row as binary64 little endian. Replies are (3n+4) such values per step in the order above. Bounds include 16,384 intervals, 1,048,576 input payload words, 524,288 output words and durations between 10⁻¹⁵ and 1 s. Invalid or numerically unresolved packets return status 2 without a partial solution. These are numerical limits.

Run build.py in a private copy, then capacitance_check.py. Tests exercise disconnected groups, gauge shifts, nonzero initial total, relabeling, energy and malformed packets against a separate charge-space formulation. These idealized networks do not grow, predict fields from weather, estimate real channel conductances or describe a discharge path through insulating air.
