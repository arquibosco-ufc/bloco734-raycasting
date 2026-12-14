# primitivas_puras.py
# Definição exclusivamente ANALÍTICA (Implícita/Paramétrica) das primitivas 3D.
# NÃO utiliza vértices, arestas, faces ou malhas poligonais (meshes).

import numpy as np


class PrimitivaPura:
    """Classe base para formas geométricas puras (sem malha poligonal)."""

    def __init__(
        self,
        pid: int,
        nome: str,
        tipo: str,
        grupo: str,
        material,
        transformacao_txt: str = "",
        descricao: str = "",
        recebe_caustica: bool = False,
    ):
        self.pid = pid
        self.nome = nome
        self.tipo = tipo
        self.grupo = grupo
        self.material = material
        self.transformacao_txt = transformacao_txt
        self.descricao = descricao
        self.recebe_caustica = recebe_caustica
        self.eh_forma_pura = True  # Flag explícita de auditoria (0 vértices / 0 triângulos)

    def equacao_implicita(self) -> str:
        raise NotImplementedError

    def parametros_geometricos(self) -> dict:
        raise NotImplementedError

    def intersectar(self, O: np.ndarray, D: np.ndarray):
        """Interseção vetorizada O + t*D para N raios."""
        raise NotImplementedError

    def auditar_raio_unitario(self, o: np.ndarray, d: np.ndarray) -> dict:
        """
        Executa o cálculo analítico passo a passo para 1 raio específico (usado no Picking)
        e retorna a fórmula, coeficientes (a, b, c, Delta) e raízes t1, t2.
        """
        O = np.asarray(o, dtype=np.float64).reshape(1, 3)
        D = np.asarray(d, dtype=np.float64).reshape(1, 3)
        D = D / (np.linalg.norm(D) + 1e-12)
        t_arr, n_arr = self.intersectar(O, D)
        t_val = float(t_arr[0])
        hit = np.isfinite(t_val)
        p_hit = (O[0] + t_val * D[0]) if hit else None
        return {
            "hit": hit,
            "t": t_val if hit else None,
            "ponto": p_hit,
            "normal": n_arr[0] if hit else None,
            "equacao": self.equacao_implicita(),
            "parametros": self.parametros_geometricos(),
            "detalhes_calculo": f"t = {t_val:.6f}" if hit else "Sem interseção real (t = ∞)",
        }


class EsferaPura(PrimitivaPura):
    """Esfera analítica pura: ||P - C||² - r² = 0."""

    def __init__(
        self,
        pid,
        nome,
        grupo,
        centro,
        raio,
        material,
        transformacao_txt="T(cx,cy,cz) · S(r)",
        descricao="",
    ):
        super().__init__(pid, nome, "Esfera Pura (Analítica)", grupo, material, transformacao_txt, descricao)
        self.c = np.asarray(centro, dtype=np.float64)
        self.r = float(raio)

    def equacao_implicita(self) -> str:
        return "(x - cx)² + (y - cy)² + (z - cz)² - r² = 0"

    def parametros_geometricos(self) -> dict:
        return {
            "Centro C": f"({self.c[0]:.3f}, {self.c[1]:.3f}, {self.c[2]:.3f})",
            "Raio r": f"{self.r:.3f} m",
            "Vértices / Triângulos": "0 vértices / 0 triângulos (100% Analítica)",
        }

    def intersectar(self, O, D):
        oc = O - self.c
        a = np.sum(D * D, axis=1)
        b = np.sum(oc * D, axis=1)  # semi-b (B/2)
        c = np.sum(oc * oc, axis=1) - self.r * self.r
        disc = b * b - a * c
        valid = disc >= 0.0
        sqrt_d = np.sqrt(np.maximum(disc, 0.0))
        t1 = (-b - sqrt_d) / a
        t2 = (-b + sqrt_d) / a
        t_hit = np.where(valid & (t1 > 1e-4), t1, np.where(valid & (t2 > 1e-4), t2, np.inf))
        hit = np.isfinite(t_hit)
        N = np.zeros_like(D)
        if np.any(hit):
            P = O[hit] + t_hit[hit, None] * D[hit]
            N[hit] = (P - self.c) / max(self.r, 1e-9)
        return t_hit, N

    def auditar_raio_unitario(self, o: np.ndarray, d: np.ndarray) -> dict:
        res = super().auditar_raio_unitario(o, d)
        o = np.asarray(o, dtype=np.float64)
        d = np.asarray(d, dtype=np.float64)
        d = d / (np.linalg.norm(d) + 1e-12)
        oc = o - self.c
        a = float(np.dot(d, d))
        b = float(2.0 * np.dot(oc, d))
        c = float(np.dot(oc, oc) - self.r ** 2)
        delta = b * b - 4.0 * a * c
        if delta >= 0:
            t1 = (-b - np.sqrt(delta)) / (2.0 * a)
            t2 = (-b + np.sqrt(delta)) / (2.0 * a)
            res["detalhes_calculo"] = (
                f"a={a:.4f}, b={b:.4f}, c={c:.4f} | Δ = b²-4ac = {delta:.4f} ≥ 0 | "
                f"t₁={t1:.4f}, t₂={t2:.4f}"
            )
        else:
            res["detalhes_calculo"] = f"a={a:.4f}, b={b:.4f}, c={c:.4f} | Δ = {delta:.4f} < 0 (Sem raiz real)"
        return res


