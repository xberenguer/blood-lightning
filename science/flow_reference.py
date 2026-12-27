"""Synthetic SI reference. Total charge in C per panel. No growth or project imports."""
import numpy as np
from numpy.linalg import norm, solve, cholesky, eigh

EPS, RADIUS, K = 8.8541878128e-12, 1., 0.01
COULOMB = 1 / (4*np.pi*EPS)
T = EPS * 800**2 / (10*K)


def mesh(shape, h):
    """Split links into panels, sharing the fork vertex exactly."""
    xyz, edges = [[0., 0., 6000.]], []
    def arm(start, length, direction):
        n = round(length/h)
        if n < 1 or n*h != length or h < 4*RADIUS:
            raise ValueError("unsupported mesh")
        origin = np.array(xyz[start])
        for j in range(1, n+1):
            edges.append((start, len(xyz)))
            start = len(xyz)
            xyz.append(origin + (j*h)*np.array(direction))
        return start
    if shape == "straight":
        tip = arm(0, 800, [0, 0, 1])
    elif shape == "fork":
        joint = arm(0, 400, [0, 0, 1])
        tip = arm(joint, 300, [0, 0, 1])
        arm(joint, 300, [.8, 0, .6])
    else:
        raise ValueError(shape)
    return np.array(xyz), np.array(edges), tip


def potential(x, a, b, endpoint=False):
    """V/C at rows x from uniform panels a→b. Ground via mirrored target."""
    delta = b-a
    length = norm(delta, axis=1)
    axis = delta/length[:, None]
    def direct(y):
        v = y[:, None, :]-a
        if endpoint:
            # Alternative using softened distances to the endpoints.
            s = np.hypot(norm(v, axis=2), RADIUS)
            s += np.hypot(norm(y[:, None, :]-b, axis=2), RADIUS)
            return np.log1p(2*length/(s-length))/length
        u = np.sum(v*axis, axis=2)
        d = np.hypot(norm(np.cross(v, axis), axis=2), RADIUS)
        return (np.arcsinh(u/d)-np.arcsinh((u-length)/d))/length
    return COULOMB*(direct(x)-direct(x*[1, 1, -1]))


def network(edges, length, line):
    """Half panels in series via massless vertices, insulating at the leaves."""
    n = len(length)
    if not np.all(np.isfinite(line)) or np.any(np.asarray(line) < 0):
        raise ValueError("non-passive line")
    H = np.zeros((1+edges.max(), n))
    H[edges, np.arange(n)[:, None]] = (2*line/length)[:, None]
    g = H.sum(axis=1, keepdims=True)
    # Unconnected vertices have no defined V. W=0 there only for KCL.
    W = np.divide(H, g, out=np.zeros_like(H), where=g > 0)
    L = np.diag(H.sum(axis=0))-H.T@W
    return H, W, L


def basis(n):
    """Orthonormal Helmert columns spanning the zero-sum subspace."""
    j = np.arange(1, n)
    i = np.arange(n)[:, None]
    return ((i < j).astype(float) - j*(i == j))/np.sqrt(j*(j+1))


def defect(A):
    return norm(A-A.T)/norm(A)


def reciprocal(A):
    if not np.isfinite(A).all() or defect(A) > 1e-12:
        raise ValueError("nonreciprocal midpoint kernel")
    return (A+A.T)/2


def bordered(A, phi):
    """Independent classic [A,-1;1',0] solve, scaled for SI conditioning."""
    n, s = len(A), A[0, 0]
    M = np.ones((n+1, n+1))
    M[:n, :n], M[:n, -1], M[-1, -1] = A/s, -1, 0
    y = solve(M, np.r_[phi[0]-phi, 0.])
    return y[:-1]/s, y[-1]+phi[0]


class Channel:
    def __init__(self, shape, h):
        xyz, e, tip = mesh(shape, h)
        self.e, self.tip = e, tip
        a, b = xyz[e[:, 0]], xyz[e[:, 1]]
        self.a, self.b, self.x = a, b, (a+b)/2
        self.length = norm(b-a, axis=1)
        self.phi = -self.x[:, 2]                     # ambient +1 V/m
        self.raw = potential(self.x, a, b)
        # Fork is explicitly a surrogate. Never pass its raw matrix as P.
        self.P = reciprocal(self.raw if shape == 'straight' else (self.raw+self.raw.T)/2)
        self.H, self.W, self.L = network(e, self.length, K)
        self.probe = xyz[[tip]] + [0, 0, 100]
        self.field_row = potential(self.probe, a, b)[0]
        self.B = B = basis(len(a))
        self.A = A = B.T@self.P@B
        self.C = B@solve(A, B.T)                     # floating capacitance
        self.bias = B.T@(self.phi-self.phi[0])
        self.eq = -B@solve(A, self.bias)
        self.D = B.T@self.L@B
        self.S = S = cholesky(A)
        self.rates, self.U = eigh(S.T@self.D@S)
        if self.rates[0] <= 0:
            raise ValueError("need connected conductor")
        self.tau = 1/self.rates[0]

    def exact(self, t):
        """Modal solution from zero charge for constant line conductivity."""
        F = self.S.T
        coefficients = self.U.T@F@(self.B.T@self.eq)
        return self.B@solve(F, self.U@(-np.expm1(-self.rates*t)*coefficients))

    def stepper(self, dt, scale=1.):
        """Backward Euler on neutral coordinates, for a fixed scalar K multiplier."""
        if not (np.isfinite(dt) and dt > 0 and np.isfinite(scale) and scale >= 0):
            raise ValueError("invalid step")
        d = dt*scale*self.D
        G = solve(np.eye(len(d))+d@self.A, np.column_stack((np.eye(len(d)), -d@self.bias)))
        return lambda y: G[:, :-1]@y+G[:, -1]

    def probe_field(self, q):
        vtip = self.W[self.tip]@(self.phi+self.P@q)
        vprobe = -self.probe[0, 2]+self.field_row@q
        return (vtip-vprobe)/100
