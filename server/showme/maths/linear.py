"""Matrices and vectors, one step at a time."""
from __future__ import annotations

import sympy as sp

from .parse import MathsError
from .work import Work, either, eq, nice, tex


def _square(m: sp.Matrix) -> sp.Matrix:
    if m.rows != m.cols:
        raise MathsError("That needs a square matrix.")
    return m


def reduce_rows(w: Work, m: sp.Matrix, until: int | None = None) -> sp.Matrix:
    """Reduced row echelon form, every row operation said."""
    m, r = m.as_mutable(), 0
    for c in range(m.cols if until is None else until):
        p = next((i for i in range(r, m.rows) if sp.simplify(m[i, c]) != 0), None)
        if p is None:
            continue
        if p != r:
            m.row_swap(p, r)
            w.step(f"Swap rows {r + 1} and {p + 1}", m.copy())
        k = m[r, c]
        if k != 1:
            m[r, :] = (m[r, :] / k).applyfunc(sp.simplify)
            w.step(f"Divide row {r + 1} so that it starts with 1", m.copy())
        did = [i for i in range(m.rows) if i != r and m[i, c] != 0]
        for i in did:
            m[i, :] = (m[i, :] - m[i, c] * m[r, :]).applyfunc(sp.simplify)
        if did:
            w.step(f"Take multiples of row {r + 1} from the other rows, to clear column {c + 1}", m.copy())
        r += 1
        if r == m.rows:
            break
    return m


def determinant(m: sp.Matrix) -> Work:
    _square(m)
    w = Work("Determinant", "determinants").step("Start with the matrix", m)
    d = sp.simplify(m.det())
    if m.rows == 2:
        w.step("Multiply down the diagonals and subtract", f"ad - bc = ({tex(m[0, 0])})({tex(m[1, 1])}) - ({tex(m[0, 1])})({tex(m[1, 0])})")
    elif m.rows > 2:
        w.step("Go along the top row. Each entry multiplies the determinant left when its row and column are covered, with signs + - + ...",
               " + ".join(f"({tex((-1)**j * m[0, j])}) \\cdot {tex(m.minor_submatrix(0, j).det())}" for j in range(m.cols)))
    return w.done(eq(r"\det", d), d)


def inverse(m: sp.Matrix) -> Work:
    _square(m)
    w = Work("Inverse of a matrix", "inverse-matrix").step("Start with the matrix", m)
    d = sp.simplify(m.det())
    w.step("Work out the determinant", eq(r"\det", d))
    if d == 0:
        w.step("It is zero, so the matrix squashes space flat and can't be undone")
        return w.done(r"\text{there is no inverse}", None)
    inv = m.inv().applyfunc(sp.simplify)
    if m.rows == 2:
        w.step("Swap the main diagonal, change the signs of the other two", sp.Matrix([[m[1, 1], -m[0, 1]], [-m[1, 0], m[0, 0]]]))
        w.step("Divide by the determinant", inv)
    else:
        n = m.rows
        a = m.row_join(sp.eye(n))
        w.step("Put the identity matrix beside it", a)
        reduce_rows(w, a, n)
        w.step("The left half is the identity now, so the right half is the inverse")
    if (m * inv).applyfunc(sp.simplify) != sp.eye(m.rows):
        raise MathsError("I couldn't invert that.")
    return w.done(inv, inv, "Multiplied by the first matrix, it gives the identity.")


def multiply(a: sp.Matrix, b: sp.Matrix) -> Work:
    if a.cols != b.rows:
        raise MathsError(f"The first matrix has {a.cols} columns and the second has {b.rows} rows. They have to match.")
    w = Work("Multiply matrices", "matrix-multiplication").step("Start with the two matrices", tex(a) + tex(b))
    w.step("Each entry is a row of the first times a column of the second. The first one", " + ".join(f"({tex(a[0, k])})({tex(b[k, 0])})" for k in range(a.cols)) + f" = {tex(sp.expand((a * b)[0, 0]))}")
    m = (a * b).applyfunc(sp.expand)
    return w.step("Do the same for every row and column", m).done(m, m)


def combine(a: sp.Matrix, b: sp.Matrix, sign: int) -> Work:
    if a.shape != b.shape:
        raise MathsError("Only matrices of the same size can be added.")
    m = a + sign * b
    w = Work("Add matrices" if sign > 0 else "Subtract matrices", "matrix-multiplication").step("Start with the two matrices", f"{tex(a)} {'+' if sign > 0 else '-'} {tex(b)}")
    return w.step("Work entry by entry", m).done(m, m)


def rank(m: sp.Matrix, what: str = "rank") -> Work:
    w = Work("Row reduce a matrix", "row-reduction").step("Start with the matrix", m)
    r = reduce_rows(w, m)
    if r != m.rref()[0].applyfunc(sp.simplify):
        raise MathsError("I couldn't reduce that.")
    if what == "rank":
        w.step("Count the rows that aren't all zero")
        return w.done(eq(r"\text{rank}", m.rank()), m.rank())
    return w.done(r, r)