class CilindroYPuro(PrimitivaPura):
    """Cilindro circular reto puro alinhado a Y: (x - cx)² + (z - cz)² - r² = 0, y ∈ [y0, y1]."""

    def __init__(
        self,
        pid,
        nome,
        grupo,
        cx,
        cz,
        y0,
        y1,
        raio,
        material,
        transformacao_txt="T(cx,y,cz) · S(r,h,r)",
        descricao="",
    ):
        super().__init__(pid, nome, "Cilindro Reto Puro (Analítico)", grupo, material, transformacao_txt, descricao)
        self.cx = float(cx)
        self.cz = float(cz)
        self.y0 = float(y0)
        self.y1 = float(y1)
        self.r = float(raio)

    def equacao_implicita(self) -> str:
        return "(x - cx)² + (z - cz)² - r² = 0,  y ∈ [y₀, y₁]"

    def parametros_geometricos(self) -> dict:
        return {
            "Eixo (cx, cz)": f"({self.cx:.3f}, {self.cz:.3f})",
            "Intervalo Y": f"[{self.y0:.3f}, {self.y1:.3f}] m (h = {self.y1 - self.y0:.3f} m)",
            "Raio r": f"{self.r:.3f} m",
            "Vértices / Triângulos": "0 vértices / 0 triângulos (100% Analítica)",
        }

    def intersectar(self, O, D):
        ox = O[:, 0] - self.cx
        oz = O[:, 2] - self.cz
        dx = D[:, 0]
        dz = D[:, 2]

        a = dx * dx + dz * dz
        b = 2.0 * (ox * dx + oz * dz)
        c = ox * ox + oz * oz - self.r * self.r
        disc = b * b - 4.0 * a * c

        valid = (disc >= 0.0) & (a > 1e-10)
        sqrt_d = np.sqrt(np.maximum(disc, 0.0))
        inv_2a = np.where(a > 1e-10, 0.5 / a, 0.0)

        t_hit = np.full(O.shape[0], np.inf, dtype=np.float64)
        N = np.zeros_like(D)

        for cand in [(-b - sqrt_d) * inv_2a, (-b + sqrt_d) * inv_2a]:
            y_cand = O[:, 1] + cand * D[:, 1]
            ok = valid & (cand > 1e-4) & (cand < t_hit) & (y_cand >= self.y0) & (y_cand <= self.y1)
            if np.any(ok):
                t_hit[ok] = cand[ok]
                px = O[ok, 0] + cand[ok] * D[ok, 0] - self.cx
                pz = O[ok, 2] + cand[ok] * D[ok, 2] - self.cz
                N[ok, 0] = px / max(self.r, 1e-9)
                N[ok, 1] = 0.0
                N[ok, 2] = pz / max(self.r, 1e-9)

        dy_ok = np.abs(D[:, 1]) > 1e-8
        for y_cap, ny in [(self.y1, 1.0), (self.y0, -1.0)]:
            tc = np.where(dy_ok, (y_cap - O[:, 1]) / D[:, 1], np.inf)
            px = O[:, 0] + tc * D[:, 0] - self.cx
            pz = O[:, 2] + tc * D[:, 2] - self.cz
            ok_c = dy_ok & (tc > 1e-4) & (tc < t_hit) & (px * px + pz * pz <= self.r * self.r)
            if np.any(ok_c):
                t_hit[ok_c] = tc[ok_c]
                N[ok_c] = [0.0, ny, 0.0]

        return t_hit, N

    def auditar_raio_unitario(self, o: np.ndarray, d: np.ndarray) -> dict:
        res = super().auditar_raio_unitario(o, d)
        o = np.asarray(o, dtype=np.float64)
        d = np.asarray(d, dtype=np.float64)
        d = d / (np.linalg.norm(d) + 1e-12)
        ox, oz = o[0] - self.cx, o[2] - self.cz
        a = float(d[0] ** 2 + d[2] ** 2)
        b = float(2.0 * (ox * d[0] + oz * d[2]))
        c = float(ox ** 2 + oz ** 2 - self.r ** 2)
        delta = b * b - 4.0 * a * c
        res["detalhes_calculo"] = (
            f"a=dx²+dz²={a:.4f}, b={b:.4f}, c={c:.4f} | Δ={delta:.4f} | t_final={res['t']:.4f}"
            if res["hit"]
            else f"Δ={delta:.4f}"
        )
        return res


