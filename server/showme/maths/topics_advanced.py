"""The branches after a first degree begins to specialise. See topics.py. Every example has a check that works its result out again."""
from __future__ import annotations

import cmath
import itertools
import math
from fractions import Fraction as F

import sympy as sp

from .topics import T

x, y, t, n, k, s, a, w = sp.symbols("x y t n k s a w")
N = sp.Symbol("n", integer=True, positive=True)
U = "university"


def _colourings(c: int, beads: int) -> int:
    """Necklaces, counted one by one."""
    return len({min(tuple(p[(i + r) % beads] for i in range(beads)) for r in range(beads)) for p in itertools.product(range(c), repeat=beads)})


def _logistic(r: float) -> float:
    v = 0.2
    for _ in range(2000):
        v = r * v * (1 - v)
    return v


def _nim(*heaps: int) -> bool:
    """Whether the player to move wins, by trying every move."""
    seen: dict = {}

    def wins(h):
        h = tuple(sorted(h))
        if h not in seen:
            seen[h] = any(not wins(h[:i] + (m,) + h[i + 1:]) for i in range(len(h)) for m in range(h[i]))
        return seen[h]
    return wins(heaps)


def _ramsey6() -> bool:
    """Every two-colouring of the lines between 6 points has a triangle in one colour, and some colouring of 5 points has none."""
    def free(size):
        es = list(itertools.combinations(range(size), 2))
        tri = [[es.index(e) for e in itertools.combinations(c, 2)] for c in itertools.combinations(range(size), 3)]
        return any(not any((m >> p & 1) == (m >> q & 1) == (m >> r & 1) for p, q, r in tri) for m in range(1 << len(es)))
    return free(5) and not free(6)


def _black_scholes() -> float:
    phi = lambda z: 0.5 * (1 + math.erf(z / math.sqrt(2)))
    d1 = 0.5 * 0.2
    return 100 * phi(d1) - 100 * phi(d1 - 0.2)


def _train_neuron() -> float:
    out = 1 / (1 + math.exp(-0))
    return 0 - 1 * (2 * (out - 1) * out * (1 - out) * 1)


def _padic(m: int, p: int) -> int:
    v = 0
    while m % p == 0:
        m, v = m // p, v + 1
    return v