def transpose(m: sp.Matrix) -> Work:
    return Work("Transpose a matrix", "matrix-multiplication").step("Start with the matrix", m).step("Rows become columns", m.T).done(m.T, m.T)


def eigen(m: sp.Matrix) -> Work:
    _square(m)
    if m.rows > 4 or m.free_symbols:
        raise MathsError("I find eigenvalues of number matrices up to 4 by 4.")
    k = sp.Symbol("lambda")
    w = Work("Eigenvalues and eigenvectors", "eigenvalues").step("Start with the matrix", m)
    w.step("Take λ off the diagonal", m - k * sp.eye(m.rows))
    p = sp.factor((m - k * sp.eye(m.rows)).det())
    w.step("The determinant of that has to be zero", eq(p, 0))
    out, val = [], []
    vecs = m.eigenvects()
    if any(len(str(v)) > 80 for v, _, _ in vecs):
        raise MathsError("The eigenvalues of that one have no short formula.")
    for v, _, basis in vecs:
        for b in basis:
            b = b.applyfunc(sp.simplify)
            if all(c.is_Rational for c in b):
                b = b * sp.ilcm(*[c.q for c in b])
            if any(sp.simplify(c) != 0 for c in m * b - v * b):
                raise MathsError("I couldn't find the eigenvectors reliably.")
            w.step("Put this eigenvalue in, and find a vector the matrix only stretches", f"\\lambda = {tex(v)}: \\quad \\vec{{v}} = {tex(b)}")
            out.append(f"\\lambda = {tex(v)},\\; \\vec{{v}} = {tex(b)}")
            val.append((v, b))
    return w.done(either(out, "and"), val, "The matrix times each vector gives the eigenvalue times that vector.")


# ---------------------------------------------------------------- vectors

def _pair(v: list) -> tuple[sp.Matrix, sp.Matrix]:
    if len(v) != 2 or v[0].shape != v[1].shape:
        raise MathsError("That needs two vectors of the same length, like (1, 2, 3) and (4, 5, 6).")
    return v[0], v[1]


def dot(v: list) -> Work:
    a, b = _pair(v)
    w = Work("Dot product", "dot-product").step("Multiply the parts that match, then add", " + ".join(f"({tex(p)})({tex(q)})" for p, q in zip(a, b)))
    d = sp.simplify(a.dot(b))
    if d == 0:
        w.step("It is zero, so the two are at right angles")
    return w.done(d, d)


def cross(v: list) -> Work:
    a, b = _pair(v)
    if len(a) != 3:
        raise MathsError("A cross product needs vectors with three parts.")
    c = a.cross(b)
    w = Work("Cross product", "cross-product").step("Start with the vectors", f"\\vec{{a}} = {tex(a)}, \\quad \\vec{{b}} = {tex(b)}")
    for i, n in enumerate("xyz"):
        j, k = (i + 1) % 3, (i + 2) % 3
        w.step(f"The {n} part leaves {n} out", f"({tex(a[j])})({tex(b[k])}) - ({tex(a[k])})({tex(b[j])}) = {tex(c[i])}")
    return w.done(c, c, "Its dot product with each of the two is zero, so it is at right angles to both.")


def length(v: list) -> Work:
    a = v[0]
    n = sp.sqrt(sum(p**2 for p in a))
    w = Work("Length of a vector", "vectors").step("Pythagoras: square the parts, add, take the root", f"\\sqrt{{{' + '.join(f'({tex(p)})^2' for p in a)}}}")
    return w.done(nice(sp.simplify(n)), n)


def angle(v: list) -> Work:
    a, b = _pair(v)
    if a.norm() == 0 or b.norm() == 0:
        raise MathsError("The zero vector has no direction.")
    c = sp.simplify(a.dot(b) / (a.norm() * b.norm()))
    w = Work("Angle between vectors", "dot-product").step("The dot product holds the angle", r"\cos \theta = \frac{\vec{a} \cdot \vec{b}}{|\vec{a}||\vec{b}|}")
    w.step("Put the numbers in", f"\\cos \\theta = \\frac{{{tex(a.dot(b))}}}{{{tex(a.norm())} \\cdot {tex(b.norm())}}} = {tex(c)}")
    d = sp.N(sp.acos(c) * 180 / sp.pi)
    return w.done(f"\\theta \\approx {float(d):.2f}°", d)


def projection(v: list) -> Work:
    a, b = _pair(v)
    if b.norm() == 0:
        raise MathsError("Nothing can be projected onto the zero vector.")
    p = b * a.dot(b) / b.dot(b)
    w = Work("Project one vector onto another", "dot-product").step("The shadow of a on b", r"\frac{\vec{a} \cdot \vec{b}}{\vec{b} \cdot \vec{b}} \, \vec{b}")
    w.step("Put the numbers in", f"\\frac{{{tex(a.dot(b))}}}{{{tex(b.dot(b))}}} {tex(b)}")
    return w.done(p, p)