class ConeYPuro(PrimitivaPura):
    """Cone circular reto puro alinhado a Y: (x - cx)² + (z - cz)² - (r/h)²(y - y_ápice)² = 0."""

    def __init__(
        self,
        pid,
        nome,
        grupo,
        cx,
        cz,
        y_base,
        altura,
        raio_base,
        material,
        transformacao_txt="T(cx,y,cz) · S(r,h,r)",
        descricao="",
    ):
        super().__init__(pid, nome, "Cone Reto Puro (Analítico)", grupo, material, transformacao_txt, descricao)
        self.cx = float(cx)
        self.cz = float(cz)
        self.y0 = float(y_base)
        self.h = max(float(altura), 1e-6)
        self.y1 = self.y0 + self.h
        self.r = float(raio_base)
        self.k = (self.r / self.h) ** 2

    def equacao_implicita(self) -> str:
        return "(x - cx)² + (z - cz)² - (R/H)²·(y - y_ápice)² = 0"

    def parametros_geometricos(self) -> dict:
        return {
            "Ápice": f"({self.cx:.3f}, {self.y1:.3f}, {self.cz:.3f})",
            "Raio Base R / Altura H": f"R = {self.r:.3f} m | H = {self.h:.3f} m | k = (R/H)² = {self.k:.4f}",
            "Vértices / Triângulos": "0 vértices / 0 triângulos (100% Analítica)",
        }

    def intersectar(self, O, D):
        ox = O[:, 0] - self.cx
        oz = O[:, 2] - self.cz
        oy = O[:, 1] - self.y1

        dx, dy, dz = D[:, 0], D[:, 1], D[:, 2]
        a = dx * dx + dz * dz - self.k * dy * dy
        b = 2.0 * (ox * dx + oz * dz - self.k * oy * dy)
        c = ox * ox + oz * oz - self.k * oy * oy

        disc = b * b - 4.0 * a * c
        valid = (disc >= 0.0) & (np.abs(a) > 1e-10)
        sqrt_d = np.sqrt(np.maximum(disc, 0.0))
        inv_2a = np.where(np.abs(a) > 1e-10, 0.5 / a, 0.0)

        t_hit = np.full(O.shape[0], np.inf, dtype=np.float64)
        N = np.zeros_like(D)

        for cand in [(-b - sqrt_d) * inv_2a, (-b + sqrt_d) * inv_2a]:
            py = O[:, 1] + cand * D[:, 1]
            ok = valid & (cand > 1e-4) & (cand < t_hit) & (py >= self.y0) & (py <= self.y1)
            if np.any(ok):
                t_hit[ok] = cand[ok]
                px = O[ok, 0] + cand[ok] * D[ok, 0] - self.cx
                pz = O[ok, 2] + cand[ok] * D[ok, 2] - self.cz
                ry = np.sqrt(px * px + pz * pz) + 1e-9
                nx = (px / ry) * self.h
                nz = (pz / ry) * self.h
                ny = np.full_like(nx, self.r)
                nh = np.stack([nx, ny, nz], axis=1)
                nh /= np.linalg.norm(nh, axis=1, keepdims=True) + 1e-9
                N[ok] = nh

        dy_ok = np.abs(D[:, 1]) > 1e-8
        tc = np.where(dy_ok, (self.y0 - O[:, 1]) / D[:, 1], np.inf)
        px = O[:, 0] + tc * D[:, 0] - self.cx
        pz = O[:, 2] + tc * D[:, 2] - self.cz
        ok_b = dy_ok & (tc > 1e-4) & (tc < t_hit) & (px * px + pz * pz <= self.r * self.r)
        if np.any(ok_b):
            t_hit[ok_b] = tc[ok_b]
            N[ok_b] = [0.0, -1.0, 0.0]

        return t_hit, N