ADVANCED = {
"Analysis": [
    T("real-analysis", "Sequences and completeness", U,
      "Guess the limit L.|Someone gives you ε. Find an N after which every term is within ε of L.|Without a guess: show that the terms get close to each other (Cauchy).|A sequence that only rises and stays under a bound always has a limit.", [r"\forall \varepsilon > 0 \; \exists N: \; n > N \implies |a_n - L| < \varepsilon", r"|a_m - a_n| < \varepsilon \text{ for all } m, n > N \implies \lim a_n \text{ exists in } \mathbb{R}"], [],
      [("Prove that $\\frac{n}{n + 1} \\to 1$.", [("The distance to 1", r"\left|\frac{n}{n + 1} - 1\right| = \frac{1}{n + 1}"), ("It is below ε as soon as", r"n > \frac{1}{\varepsilon}")], r"N = \frac{1}{\varepsilon} \text{ works}", lambda: sp.simplify(1 - N / (N + 1) - 1 / (N + 1)) == 0)], words="cauchy sequence limit real numbers supremum monotone bounded bolzano weierstrass"),
    T("uniform-convergence", "Uniform convergence", U,
      "Fix x and let n grow: that is the pointwise limit.|Now find the largest distance between f_n and the limit, over all x at once.|If that goes to zero, the convergence is uniform.|Then the limit of continuous functions is continuous, and you may integrate term by term.", [r"\sup_x |f_n(x) - f(x)| \to 0", r"|f_n(x)| \le M_n, \; \sum M_n < \infty \implies \sum f_n \text{ converges uniformly}"], [],
      [("Does $x^n$ converge uniformly on [0, 1)?", [("For each x below 1 the powers die out", r"x^n \to 0"), ("But the largest distance stays the same", r"\sup_{0 \le x < 1} x^n = 1")], r"\text{no}", lambda: sp.limit(x**5, x, 1) == 1 and sp.limit(sp.Rational(9, 10)**N, N, sp.oo) == 0)], words="pointwise weierstrass m-test series of functions"),
    T("fourier-transform", "The Fourier transform", U,
      "Multiply the signal by a wave of one frequency and add up: how much of that wave is in it?|Do that for every frequency.|A derivative becomes a multiplication, so differential equations become algebra.|A narrow signal has a wide transform, and the other way round.", [r"\hat{f}(\omega) = \int_{-\infty}^{\infty} f(t) e^{-i\omega t} \, dt", r"f(t) = \frac{1}{2\pi}\int_{-\infty}^{\infty} \hat{f}(\omega) e^{i\omega t} \, d\omega", r"\widehat{f'}(\omega) = i\omega \hat{f}(\omega)".replace(r"\widehat", r"\hat")], [],
      [("Transform the pulse that is 1 from -1 to 1 and 0 elsewhere.", [("Only the pulse counts", r"\int_{-1}^{1} e^{-i\omega t} \, dt"), ("Integrate the exponential", r"\frac{e^{i\omega} - e^{-i\omega}}{i\omega}")], r"\frac{2\sin\omega}{\omega}", lambda: abs(complex(sp.integrate(sp.exp(-2 * sp.I * t), (t, -1, 1))) - math.sin(2)) < 1e-12)], words="signal frequency spectrum convolution"),
    T("distributions", "Distributions and the delta function", U,
      "Don't ask for the value at a point. Ask what comes out when you integrate against a smooth function.|The delta picks out the value at zero.|Move a derivative on to the smooth function, with a minus sign.|So even a jump has a derivative.", [r"\int \delta(x - a)\varphi(x) \, dx = \varphi(a)", r"\int f' \varphi = -\int f \varphi'"], [],
      [("What is the derivative of the step $H$, which is 0 before zero and 1 after?", [("Move the derivative over", r"-\int_0^{\infty} \varphi'(x) \, dx"), ("Integrate: far away φ is zero", r"-(0 - \varphi(0)) = \varphi(0)")], r"H' = \delta", lambda: -sp.integrate(sp.diff(sp.exp(-x**2), x), (x, 0, sp.oo)) == 1)], words="dirac delta heaviside step weak derivative generalised function"),
    T("spectral-theory", "Spectral theory", U,
      "An operator on functions can have eigenvalues, as a matrix does.|Solve the equation with its boundary conditions: only some values are allowed.|When the operator is symmetric, eigenvalues are real and eigenfunctions are at right angles.|Then every function is a sum of eigenfunctions.", [r"Au = \lambda u", r"\langle Au, v \rangle = \langle u, Av \rangle \implies \lambda \in \mathbb{R}", r"f = \sum \langle f, u_n \rangle u_n"], [],
      [("Find the eigenvalues of $-u''$ on [0, π] with $u = 0$ at both ends.", [("Waves solve the equation", r"u = \sin(\sqrt{\lambda}\,x)"), ("The right-hand end has to be zero", r"\sin(\sqrt{\lambda}\,\pi) = 0")], r"\lambda = 1, 4, 9, 16, \dots", lambda: all(sp.simplify(-sp.diff(sp.sin(m * x), x, 2) - m * m * sp.sin(m * x)) == 0 and sp.sin(m * sp.pi) == 0 for m in (1, 2, 3, 4)))], words="operator eigenfunction self-adjoint sturm liouville quantum"),
    T("calculus-of-variations", "Calculus of variations", U,
      "The unknown is a whole curve, not a number.|Write the quantity to be smallest as an integral over the curve.|Nudge the curve a little: at the best one, nothing changes to first order.|That gives the Euler-Lagrange equation. Solve it.", [r"J[y] = \int_a^b L(x, y, y') \, dx", r"\frac{\partial L}{\partial y} - \frac{d}{dx}\frac{\partial L}{\partial y'} = 0"], [],
      [("Which curve between two points is the shortest?", [("The length", r"L = \sqrt{1 + y'^2}"), ("L has no y in it, so", r"\frac{y'}{\sqrt{1 + y'^2}} = \text{constant}"), ("Then the slope is constant", r"y' = m")], r"y = mx + c", lambda: sp.simplify(sp.diff(sp.diff(sp.sqrt(1 + s**2), s).subs(s, sp.diff(3 * x + 1, x)), x)) == 0)], words="euler lagrange functional brachistochrone geodesic shortest"),
    T("gamma-function", "The gamma function and special functions", U,
      "Factorials are only for whole numbers. This integral agrees with them, and works in between.|Integrate by parts to step down by one.|Many hard integrals turn into gammas by a substitution.", [r"\Gamma(s) = \int_0^{\infty} x^{s-1} e^{-x} \, dx", r"\Gamma(s + 1) = s\,\Gamma(s), \quad \Gamma(n + 1) = n!", r"\Gamma\left(\frac{1}{2}\right) = \sqrt{\pi}"], [],
      [("What is $\\left(\\frac{1}{2}\\right)!$, meaning $\\Gamma(\\frac{3}{2})$?", [("Step down by one", r"\Gamma\left(\frac{3}{2}\right) = \frac{1}{2}\Gamma\left(\frac{1}{2}\right)"), ("Put in the known value", r"\frac{1}{2}\sqrt{\pi}")], r"\frac{\sqrt{\pi}}{2}", lambda: sp.gamma(sp.Rational(3, 2)) == sp.sqrt(sp.pi) / 2)], words="factorial beta bessel special functions euler integral"),
    T("asymptotics", "Asymptotics and big O", U,
      "Keep the term that grows fastest, and drop the rest.|Equivalent means the ratio goes to 1.|Big O gives a bound, up to a constant.|From slow to fast: logarithms, powers, exponentials, factorials.", [r"f \sim g \iff \frac{f}{g} \to 1", r"f = O(g) \iff |f| \le C|g|", r"n! \sim \sqrt{2\pi n}\left(\frac{n}{e}\right)^n"], [],
      [("How fast does $1 + 2 + \\dots + n$ grow?", [("The exact sum", r"\frac{n^2}{2} + \frac{n}{2}"), ("For large n the second part doesn't matter", r"\frac{n}{2} : \frac{n^2}{2} = \frac{1}{n} \to 0")], r"\sim \frac{n^2}{2}", lambda: sp.limit(N * (N + 1) / 2 / (N**2 / 2), N, sp.oo) == 1)], words="big o notation stirling growth rate order algorithm running time"),
],
"Number theory": [
    T("prime-distribution", "How primes are spread, and the zeta function", U,
      "There is no last prime: multiply any list of them, add 1, and a new one divides it.|Near x, about one number in ln x is prime.|Euler: the sum over all whole numbers is a product over the primes.|Where the zeta function is zero decides how even the spread is.", [r"\pi(x) \sim \frac{x}{\ln x}", r"\zeta(s) = \sum_{n=1}^{\infty} \frac{1}{n^s} = \prod_p \frac{1}{1 - p^{-s}}", r"\zeta(s) = 0 \implies \text{Re}\, s = \frac{1}{2} \text{ (Riemann, unproved; other than at } s = -2, -4, \dots)"], [],
      [("About how many primes are there below 1000? Compare with the true number.", [("Put 1000 in", r"\frac{1000}{\ln 1000} \approx 145"), ("Counted one by one", r"\pi(1000) = 168")], r"145 \text{ against } 168", lambda: sp.primepi(1000) == 168 and round(1000 / math.log(1000)) == 145)], words="prime number theorem riemann hypothesis zeta analytic number theory euler product infinitely many primes"),
    T("quadratic-residues", "Quadratic residues and reciprocity", U,
      "Is a a square modulo p? Raise it to half of p - 1: 1 means yes, -1 means no.|For two odd primes, whether p is a square modulo q tells you whether q is one modulo p.|They agree, unless both leave 3 on dividing by 4.|Swap and reduce until the numbers are small.", [r"\left(\frac{a}{p}\right) \equiv a^{(p-1)/2} \pmod p".replace(r"\pmod p", r"\quad (\text{mod } p)"), r"\left(\frac{p}{q}\right)\left(\frac{q}{p}\right) = (-1)^{\frac{p-1}{2} \cdot \frac{q-1}{2}}"], [],
      [("Is 5 a square modulo 11?", [("5 leaves 1 on dividing by 4, so swap freely", r"\left(\frac{5}{11}\right) = \left(\frac{11}{5}\right)"), ("Reduce", r"11 \equiv 1 \quad (\text{mod } 5)"), ("1 is a square", r"\left(\frac{1}{5}\right) = 1")], r"\text{yes: } 4^2 = 16 \equiv 5", lambda: 4 * 4 % 11 == 5 and pow(5, 5, 11) == 1)], words="legendre symbol squares modulo prime gauss"),
    T("continued-fractions", "Continued fractions", U,
      "Take off the whole part, turn the rest upside down, and repeat.|A fraction stops. A square root repeats. Others do neither.|Cutting it off gives the best fraction for its size.", [r"x = a_0 + \frac{1}{a_1 + \frac{1}{a_2 + \dots}}", r"\left|x - \frac{p}{q}\right| < \frac{1}{q^2}"], [],
      [("Find good fractions for $\\sqrt{2}$.", [("Whole part 1; turn the rest over", r"\frac{1}{\sqrt{2} - 1} = \sqrt{2} + 1"), ("So 2 comes back for ever", r"\sqrt{2} = 1 + \frac{1}{2 + \frac{1}{2 + \dots}}"), ("Cut it off after each 2", r"\frac{3}{2}, \frac{7}{5}, \frac{17}{12}, \frac{41}{29}")], r"\frac{41}{29} \approx 1.4138", lambda: [str(c) for c in itertools.islice(sp.continued_fraction_convergents([1, [2]]), 5)][1:] == ["3/2", "7/5", "17/12", "41/29"])], words="convergents best approximation irrational pell"),
    T("algebraic-numbers", "Algebraic numbers", U,
      "A number is algebraic if a polynomial with whole coefficients is zero at it.|Add such numbers to the fractions and you get a field; its degree is the degree of the smallest polynomial.|The norm turns a number into an ordinary one and keeps products.|In some of these fields, factorising into primes has more than one answer. Ideals repair that.", [r"\mathbb{Q}(\sqrt{d}) = \{a + b\sqrt{d}\}", r"N(a + b\sqrt{d}) = a^2 - db^2, \quad N(\alpha\beta) = N(\alpha)N(\beta)"], [],
      [("Show two factorisations of 6 using $\\sqrt{-5}$.", [("The usual one", r"6 = 2 \cdot 3"), ("And another", r"(1 + \sqrt{-5})(1 - \sqrt{-5}) = 1 + 5"), ("The norms are 4, 9 and 6, 6, and none of norm 2 or 3 exists", r"a^2 + 5b^2 \ne 2, 3")], r"6 = 2 \cdot 3 = (1 + \sqrt{-5})(1 - \sqrt{-5})", lambda: sp.expand((1 + sp.sqrt(-5)) * (1 - sp.sqrt(-5))) == 6 and not {2, 3} & {p * p + 5 * q * q for p in range(3) for q in range(3)})], words="algebraic number theory field norm ideal unique factorisation transcendental integers"),
    T("elliptic-curves", "Elliptic curves", U,
      "Take the points on a cubic curve, with one more at infinity.|To add two points, draw the line through them, take the third point it meets, and reflect it.|To double a point, use the tangent.|This adding makes a group, over fractions and over remainders.", [r"y^2 = x^3 + ax + b", r"m = \frac{y_2 - y_1}{x_2 - x_1} \text{ or } \frac{3x_1^2 + a}{2y_1}", r"x_3 = m^2 - x_1 - x_2, \quad y_3 = m(x_1 - x_3) - y_1"], [],
      [("Double the point (3, 5) on $y^2 = x^3 - 2$.", [("The slope of the tangent", r"m = \frac{3 \cdot 9}{2 \cdot 5} = \frac{27}{10}"), ("The new x", r"x_3 = \frac{729}{100} - 6 = \frac{129}{100}"), ("The new y", r"y_3 = \frac{27}{10}\left(3 - \frac{129}{100}\right) - 5 = -\frac{383}{1000}")], r"\left(\frac{129}{100}, -\frac{383}{1000}\right)", lambda: F(383, 1000)**2 == F(129, 100)**3 - 2 and F(27, 10) * (3 - F(129, 100)) - 5 == F(-383, 1000))], words="cubic group law fermat wiles rational points"),
    T("p-adic", "p-adic numbers", U,
      "Choose a prime p. Call a number small if a high power of p divides it.|With that distance, the powers of p go to zero.|Write numbers in base p, but let the digits run on to the left.|To solve an equation there, solve it modulo p and improve it one digit at a time.", [r"|x|_p = p^{-v}, \quad p^v \text{ divides } x \text{ exactly}", r"|x + y|_p \le \max(|x|_p, |y|_p)", r"1 + p + p^2 + \dots = \frac{1}{1 - p}"], [],
      [("How big is 48 for the prime 2, and for the prime 3?", [("Factorise", r"48 = 2^4 \cdot 3")], r"|48|_2 = \frac{1}{16}, \quad |48|_3 = \frac{1}{3}", lambda: (_padic(48, 2), _padic(48, 3)) == (4, 1))], words="padic hensel valuation"),
    T("cryptography", "Cryptography: RSA", U,
      "Choose two large primes. Their product n is public, the primes are secret.|Choose e, and find d with ed = 1 modulo (p - 1)(q - 1).|Anyone can lock a message by raising it to e.|Only you can open it, by raising to d.", [r"c \equiv m^e, \quad m \equiv c^d \quad (\text{mod } n)", r"ed \equiv 1 \quad (\text{mod } (p - 1)(q - 1))"], [],
      [("Use p = 3, q = 11 and e = 3 to send m = 4.", [("The public n, and the secret count", r"n = 33, \quad (p - 1)(q - 1) = 20"), ("Find d", r"3 \cdot 7 = 21 \equiv 1, \quad d = 7"), ("Lock it", r"4^3 = 64 \equiv 31"), ("Open it", r"31^7 \equiv 4")], r"c = 31, \quad m = 4", lambda: pow(4, 3, 33) == 31 and pow(31, 7, 33) == 4 and 3 * 7 % 20 == 1)], words="rsa encryption public key secret code diffie hellman"),
],
"Higher algebra": [
    T("group-actions", "Group actions and counting with symmetry", U,
      "Let the group move things about.|The orbit of a thing is where it can go. Its stabiliser is what leaves it alone.|Orbit times stabiliser is the size of the group.|To count things that look different, average the number that each symmetry leaves alone.", [r"|G| = |\text{orbit}| \cdot |\text{stabiliser}|", r"\text{number of orbits} = \frac{1}{|G|}\sum_{g \in G} |X^g| \text{ (Burnside)}"], [],
      [("How many necklaces of 4 beads in 2 colours are there, if turning doesn't count?", [("What each turn leaves alone: none, a quarter, a half, three quarters", r"2^4,\; 2,\; 2^2,\; 2"), ("Take the average", r"\frac{16 + 2 + 4 + 2}{4}")], "6", lambda: _colourings(2, 4) == 6 == (16 + 2 + 4 + 2) // 4)], words="burnside orbit stabiliser symmetry necklace polya sylow"),
    T("galois-theory", "Galois theory", U,
      "Take a polynomial and the field its roots make.|The Galois group is every way of swapping the roots that keeps all equations between them true.|Subgroups match the fields in between, upside down.|The roots can be written with root signs exactly when the group can be taken apart into commuting steps.", [r"|\text{Gal}(L/K)| = [L : K]", r"\text{solvable by radicals} \iff \text{Gal is solvable}", r"S_5 \text{ is not solvable: no formula for degree 5}"], [],
      [("What is the Galois group of $x^2 - 2$ over the fractions?", [("The roots", r"\sqrt{2}, \; -\sqrt{2}"), ("Leave them, or swap them", r"a + b\sqrt{2} \mapsto a - b\sqrt{2}")], r"\text{two elements: } \mathbb{Z}/2\mathbb{Z}", lambda: sp.expand((1 - sp.sqrt(2)) * (3 - 2 * sp.sqrt(2))) == sp.expand((1 + sp.sqrt(2)) * (3 + 2 * sp.sqrt(2))).subs(sp.sqrt(2), -sp.sqrt(2)))], words="galois field extension quintic radicals solvable group"),
    T("modules", "Modules and exact sequences", U,
      "A module is a vector space whose numbers come from a ring, so you can't always divide.|Over the whole numbers, modules are just the commuting groups.|Exact means: what comes in is exactly what goes to zero next.|Finite ones over the whole numbers are sums of cyclic pieces.", [r"0 \to A \to B \to C \to 0 \text{ exact} \implies C \cong B/A", r"M \cong \mathbb{Z}^r \oplus \mathbb{Z}/d_1 \oplus \dots \oplus \mathbb{Z}/d_k, \quad d_1 \mid d_2 \mid \dots"], [],
      [("How many commuting groups of size 8 are there?", [("Split 3, the power of 2, in every way", r"3 = 2 + 1 = 1 + 1 + 1"), ("Each split is one group", r"\mathbb{Z}/8, \quad \mathbb{Z}/4 \oplus \mathbb{Z}/2, \quad \mathbb{Z}/2 \oplus \mathbb{Z}/2 \oplus \mathbb{Z}/2")], "3", lambda: len(list(sp.utilities.iterables.partitions(3))) == 3)], words="abelian groups homological algebra tensor product structure theorem ring"),
    T("representation-theory", "Representation theory", U,
      "Turn each group element into a matrix, so that products match.|Look for directions that the whole group keeps: split until nothing splits further.|The trace of each matrix is its character. It says everything.|The squares of the sizes of the pieces add up to the size of the group.", [r"\rho(gh) = \rho(g)\rho(h)", r"\sum_i d_i^2 = |G|", r"\langle \chi_i, \chi_j \rangle = \frac{1}{|G|}\sum_g \chi_i(g)\bar{\chi_j(g)} = \delta_{ij}"], [],
      [("The group of the triangle has 6 elements and 3 pieces. How big are they?", [("Three squares that add up to 6", r"d_1^2 + d_2^2 + d_3^2 = 6"), ("There is only one way", r"1 + 1 + 4 = 6")], r"1, 1, 2", lambda: [c for c in itertools.combinations_with_replacement(range(1, 3), 3) if sum(v * v for v in c) == 6] == [(1, 1, 2)])], words="character irreducible linear representation matrix group"),
    T("lie-groups", "Lie groups and Lie algebras", U,
      "A Lie group is a group that is also smooth, such as all rotations.|Look at tiny moves near the identity: they make a vector space, the Lie algebra.|The exponential turns a tiny move into a whole one.|How far two moves fail to commute is their bracket.", [r"e^{X} = I + X + \frac{X^2}{2!} + \dots", r"[X, Y] = XY - YX", r"\det e^X = e^{\text{tr} X}"], [],
      [("Which moves does $J = \\begin{pmatrix} 0 & -1 \\\\ 1 & 0 \\end{pmatrix}$ make?", [("Its square is minus the identity", r"J^2 = -I"), ("So the series splits into cosine and sine", r"e^{\theta J} = \cos\theta \, I + \sin\theta \, J")], r"e^{\theta J} = \begin{pmatrix} \cos\theta & -\sin\theta \\ \sin\theta & \cos\theta \end{pmatrix}", lambda: sp.simplify(sp.Matrix([[0, -t], [t, 0]]).exp() - sp.Matrix([[sp.cos(t), -sp.sin(t)], [sp.sin(t), sp.cos(t)]])).applyfunc(lambda v: sp.simplify(v.rewrite(sp.cos))) == sp.zeros(2))], words="rotation continuous symmetry bracket exponential matrix"),
    T("algebraic-geometry", "Algebraic geometry", U,
      "A shape is where some polynomials are all zero.|Its functions are polynomials, where two count as the same if they agree on the shape.|So questions about shapes become questions about ideals, and back.|Count meetings with complex numbers, multiplicity and infinity: then the number is always the same.", [r"V(I) = \{x : f(x) = 0 \text{ for all } f \in I\}", r"I(V(J)) = \sqrt{J}", r"|C \cap D| = \deg C \cdot \deg D \text{ (Bézout)}"], [],
      [("How often do the circle $x^2 + y^2 = 1$ and the parabola $y = x^2$ meet?", [("Put one into the other", r"y + y^2 = 1"), ("Two values of y, and two x for each", r"y = \frac{-1 \pm \sqrt{5}}{2}, \quad x = \pm\sqrt{y}")], r"4 = 2 \cdot 2 \text{ times, 2 of them real}", lambda: len(sp.solve([x**2 + y**2 - 1, y - x**2], [x, y])) == 4)], words="variety ideal polynomial bezout nullstellensatz scheme curve"),
],
"Geometry and topology": [
    T("non-euclidean-geometry", "Non-Euclidean geometry", U,
      "Keep Euclid's rules but change the one about parallels.|On a sphere, lines are great circles and always meet. A triangle has more than 180 degrees.|In the hyperbolic plane many parallels go through one point. A triangle has less than 180 degrees.|The difference from 180 gives the area.", [r"\alpha + \beta + \gamma - \pi = \frac{A}{R^2} \text{ (sphere)}", r"\pi - (\alpha + \beta + \gamma) = A \text{ (hyperbolic, curvature } -1)"], [],
      [("A triangle on a sphere has three right angles. What part of the sphere is it?", [("How much is there above π?", r"\frac{3\pi}{2} - \pi = \frac{\pi}{2}"), ("Divide by the whole sphere", r"\frac{\pi R^2 / 2}{4\pi R^2}")], r"\frac{1}{8}", lambda: sp.Rational(1, 2) / 4 == sp.Rational(1, 8))], words="spherical hyperbolic parallel postulate curved space sphere triangle"),
    T("manifolds", "Manifolds and differential forms", U,
      "A manifold looks flat when you stand close enough, as the Earth does.|Cover it with maps. Where two maps overlap, changing between them must be smooth.|Forms are what you integrate over it. The d of a form is its derivative.|Doing d twice gives zero, and one formula holds every theorem of its kind.", [r"d(d\omega) = 0", r"\int_M d\omega = \int_{\partial M} \omega \text{ (Stokes)}"], [],
      [("Find $d\\omega$ for $\\omega = x \\, dy - y \\, dx$, and what its integral round a curve means.", [("Take d of each part", r"d\omega = dx \wedge dy - dy \wedge dx"), ("Swapping changes the sign", r"= 2 \, dx \wedge dy")], r"\oint x \, dy - y \, dx = 2 \cdot \text{area}", lambda: sp.integrate(sp.cos(t) * sp.diff(sp.sin(t), t) - sp.sin(t) * sp.diff(sp.cos(t), t), (t, 0, 2 * sp.pi)) == 2 * sp.pi)], words="chart atlas differential geometry tangent form exterior derivative"),
    T("tensors", "Tensors and curved space", U,
      "A tensor is a machine: put vectors in, get a number out, linear in each.|The metric is the first one: it measures lengths and angles.|An index that appears up and down is added over.|From the metric come the straightest paths, and the curvature.", [r"ds^2 = g_{ij} \, dx^i dx^j", r"\Gamma^k_{ij} = \frac{1}{2}g^{kl}\left(\partial_i g_{jl} + \partial_j g_{il} - \partial_l g_{ij}\right)", r"R_{ij} - \frac{1}{2}R g_{ij} = \frac{8\pi G}{c^4}T_{ij} \text{ (Einstein)}"], [],
      [("What is the metric of the plane in polar coordinates?", [("Write x and y", r"x = r\cos\theta, \quad y = r\sin\theta"), ("Take small changes, square and add", r"dx^2 + dy^2")], r"ds^2 = dr^2 + r^2 \, d\theta^2", lambda: (lambda r, q: sp.simplify(sp.Matrix([r * sp.cos(q), r * sp.sin(q)]).jacobian([r, q]).T * sp.Matrix([r * sp.cos(q), r * sp.sin(q)]).jacobian([r, q])) == sp.diag(1, r**2))(*sp.symbols("r theta")))], words="metric riemannian curvature relativity christoffel einstein index notation"),
    T("fundamental-group", "Loops and the fundamental group", U,
      "Walk along loops that start and end at one point.|Two loops are the same if one can be slid into the other without leaving the space.|One loop after another is their product: that makes a group.|If the group isn't trivial, there is a hole.", [r"\pi_1(\text{circle}) = \mathbb{Z}", r"\pi_1(\text{sphere}) = 0, \quad \pi_1(\text{torus}) = \mathbb{Z} \times \mathbb{Z}"], [],
      [("How often does $e^{3it}$, for t from 0 to 2π, go round zero?", [("Count the turns with an integral", r"\frac{1}{2\pi i}\oint \frac{dz}{z}"), ("Put the path in", r"\frac{1}{2\pi i}\int_0^{2\pi} 3i \, dt")], "3", lambda: sp.integrate(3 * sp.I, (t, 0, 2 * sp.pi)) / (2 * sp.pi * sp.I) == 3)], words="homotopy algebraic topology winding number loop hole covering space"),
    T("homology", "Euler characteristic and homology", U,
      "Cut the shape into corners, edges and faces.|Corners minus edges plus faces doesn't depend on how you cut.|A closed loop that isn't the edge of anything goes round a hole.|Homology counts such loops in every dimension.", [r"\chi = V - E + F", r"\chi = 2 - 2g \text{ (closed surface with } g \text{ holes)}", r"H_n = \ker\partial_n / \text{im}\,\partial_{n+1}"], [],
      [("Why is no football made of hexagons only?", [("With F hexagons, three at each corner", r"E = \frac{6F}{2} = 3F, \quad V = \frac{6F}{3} = 2F"), ("Then the sum is", r"V - E + F = 2F - 3F + F = 0"), ("But a sphere needs", r"\chi = 2")], r"0 \ne 2 \text{: it takes 12 pentagons}", lambda: all((5 * 12 + 6 * h) // 3 - (5 * 12 + 6 * h) // 2 + 12 + h == 2 for h in range(0, 40, 2)))], words="algebraic topology euler polyhedron formula genus betti torus surface"),
    T("knot-theory", "Knot theory", U,
      "A knot is a closed loop in space. Draw it with its crossings.|Two drawings show the same knot if the three Reidemeister moves lead from one to the other.|To show that two differ, find something the moves never change.|The simplest: can each arc have one of three colours, so that every crossing has all alike or all different?", [r"\Delta_{\text{trefoil}}(t) = t - 1 + t^{-1}", r"\Delta(1) = 1, \quad |\Delta(-1)| = \text{determinant}"], [],
      [("Is the trefoil really knotted?", [("Give its three arcs three colours: every crossing sees all three", r"\text{red, blue, green}"), ("The plain loop has one arc, so only one colour", r"\text{red}")], r"\text{yes: it can be coloured, the loop can't}", lambda: sum((p + q + r) % 3 == 0 for p in range(3) for q in range(3) for r in range(3)) == 9)], words="knot trefoil reidemeister alexander polynomial crossing invariant colouring"),
    T("fractals", "Fractals and dimension", U,
      "Repeat one rule for ever, each time smaller.|Ask: made 3 times as big, how many copies do you get?|The dimension is the power that says so. It need not be whole.|The Mandelbrot set: the numbers c for which z² + c, repeated, stays small.", [r"N = r^D \implies D = \frac{\ln N}{\ln r}", r"z_{n+1} = z_n^2 + c, \quad z_0 = 0"], [],
      [("What is the dimension of the Koch curve?", [("Made 3 times as big, it is 4 copies of itself", r"4 = 3^D"), ("Take logarithms", r"D = \frac{\ln 4}{\ln 3}")], r"\approx 1.26", lambda: round(math.log(4) / math.log(3), 2) == 1.26)], words="koch cantor mandelbrot julia self-similar hausdorff dimension"),
],
"Foundations": [
    T("infinite-sizes", "Sizes of infinity, ordinals and the axioms", U,
      "Two sets are the same size if you can pair them off.|Whole numbers and fractions pair off. The reals don't.|The set of all subsets is always bigger than the set, so there is no biggest infinity.|The axioms ZFC say which sets exist. They leave some questions open.", [r"|\mathbb{N}| = |\mathbb{Q}| = \aleph_0 < 2^{\aleph_0} = |\mathbb{R}|", r"|A| < |P(A)|", r"1 + \omega = \omega \ne \omega + 1"], [],
      [("Show that the reals between 0 and 1 can't be listed.", [("Suppose there is a list. Go down its diagonal", r"d_1, d_2, d_3, \dots"), ("Change every digit on it: 5, or 6 where it was 5", r"e_n \ne d_n"), ("The new number differs from the n-th in digit n", r"0.e_1e_2e_3\dots")], r"\text{it isn't in the list}", lambda: all((6 if d == 5 else 5) != d for d in range(10)))], words="cantor cardinal ordinal diagonal axioms zfc choice continuum hypothesis set theory countable"),
    T("incompleteness", "Gödel's incompleteness theorems", U,
      "Give every formula a number, so arithmetic can talk about formulas.|Build a sentence that says: I can't be proved.|If it could be proved, the system would prove something false. So it can't, and it is true.|Nor can such a system prove that it is free of contradictions.", [r"G \iff \text{“}G \text{ has no proof”}", r"T \text{ consistent} \implies T \text{ proves neither } G \text{ nor Con}(T)"], [],
      [("Give the formula with symbols 1, 5, 2 a number, and read it back.", [("Use the symbols as powers of the primes", r"2^1 \cdot 3^5 \cdot 5^2 = 12150"), ("Factorise to get them back", r"12150 = 2^1 \cdot 3^5 \cdot 5^2")], r"12150 \leftrightarrow (1, 5, 2)".replace(r"\leftrightarrow", r"\iff"), lambda: sp.factorint(12150) == {2: 1, 3: 5, 5: 2})], words="godel incompleteness proof theory consistency arithmetic unprovable logic"),
    T("computability", "Computability and the halting problem", U,
      "A Turing machine is a tape, a head and a table of rules. It can do what any computer can.|Suppose a program could tell whether any program stops.|Build one that asks it about itself and does the opposite.|That can't be, so there is no such program.", [r"D(P) \text{ stops} \iff P(P) \text{ doesn't stop}", r"D(D) \text{ stops} \iff D(D) \text{ doesn't stop}"], [],
      [("Does this stop for 6: halve when even, else times 3 plus 1, until 1?", [("Follow it", r"6 \to 3 \to 10 \to 5 \to 16 \to 8 \to 4 \to 2 \to 1")], r"\text{yes, after 8 steps; for every number, nobody knows}", lambda: (lambda v: [v := v // 2 if v % 2 == 0 else 3 * v + 1 for _ in range(8)][-1])(6) == 1)], words="turing machine halting undecidable algorithm collatz church"),
    T("complexity", "Complexity: P and NP", U,
      "Count the steps, as the problem grows.|P: the answer can be found in a number of steps that is a power of the size.|NP: an answer can be checked that fast.|If any one of the hardest NP problems were in P, all would be. Nobody knows.", [r"P \subseteq NP", r"P = NP \; ?"], [],
      [("A computer does a million million steps a second. How long do $n^2$ and $2^n$ steps take for n = 100?", [("The square", r"100^2 = 10^4 \text{ steps: no time at all}"), ("The power of 2", r"2^{100} \approx 1.27 \cdot 10^{30} \text{ steps}"), ("Divide by the speed", r"\approx 1.27 \cdot 10^{18} \text{ seconds}")], r"\text{about 40 billion years}", lambda: 39e9 < 2**100 / 1e12 / 3.156e7 < 41e9)], words="p np complete polynomial time travelling salesman satisfiability algorithm hard"),
    T("boolean-algebra", "Boolean algebra and lattices", U,
      "There are two values, 0 and 1, with and, or and not.|Every rule has a twin: swap and with or, 0 with 1.|Simplify with the laws, as in ordinary algebra, and check with a table.|Any set with a largest thing below and a smallest thing above every pair is a lattice.", [r"\neg(a \wedge b) = \neg a \vee \neg b", r"a \vee (a \wedge b) = a", r"a \vee (b \wedge c) = (a \vee b) \wedge (a \vee c)"], [],
      [("Simplify $(a \\wedge b) \\vee (a \\wedge \\neg b)$.", [("Take a out", r"a \wedge (b \vee \neg b)"), ("One of b and not b is true", r"a \wedge 1")], "a", lambda: all(((p and q) or (p and not q)) == p for p in (False, True) for q in (False, True)))], words="circuit gate de morgan and or not lattice order logic"),
],
"Discrete maths": [
    T("generating-functions", "Generating functions", U,
      "Hang the numbers of a sequence on the powers of x.|Multiplying two of them combines the choices.|A rule for the sequence becomes an equation for the function.|Solve it, and read the coefficients off.", [r"A(x) = \sum_{n=0}^{\infty} a_n x^n", r"\frac{1}{1 - x} = 1 + x + x^2 + \dots", r"\sum F_n x^n = \frac{x}{1 - x - x^2} \text{ (Fibonacci)}"], [],
      [("In how many ways can 10 be made from 1s, 2s and 5s?", [("One factor for each coin", r"\frac{1}{(1 - x)(1 - x^2)(1 - x^5)}"), ("Number of 5s: 0, 1 or 2. Then count the 2s", r"6 + 3 + 1")], "10", lambda: sp.series(1 / ((1 - x) * (1 - x**2) * (1 - x**5)), x, 0, 11).removeO().coeff(x, 10) == 10)], words="combinatorics fibonacci partitions coefficient power series counting coins"),
    T("ramsey-theory", "Ramsey theory", U,
      "However you colour, some order can't be avoided once there are enough things.|Pick one point. By the pigeonhole, many of its lines share a colour.|Look at the points at their ends.|The exact numbers are known only for small cases.", [r"R(3, 3) = 6, \quad R(4, 4) = 18", r"R(s, t) \le R(s - 1, t) + R(s, t - 1)"], [],
      [("Six people meet. Show that three all know each other, or three are all strangers.", [("One person has 5 others, so 3 of one kind, say known", r"\left\lceil \frac{5}{2} \right\rceil = 3"), ("If two of those 3 know each other, that makes three who do", r"\text{done}"), ("If none do, those 3 are all strangers", r"\text{done}")], r"R(3, 3) \le 6", _ramsey6)], words="party problem colouring extremal combinatorics friends strangers"),
    T("coding-theory", "Error-correcting codes", U,
      "Add extra digits, so that allowed words lie far apart.|The distance of two words is the number of places where they differ.|With distance d you can correct any error in fewer than d/2 places.|Read what comes in as the nearest allowed word.", [r"t = \left\lfloor \frac{d - 1}{2} \right\rfloor", r"\sum_{i=0}^{t}\binom{n}{i} \le 2^{n-k}"], [],
      [("Hamming's code has words of length 7 for 4 digits, at distance 3. Does it waste any room?", [("It corrects one error", r"t = \left\lfloor \frac{3 - 1}{2} \right\rfloor = 1"), ("Each word needs itself and 7 neighbours", r"1 + 7 = 8"), ("And there are", r"\frac{2^7}{2^4} = 8")], r"8 = 8 \text{: none}", lambda: 1 + 7 == 2**(7 - 4))], words="hamming distance error correction parity code"),
    T("combinatorial-games", "Games: Nim and Nash", U,
      "Start from the end. A place is lost if every move from it leads to a won one.|Nim: write the heaps in binary and add without carrying. Zero is lost for whoever has to move.|When both choose at once, look for a pair where neither gains by changing alone.|If there is none, mix the choices by chance: then there always is one.", [r"a \oplus b \oplus c = 0 \iff \text{the player to move loses}", r"u_i(s^*) \ge u_i(s_i, s^*_{-i}) \text{ for every player } i \text{ (Nash)}"], [],
      [("Nim with heaps of 3, 5 and 6. Does the player to move win?", [("Write them in binary", r"011, \; 101, \; 110"), ("Add each column without carrying", r"000")], r"\text{no: every move loses}", lambda: 3 ^ 5 ^ 6 == 0 and not _nim(3, 5, 6) and _nim(3, 5, 5))], words="game theory nim nash equilibrium prisoner dilemma strategy sprague grundy"),
],
"Statistics and probability": [
    T("continuous-distributions", "Continuous random variables", "college",
      "One exact value has probability zero. Ask about ranges.|The probability is the area under the density.|The whole area is 1: use that to find a missing constant.|For the mean, multiply by x and integrate.", [r"P(a < X < b) = \int_a^b f(x) \, dx, \quad \int_{-\infty}^{\infty} f(x) \, dx = 1", r"E(X) = \int x f(x) \, dx", r"f(x) = \lambda e^{-\lambda x} \text{ (waiting time), } E(X) = \frac{1}{\lambda}"], [],
      [("$f(x) = kx$ from 0 to 2. Find k and the mean.", [("The area is 1", r"\int_0^2 kx \, dx = 2k = 1"), ("So k is a half. The mean", r"\int_0^2 \frac{x^2}{2} \, dx")], r"k = \frac{1}{2}, \quad E(X) = \frac{4}{3}", lambda: sp.integrate(x / 2, (x, 0, 2)) == 1 and sp.integrate(x**2 / 2, (x, 0, 2)) == sp.Rational(4, 3))], words="density pdf cdf uniform exponential distribution continuous"),
    T("central-limit-theorem", "Law of large numbers and central limit theorem", U,
      "The average of many tries settles on the expected value.|How far off it still is shrinks like one over the square root of n.|Whatever the distribution, the sum of many looks normal.|So to halve the error, take four times as many.", [r"\bar{X}_n \to \mu", r"\frac{\bar{X}_n - \mu}{\sigma/\sqrt{n}} \to N(0, 1)"], [],
      [("Throw a fair coin 100 times. How likely are more than 60 heads, roughly?", [("Mean and spread", r"\mu = 50, \quad \sigma = \sqrt{100 \cdot \frac{1}{2} \cdot \frac{1}{2}} = 5"), ("60 and a half is this many spreads away", r"\frac{60.5 - 50}{5} = 2.1")], r"\approx 1.8\%", lambda: abs(0.5 * math.erfc(2.1 / math.sqrt(2)) - 0.018) < 0.0005 and abs(sum(math.comb(100, i) for i in range(61, 101)) / 2**100 - 0.018) < 0.0005)], words="clt law of large numbers sampling mean normal approximation standard error"),
    T("maximum-likelihood", "Estimators and maximum likelihood", U,
      "Write how probable your data are, as a function of the unknown.|Take the logarithm: products become sums.|Differentiate, set to zero, solve.|Ask of any estimate: right on average, and how much does it scatter?", [r"L(\theta) = \prod f(x_i \mid \theta)", r"\frac{d}{d\theta}\ln L(\theta) = 0", r"\text{Var}(\hat{\theta}) \ge \frac{1}{I(\theta)} \text{ (Cramér-Rao, unbiased)}"], [],
      [("A coin gave 7 heads in 10 throws. Which p fits best?", [("The likelihood, up to a constant", r"L = p^7(1 - p)^3"), ("Its logarithm, differentiated", r"\frac{7}{p} - \frac{3}{1 - p} = 0"), ("Solve", r"7(1 - p) = 3p")], r"\hat{p} = 0.7", lambda: sp.solve(7 / x - 3 / (1 - x), x) == [sp.Rational(7, 10)])], words="mle likelihood estimator bias inference parameter"),
    T("bayesian-inference", "Bayesian inference", U,
      "Say what you believe before: the prior.|Multiply by how probable the data are for each value.|Scale so that the total is 1: the posterior.|It becomes the prior for the next data.", [r"\text{posterior} \propto \text{prior} \cdot \text{likelihood}", r"\text{Beta}(a, b) \to \text{Beta}(a + \text{heads}, b + \text{tails}), \quad \text{mean } \frac{a}{a + b}"], [],
      [("All values of p are equally likely at first. Then 7 heads come in 10 throws. What is the mean of p now?", [("Equally likely is", r"\text{Beta}(1, 1)"), ("Add the heads and the tails", r"\text{Beta}(8, 4)")], r"\frac{8}{12} = \frac{2}{3}", lambda: sp.integrate(x**8 * (1 - x)**3, (x, 0, 1)) / sp.integrate(x**7 * (1 - x)**3, (x, 0, 1)) == sp.Rational(2, 3))], words="bayes prior posterior beta credible inference"),
    T("chi-squared", "Chi-squared and comparing groups", "college",
      "Work out what you would expect if nothing were going on.|For each cell: difference squared, over expected. Add them up.|Count the degrees of freedom.|If the sum is over the critical value, chance is a poor explanation.", [r"\chi^2 = \sum \frac{(O - E)^2}{E}", r"\text{degrees of freedom} = (\text{rows} - 1)(\text{columns} - 1)"], [],
      [("A die shows 5, 8, 9, 8, 10, 20 in 60 throws. Is it fair, at the 5% level (critical value 11.07)?", [("A fair one would give 10 of each", r"E = 10"), ("Add the squares over 10", r"\frac{25 + 4 + 1 + 4 + 0 + 100}{10} = 13.4")], r"13.4 > 11.07 \text{: probably not fair}", lambda: sum((o - 10)**2 for o in (5, 8, 9, 8, 10, 20)) / 10 == 13.4)], words="goodness of fit contingency table anova test observed expected"),
    T("stochastic-processes", "Random processes and Brownian motion", U,
      "Take a step left or right at random, again and again.|After n steps the average place is the start, but the spread grows like the square root of n.|Make the steps smaller and faster: that is Brownian motion.|Its path is continuous, but too rough to have a slope. So calculus needs one more term.", [r"B_t - B_s \sim N(0, t - s)", r"df(B_t) = f'(B_t) \, dB_t + \frac{1}{2}f''(B_t) \, dt \text{ (Itô)}"], [],
      [("What is the average of $B_t^2$?", [("Use Itô with the square", r"d(B_t^2) = 2B_t \, dB_t + dt"), ("The first part is zero on average", r"\int_0^t ds = t")], "t", lambda: sp.integrate(x**2 * sp.exp(-x**2 / 2) / sp.sqrt(2 * sp.pi), (x, -sp.oo, sp.oo)) == 1)], words="random walk brownian motion ito stochastic calculus poisson process martingale"),
],
"Applied maths": [
    T("dynamical-systems", "Dynamical systems and chaos", U,
      "Find the places that don't move: set the change to zero.|Look close by: the eigenvalues there say whether things come back or run away.|Turn a dial and watch where that changes: a bifurcation.|Chaos: the rule is fixed, but a tiny difference at the start grows until nothing can be foretold.", [r"\dot{x} = f(x), \quad f(x^*) = 0", r"f'(x^*) < 0 \text{: stable}, \quad f'(x^*) > 0 \text{: unstable}", r"x_{n+1} = rx_n(1 - x_n)"], [],
      [("Where does $x_{n+1} = 2.5x_n(1 - x_n)$ settle?", [("A place that stays", r"x = 2.5x(1 - x)"), ("Not zero, so divide", r"1 = 2.5(1 - x)"), ("The slope there is below 1 in size", r"2.5(1 - 2 \cdot 0.6) = -0.5")], r"x = 0.6", lambda: abs(_logistic(2.5) - 0.6) < 1e-9)], words="chaos bifurcation stability logistic map attractor lorenz butterfly phase"),
    T("optimisation", "Convex optimisation and gradient descent", U,
      "Stand on the slope, and step against the gradient.|Too small a step is slow, too large jumps over the valley.|If the function is convex, any lowest place nearby is the lowest of all.|With limits, look at the multipliers (KKT).", [r"x_{k+1} = x_k - \eta\nabla f(x_k)", r"f(tx + (1 - t)y) \le tf(x) + (1 - t)f(y) \text{ (convex)}"], [],
      [("Go down $f(x) = x^2$ from 4 with step 0.25, three times.", [("Each step halves x", r"x - 0.25 \cdot 2x = 0.5x")], r"4 \to 2 \to 1 \to 0.5", lambda: [v := 4.0] and [v := v - 0.25 * 2 * v for _ in range(3)] == [2, 1, 0.5])], words="gradient descent minimum convex learning rate optimization kkt"),
    T("numerical-linear-algebra", "Rounding errors and conditioning", U,
      "A computer keeps about 16 digits. Taking away two nearly equal numbers loses most of them.|The condition number says how much a problem magnifies an error in its data.|That is the problem's fault. An unstable method adds its own.|Never invert a matrix to solve a system: eliminate, and swap rows to divide by the largest.", [r"\kappa(A) = \|A\| \, \|A^{-1}\|", r"\frac{\|\Delta x\|}{\|x\|} \le \kappa(A)\frac{\|\Delta b\|}{\|b\|}"], [],
      [("Work out $\\sqrt{10^{16} + 1} - 10^8$ without losing every digit.", [("Multiply above and below by the sum", r"\frac{(10^{16} + 1) - 10^{16}}{\sqrt{10^{16} + 1} + 10^8}"), ("Now nothing cancels", r"\approx \frac{1}{2 \cdot 10^8}")], r"5 \cdot 10^{-9}, \text{ where a computer says } 0", lambda: math.sqrt(1e16 + 1) - 1e8 == 0 and abs(float(sp.N(sp.sqrt(10**16 + 1) - 10**8, 30)) - 5e-9) < 1e-15)], words="floating point stability condition number error pivoting lu numerical analysis"),
    T("finite-differences", "Finite differences and finite elements", U,
      "Put a grid on the problem and only ask for values there.|Replace each derivative by differences between neighbours.|A differential equation becomes many ordinary ones: solve them with a matrix.|Halve the grid: with this formula the error drops to a quarter.", [r"f''(x) \approx \frac{f(x + h) - 2f(x) + f(x - h)}{h^2}", r"\text{error} = \frac{h^2}{12}f^{(4)}(\xi)"], [],
      [("Solve $u'' = 2$ with $u(0) = 0, u(1) = 1$, on the grid 0, ½, 1.", [("One unknown in the middle", r"\frac{1 - 2u + 0}{1/4} = 2"), ("Solve", r"1 - 2u = \frac{1}{2}")], r"u\left(\frac{1}{2}\right) = \frac{1}{4}", lambda: sp.solve((1 - 2 * x) * 4 - 2, x) == [sp.Rational(1, 4)] and (x**2).subs(x, sp.Rational(1, 2)) == sp.Rational(1, 4))], words="finite element mesh grid pde numerical simulation"),
    T("control-theory", "Control theory", U,
      "Measure how far you are from what you want.|Push against that: feedback.|Put the feedback into the equation and look at its eigenvalues.|All of them left of zero: it settles. Choose the feedback to put them there.", [r"\dot{x} = Ax + Bu, \quad u = -Kx", r"\text{stable} \iff \text{Re}\,\lambda(A - BK) < 0"], [],
      [("$\\dot{x} = 2x + u$ runs away. Which feedback $u = -kx$ makes it shrink like $e^{-3t}$?", [("Put the feedback in", r"\dot{x} = (2 - k)x"), ("That should be -3", r"2 - k = -3")], "k = 5", lambda: sp.solve(2 - k + 3, k) == [5])], words="feedback pid stability controller state space laplace transfer function"),
    T("lagrangian-mechanics", "Lagrangian and Hamiltonian mechanics", U,
      "Choose any coordinates that describe the motion.|Write energy of motion minus energy of place.|Nature makes its integral stationary: use the Euler-Lagrange equation.|If a coordinate doesn't appear, its momentum never changes.", [r"L = T - V", r"\frac{d}{dt}\frac{\partial L}{\partial \dot{q}} = \frac{\partial L}{\partial q}", r"\dot{q} = \frac{\partial H}{\partial p}, \quad \dot{p} = -\frac{\partial H}{\partial q}"], [],
      [("Find the equation of a pendulum of length l.", [("Energy of motion, and of place", r"T = \frac{1}{2}ml^2\dot{\theta}^2, \quad V = -mgl\cos\theta"), ("Put them in", r"ml^2\ddot{\theta} = -mgl\sin\theta")], r"\ddot{\theta} = -\frac{g}{l}\sin\theta", lambda: sp.diff(sp.cos(x), x) == -sp.sin(x) and sp.diff(sp.Rational(1, 2) * s**2, s) == s)], words="euler lagrange hamilton least action noether pendulum classical mechanics"),
    T("financial-maths", "Pricing options: Black-Scholes", U,
      "A share price moves at random, in proportion to itself.|Hold just enough of the share to cancel the risk of the option.|What is left has no risk, so it must earn the bank's interest.|That gives an equation, and its solution is the price.", [r"\frac{\partial V}{\partial t} + \frac{1}{2}\sigma^2S^2\frac{\partial^2 V}{\partial S^2} + rS\frac{\partial V}{\partial S} - rV = 0", r"C = S\,\Phi(d_1) - Ke^{-rT}\Phi(d_2)", r"d_{1,2} = \frac{\ln(S/K) + (r \pm \sigma^2/2)T}{\sigma\sqrt{T}}"], [],
      [("Share 100, strike 100, one year, no interest, volatility 20%. What is the right to buy worth?", [("Both d", r"d_1 = 0.1, \quad d_2 = -0.1"), ("Look the normal areas up", r"100 \cdot 0.5398 - 100 \cdot 0.4602")], r"\approx 7.97", lambda: abs(_black_scholes() - 7.97) < 0.005)], words="black scholes option finance volatility hedge stock money"),
    T("neural-networks", "The maths of neural networks", U,
      "Each layer multiplies by a matrix, adds a shift, and bends the result.|A loss says how wrong the output is.|The chain rule, from the end to the start, gives the slope for every weight.|Step every weight a little against its slope, and repeat.", [r"a_{l+1} = \sigma(W_l a_l + b_l)", r"\frac{\partial C}{\partial w} = \frac{\partial C}{\partial a}\frac{\partial a}{\partial z}\frac{\partial z}{\partial w}"], [],
      [("One neuron, $a = \\sigma(wx)$, with $w = 0$, $x = 1$, and the target 1. Take one step of size 1 on $C = (a - 1)^2$.", [("The output now", r"a = \sigma(0) = \frac{1}{2}"), ("The chain rule", r"2(a - 1) \cdot a(1 - a) \cdot x = 2 \cdot \left(-\frac{1}{2}\right) \cdot \frac{1}{4} = -\frac{1}{4}"), ("Step against it", r"w = 0 - 1 \cdot \left(-\frac{1}{4}\right)")], r"w = \frac{1}{4}", lambda: _train_neuron() == 0.25)], words="machine learning backpropagation deep learning ai neuron weights"),
    T("discrete-fourier-transform", "Signals: sampling and the fast Fourier transform", U,
      "Measure the signal at regular times.|Sample more than twice as fast as its highest frequency, or it will pass for a lower one.|The discrete transform compares the samples with waves that fit.|The fast way splits them into even and odd, again and again.", [r"X_k = \sum_{n=0}^{N-1} x_n e^{-2\pi i kn/N}", r"f_{\text{sample}} > 2f_{\text{max}} \text{ (Nyquist)}", r"N^2 \to N\log_2 N \text{ steps}"], [],
      [("Transform the samples 1, 0, -1, 0.", [("They are one turn of a cosine", r"x_n = \cos\frac{2\pi n}{4}"), ("Add with k = 1", r"X_1 = 1 \cdot 1 + (-1) \cdot (-1) = 2")], r"X = (0, 2, 0, 2)", lambda: [round(abs(sum(v * cmath.exp(-2j * math.pi * m * i / 4) for i, v in enumerate((1, 0, -1, 0)))), 9) for m in range(4)] == [0, 2, 0, 2])], words="fft dft sampling nyquist aliasing signal processing audio"),
],
}