class CaixaAABBPura(PrimitivaPura):
    """Paralelepípedo / Caixa pura definida por 6 semi-planos ortogonais (Método Slab)."""

    def __init__(
        self,
        pid,
        nome,
        grupo,
        bmin,
        bmax,
        material,
        transformacao_txt="T(x,y,z) · S(sx,sy,sz)",
        descricao="",
        recebe_caustica=False,
    ):
        super().__init__(
            pid, nome, "Caixa / Prisma Puro (6 Planos Analíticos)", grupo, material, transformacao_txt, descricao, recebe_caustica
        )
        self.bmin = np.asarray(bmin, dtype=np.float64)
        self.bmax = np.asarray(bmax, dtype=np.float64)

    def equacao_implicita(self) -> str:
        return "∩_{i∈{x,y,z}} (bmin_i ≤ P_i ≤ bmax_i)  [Interseção de 6 Planos]"

    def parametros_geometricos(self) -> dict:
        return {
            "B_min": f"({self.bmin[0]:.2f}, {self.bmin[1]:.2f}, {self.bmin[2]:.2f})",
            "B_max": f"({self.bmax[0]:.2f}, {self.bmax[1]:.2f}, {self.bmax[2]:.2f})",
            "Vértices / Triângulos": "0 vértices / 0 triângulos (Método Slab Analítico)",
        }

    def intersectar(self, O, D):
        invD = np.where(np.abs(D) > 1e-12, 1.0 / D, np.where(D >= 0.0, 1e12, -1e12))
        t0 = (self.bmin - O) * invD
        t1 = (self.bmax - O) * invD
        tmin = np.minimum(t0, t1)
        tmax = np.maximum(t0, t1)

        t_enter = np.max(tmin, axis=1)
        t_exit = np.min(tmax, axis=1)

        hit = (t_exit >= np.maximum(t_enter, 1e-4)) & (t_enter > 1e-4)
        t_hit = np.where(hit, t_enter, np.inf)

        N = np.zeros_like(D)
        if np.any(hit):
            P = O[hit] + t_hit[hit, None] * D[hit]
            eps = 1e-4
            nh = np.zeros_like(P)
            nh[np.abs(P[:, 0] - self.bmin[0]) < eps, 0] = -1.0
            nh[np.abs(P[:, 0] - self.bmax[0]) < eps, 0] = 1.0
            nh[np.abs(P[:, 1] - self.bmin[1]) < eps, 1] = -1.0
            nh[np.abs(P[:, 1] - self.bmax[1]) < eps, 1] = 1.0
            nh[np.abs(P[:, 2] - self.bmin[2]) < eps, 2] = -1.0
            nh[np.abs(P[:, 2] - self.bmax[2]) < eps, 2] = 1.0
            norm = np.linalg.norm(nh, axis=1, keepdims=True)
            nh = np.where(norm > 1e-8, nh / norm, np.array([0.0, 1.0, 0.0]))
            N[hit] = nh
        return t_hit, N

    def auditar_raio_unitario(self, o: np.ndarray, d: np.ndarray) -> dict:
        res = super().auditar_raio_unitario(o, d)
        o = np.asarray(o, dtype=np.float64)
        d = np.asarray(d, dtype=np.float64)
        d = d / (np.linalg.norm(d) + 1e-12)
        invD = np.where(np.abs(d) > 1e-12, 1.0 / d, 1e12)
        t0 = (self.bmin - o) * invD
        t1 = (self.bmax - o) * invD
        t_enter = float(np.max(np.minimum(t0, t1)))
        t_exit = float(np.min(np.maximum(t0, t1)))
        res["detalhes_calculo"] = f"Slab: t_enter = max(tmin) = {t_enter:.4f} ≤ t_exit = min(tmax) = {t_exit:.4f}"
        return res


class ArcoCilindricoPuro(PrimitivaPura):
    """Superfície cilíndrica parcial pura (Arco R=22m do Bloco 734)."""

    def __init__(
        self,
        pid,
        nome,
        grupo,
        cx,
        cz,
        y0,
        y1,
        raio,
        material,
        transformacao_txt="T(37,0,42) · Cilindro Parcial R=22m",
        descricao="",
    ):
        super().__init__(
            pid,
            nome,
            "Cilindro Parcial Puro (Superfície Quádrica)",
            grupo,
            material,
            transformacao_txt,
            descricao,
            recebe_caustica=True,
        )
        self.cx = float(cx)
        self.cz = float(cz)
        self.y0 = float(y0)
        self.y1 = float(y1)
        self.r = float(raio)

    def equacao_implicita(self) -> str:
        return "(x - 37)² + (z - 42)² - 22² = 0,  x ≤ 37, z ≤ 42, y ∈ [0.2, 6.6]"

    def parametros_geometricos(self) -> dict:
        return {
            "Centro do Arco": f"({self.cx:.2f}, {self.cz:.2f})",
            "Raio R": f"{self.r:.2f} m",
            "Vértices / Triângulos": "0 vértices / 0 triângulos (Superfície Quádrica Pura)",
        }

    def intersectar(self, O, D):
        ox = O[:, 0] - self.cx
        oz = O[:, 2] - self.cz
        dx = D[:, 0]
        dz = D[:, 2]

        a = dx * dx + dz * dz
        b = 2.0 * (ox * dx + oz * dz)
        c = ox * ox + oz * oz - self.r * self.r
        disc = b * b - 4.0 * a * c
        valid = (disc >= 0.0) & (a > 1e-10)
        sqrt_d = np.sqrt(np.maximum(disc, 0.0))
        inv_2a = np.where(a > 1e-10, 0.5 / a, 0.0)

        t_hit = np.full(O.shape[0], np.inf, dtype=np.float64)
        N = np.zeros_like(D)

        for cand in [(-b - sqrt_d) * inv_2a, (-b + sqrt_d) * inv_2a]:
            px = O[:, 0] + cand * D[:, 0]
            py = O[:, 1] + cand * D[:, 1]
            pz = O[:, 2] + cand * D[:, 2]
            ok = (
                valid
                & (cand > 1e-4)
                & (cand < t_hit)
                & (py >= self.y0)
                & (py <= self.y1)
                & (px <= self.cx + 0.05)
                & (pz <= self.cz + 0.05)
            )
            if np.any(ok):
                t_hit[ok] = cand[ok]
                N[ok, 0] = (px[ok] - self.cx) / max(self.r, 1e-9)
                N[ok, 1] = 0.0
                N[ok, 2] = (pz[ok] - self.cz) / max(self.r, 1e-9)

        dy_ok = np.abs(D[:, 1]) > 1e-8
        tc = np.where(dy_ok, (self.y1 - O[:, 1]) / D[:, 1], np.inf)
        px = O[:, 0] + tc * D[:, 0]
        pz = O[:, 2] + tc * D[:, 2]
        r2 = (px - self.cx) ** 2 + (pz - self.cz) ** 2
        ok_teto = (
            dy_ok
            & (tc > 1e-4)
            & (tc < t_hit)
            & (r2 <= self.r * self.r)
            & (px <= self.cx + 0.05)
            & (pz <= self.cz + 0.05)
        )
        if np.any(ok_teto):
            t_hit[ok_teto] = tc[ok_teto]
            N[ok_teto] = [0.0, 1.0, 0.0]

        return t_hit, N
