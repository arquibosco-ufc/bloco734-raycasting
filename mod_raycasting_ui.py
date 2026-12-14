# mod_raycasting_ui.py
import io
import time
import math
import inspect
import numpy as np
from PIL import Image, ImageDraw
import streamlit as st

try:
    from streamlit_image_coordinates import streamlit_image_coordinates
    TEM_IMG_COORDS = True
except ImportError:
    TEM_IMG_COORDS = False

try:
    from primitivas_puras import PrimitivaPura
except ImportError:
    PrimitivaPura = None


# ==============================================================================
# ESTILOS CSS DO WORKBENCH PROFISSIONAL (DARK CAD / RENDERER)
# ==============================================================================
CSS_WORKBENCH = """
<style>
.rc-card {
    background: linear-gradient(145deg, #0f172a 0%, #111827 100%);
    border: 1px solid #1e293b;
    border-radius: 10px;
    padding: 12px 14px;
    margin-bottom: 10px;
    color: #f1f5f9;
    box-shadow: 0 4px 16px rgba(2, 6, 23, 0.35);
}
.rc-card-header {
    font-size: 0.88rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #38bdf8;
    border-bottom: 1px solid #1e293b;
    padding-bottom: 6px;
    margin-bottom: 10px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}
.rc-badge {
    background: rgba(56, 189, 248, 0.14);
    color: #7dd3fc;
    border: 1px solid rgba(56, 189, 248, 0.35);
    border-radius: 999px;
    padding: 2px 8px;
    font-size: 0.72rem;
    font-weight: 600;
}
.rc-badge-ok {
    background: rgba(16, 185, 129, 0.15);
    color: #6ee7b7;
    border: 1px solid rgba(16, 185, 129, 0.35);
}
.rc-badge-warn {
    background: rgba(245, 158, 11, 0.16);
    color: #fcd34d;
    border: 1px solid rgba(245, 158, 11, 0.35);
}
.rc-telemetry {
    background: #090d16;
    border: 1px solid #1e293b;
    border-radius: 8px;
    padding: 8px 12px;
    font-family: 'JetBrains Mono', 'Fira Code', monospace;
    font-size: 0.78rem;
    color: #94a3b8;
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    justify-content: space-between;
    margin-top: 8px;
}
.rc-telemetry b {
    color: #e2e8f0;
}
.rc-kv {
    display: flex;
    justify-content: space-between;
    font-size: 0.82rem;
    padding: 4px 0;
    border-bottom: 1px dashed rgba(148, 163, 184, 0.15);
}
.rc-kv span:first-child {
    color: #94a3b8;
}
.rc-kv span:last-child {
    color: #f8fafc;
    font-weight: 600;
    font-family: monospace;
}
.rc-math-box {
    background: #060b14;
    border: 1px solid #0284c7;
    border-radius: 8px;
    padding: 9px 11px;
    margin-top: 8px;
    font-family: 'JetBrains Mono', 'Fira Code', monospace;
    font-size: 0.77rem;
    color: #bae6fd;
}
</style>
"""


# ==============================================================================
# PRESETS ACADÉMICOS (1 PF, 2 PF, 3+ PF, ORTOGRÁFICA, OBLÍQUA)
# ==============================================================================
PRESETS_CAMERA = {
    "2 Pontos de Fuga — Visão Geral CT": {
        "eye": (16.0, 2.5, 4.0),
        "at": (26.0, 2.3, 19.0),
        "up": (0.0, 1.0, 0.0),
        "proj": "perspectiva",
        "fov": 45.0,
        "d": 1.0,
        "win": (-0.414, 0.414, -0.414, 0.414),
        "desc": "Eixo vertical paralelo ao plano de projeção (Up = Y); arestas horizontais convergem para 2 pontos de fuga.",
    },
    "1 Ponto de Fuga — Fachada Frontal": {
        "eye": (27.0, 2.3, 5.0),
        "at": (27.0, 2.3, 25.0),
        "up": (0.0, 1.0, 0.0),
        "proj": "perspectiva",
        "fov": 45.0,
        "d": 1.0,
        "win": (-0.414, 0.414, -0.414, 0.414),
        "desc": "Plano de projeção paralelo à fachada frontal (X e Y paralelos); profundidade Z converge para 1 ponto central.",
    },
    "3+ Pontos de Fuga — Plongée Aéreo": {
        "eye": (10.0, 26.0, 2.0),
        "at": (28.0, 2.0, 22.0),
        "up": (0.0, 1.0, 0.0),
        "proj": "perspectiva",
        "fov": 52.0,
        "d": 1.0,
        "win": (-0.487, 0.487, -0.487, 0.487),
        "desc": "Câmera elevada e inclinada nos 3 eixos; arestas verticais e horizontais convergem para 3 pontos de fuga.",
    },
    "Projeção Ortográfica (Isométrica)": {
        "eye": (4.0, 18.0, -2.0),
        "at": (27.0, 2.5, 22.0),
        "up": (0.0, 1.0, 0.0),
        "proj": "ortografica",
        "fov": 42.0,
        "d": 1.0,
        "win": (-18.0, 18.0, -18.0, 18.0),
        "desc": "Raios projetantes paralelos entre si e ortogonais ao plano de visão (preserva paralelismo e proporções).",
    },
    "Projeção Oblíqua (Cavaleira 45°)": {
        "eye": (27.0, 3.0, 2.0),
        "at": (27.0, 3.0, 24.0),
        "up": (0.0, 1.0, 0.0),
        "proj": "obliqua",
        "fov": 42.0,
        "d": 1.0,
        "win": (-15.0, 15.0, -15.0, 15.0),
        "desc": "Raios paralelos incidem obliquamente no plano de projeção (face frontal em verdadeira grandeza).",
    },
    "Detalhe Escultura & Fonte (Spots)": {
        "eye": (11.0, 3.2, 13.0),
        "at": (19.0, 1.5, 22.5),
        "up": (0.0, 1.0, 0.0),
        "proj": "perspectiva",
        "fov": 45.0,
        "d": 1.0,
        "win": (-0.414, 0.414, -0.414, 0.414),
        "desc": "Enquadramento próximo das primitivas puras (esfera, cilindro, cone, caixa), texturas, reflexos e luzes Spot.",
    },
}


# ==============================================================================
# INICIALIZAÇÃO DO ESTADO DO MÓDULO
# ==============================================================================
def _init_rc_state():
    defaults = {
        "rc_preset_atual": "2 Pontos de Fuga — Visão Geral CT",
        "rc_eye": [16.0, 2.5, 4.0],
        "rc_at": [26.0, 2.3, 19.0],
        "rc_up": [0.0, 1.0, 0.0],
        "rc_proj": "perspectiva",
        "rc_fov": 45.0,
        "rc_d": 1.0,
        "rc_win": [-0.414, 0.414, -0.414, 0.414],
        "rc_luz_amb": True,
        "rc_luz_pontual": True,
        "rc_luz_spot": True,
        "rc_luz_dir": True,
        "rc_sombras": True,
        "rc_reflexos": True,
        "rc_ssaa": False,
        "rc_apenas_formas_puras": False,
        "rc_tempo_render": 0.0,
        "rc_transform_log": [],
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def _aplicar_preset(nome_preset: str):
    cfg = PRESETS_CAMERA[nome_preset]
    st.session_state.rc_preset_atual = nome_preset
    st.session_state.rc_eye = list(cfg["eye"])
    st.session_state.rc_at = list(cfg["at"])
    st.session_state.rc_up = list(cfg["up"])
    st.session_state.rc_proj = cfg["proj"]
    st.session_state.rc_fov = float(cfg["fov"])
    st.session_state.rc_d = float(cfg["d"])
    st.session_state.rc_win = list(cfg["win"])


def _desenhar_mira_pick(img_pil: Image.Image, px: int, py: int) -> Image.Image:
    """Desenha uma mira técnica de alta precisão no pixel clicado."""
    img_marcada = img_pil.copy()
    draw = ImageDraw.Draw(img_marcada)
    r = 9
    cor_mira = (244, 63, 94)
    cor_borda = (255, 255, 255)
    draw.ellipse((px - r - 1, py - r - 1, px + r + 1, py + r + 1), outline=cor_borda, width=2)
    draw.ellipse((px - r, py - r, px + r, py + r), outline=cor_mira, width=2)
    draw.line((px - r - 5, py, px + r + 5, py), fill=cor_mira, width=1)
    draw.line((px, py - r - 5, px, py + r + 5), fill=cor_mira, width=1)
    return img_marcada


def _auditar_composicao_cena(renderer) -> dict:
    """Conta quantas primitivas na cena são Formas Puras Analíticas vs Malhas Poligonais."""
    prims = getattr(renderer, "primitivas", [])
    puras = []
    malhas = []
    for p in prims:
        eh_malha = "malha" in getattr(p, "tipo", "").lower() or hasattr(p, "tris")
        if eh_malha:
            malhas.append(p)
        else:
            puras.append(p)
    return {
        "total": len(prims),
        "puras": puras,
        "malhas": malhas,
        "qtd_puras": len(puras),
        "qtd_malhas": len(malhas),
    }


def _reconstruir_raio_pixel(px: int, py: int, W: int, H: int):
    """Reconstrói a origem O e direção unitária D do raio primário R(t) = O + t*D no espaço Mundo."""
    eye = np.asarray(st.session_state.rc_eye, dtype=np.float64)
    at = np.asarray(st.session_state.rc_at, dtype=np.float64)
    up = np.asarray(st.session_state.rc_up, dtype=np.float64)
    proj = st.session_state.rc_proj
    fov = float(st.session_state.rc_fov)

    zc = eye - at
    zc /= np.linalg.norm(zc) + 1e-12
    xc = np.cross(up, zc)
    if np.linalg.norm(xc) < 1e-8:
        xc = np.cross(np.array([0.0, 0.0, 1.0]), zc)
    xc /= np.linalg.norm(xc) + 1e-12
    yc = np.cross(zc, xc)
    yc /= np.linalg.norm(yc) + 1e-12
    R_cw = np.column_stack([xc, yc, zc])

    if proj == "perspectiva":
        d_focal = 1.0 / max(math.tan(math.radians(fov) * 0.5), 1e-4)
        xmin, xmax, ymin, ymax = -1.10, 1.10, -1.10, 1.10
    else:
        d_focal = 1.0
        xmin, xmax, ymin, ymax = st.session_state.rc_win

    u = xmin + (px + 0.5) * ((xmax - xmin) / W)
    v = ymax - (py + 0.5) * ((ymax - ymin) / H)

    if proj == "ortografica":
        O_cam = np.array([u, v, 0.0])
        D_cam = np.array([0.0, 0.0, -1.0])
    elif proj == "obliqua":
        O_cam = np.array([u, v, 0.0])
        ang = math.radians(45.0)
        D_cam = np.array([0.45 * math.cos(ang), 0.45 * math.sin(ang), -1.0])
        D_cam /= np.linalg.norm(D_cam)
    else:
        O_cam = np.zeros(3)
        D_cam = np.array([u, v, -d_focal])
        D_cam /= np.linalg.norm(D_cam)

    O_world = R_cw @ O_cam + eye
    D_world = R_cw @ D_cam
    D_world /= np.linalg.norm(D_world)
    return O_world, D_world


def _executar_pick_analitico(renderer, px: int, py: int, resolucao: int) -> dict:
    """
    Executa picking combinado: consulta o Pick Buffer e executa a auditoria
    analítica em tempo real da equação de interseção R(t) = O + t*D com a primitiva.
    """
    info = renderer.pick_pixel(px, py)
    O_w, D_w = _reconstruir_raio_pixel(px, py, resolucao, resolucao)
    info["raio_O"] = f"({O_w[0]:.2f}, {O_w[1]:.2f}, {O_w[2]:.2f})"
    info["raio_D"] = f"({D_w[0]:.3f}, {D_w[1]:.3f}, {D_w[2]:.3f})"

    if info.get("hit") and "pid" in info:
        prim = next((p for p in getattr(renderer, "primitivas", []) if p.pid == info["pid"]), None)
        if prim is not None:
            eh_malha = "malha" in getattr(prim, "tipo", "").lower() or hasattr(prim, "tris")
            info["eh_forma_pura"] = not eh_malha
            if hasattr(prim, "auditar_raio_unitario"):
                aud = prim.auditar_raio_unitario(O_w, D_w)
                info["equacao_implicita"] = aud["equacao"]
                info["parametros_puros"] = aud["parametros"]
                info["calculo_analitico"] = aud["detalhes_calculo"]
            else:
                # Fallback explicativo caso motor_ct ainda não tenha sido substituído por primitivas_puras.py
                info["equacao_implicita"] = _inferir_equacao_primitiva(prim)
                info["parametros_puros"] = _inferir_parametros_primitiva(prim)
                info["calculo_analitico"] = f"t = {info.get('distancia', 0.0):.4f} m via método analítico {prim.__class__.__name__}.intersectar()"
    return info


def _inferir_equacao_primitiva(prim) -> str:
    cls = prim.__class__.__name__
    if "Esfera" in cls:
        return "(x - cx)² + (y - cy)² + (z - cz)² - r² = 0"
    if "Cilindro" in cls or "Arco" in cls:
        return "(x - cx)² + (z - cz)² - r² = 0,  y ∈ [y₀, y₁]"
    if "Cone" in cls:
        return "(x - cx)² + (z - cz)² - (R/H)²·(y - y_ápice)² = 0"
    if "Caixa" in cls:
        return "∩_{i∈{x,y,z}} (bmin_i ≤ P_i ≤ bmax_i) [6 Planos Analíticos]"
    return "Malha Poligonal (Möller–Trumbore)"


def _inferir_parametros_primitiva(prim) -> dict:
    if hasattr(prim, "c") and hasattr(prim, "r"):
        return {"Centro C": f"({prim.c[0]:.2f}, {prim.c[1]:.2f}, {prim.c[2]:.2f})", "Raio r": f"{prim.r:.2f} m", "Vértices": "0 (Analítica)"}
    if hasattr(prim, "bmin") and hasattr(prim, "bmax"):
        return {"B_min": f"{np.round(prim.bmin, 2).tolist()}", "B_max": f"{np.round(prim.bmax, 2).tolist()}", "Vértices": "0 (Slab Analítico)"}
    if hasattr(prim, "cx") and hasattr(prim, "r"):
        return {"Eixo (cx, cz)": f"({prim.cx:.2f}, {prim.cz:.2f})", "Raio r": f"{prim.r:.2f} m", "Vértices": "0 (Analítica)"}
    return {"Triângulos": f"{len(getattr(prim, 'tris', []))}"}


def _executar_render_seguro(renderer, resolucao: int, modo_noite: bool):
    """Chama renderer.renderizar adaptando-se dinamicamente aos parâmetros suportados."""
    eye = tuple(st.session_state.rc_eye)
    at = tuple(st.session_state.rc_at)
    up = tuple(st.session_state.rc_up)
    proj = st.session_state.rc_proj
    fov = float(st.session_state.rc_fov)
    d = float(st.session_state.rc_d)
    xmin, xmax, ymin, ymax = st.session_state.rc_win

    # Se o usuário ativou o filtro "Somente Formas Puras (Ocultar Malhas)", filtra temporariamente
    prims_originais = getattr(renderer, "primitivas", None)
    if st.session_state.rc_apenas_formas_puras and prims_originais is not None:
        renderer.primitivas = [
            p for p in prims_originais
            if not ("malha" in getattr(p, "tipo", "").lower() or hasattr(p, "tris"))
        ]

    try:
        candidatos = {
            "eye": eye,
            "at": at,
            "up": up,
            "fov_deg": fov,
            "tipo_projecao": proj,
            "dist_focal": d,
            "d": d,
            "janela": (xmin, xmax, ymin, ymax),
            "xmin": xmin,
            "xmax": xmax,
            "ymin": ymin,
            "ymax": ymax,
            "ativar_sombras": st.session_state.rc_sombras,
            "max_profundidade": 1 if st.session_state.rc_reflexos else 0,
            "ativar_ambiente": st.session_state.rc_luz_amb,
            "ativar_pontual": st.session_state.rc_luz_pontual,
            "ativar_spots": st.session_state.rc_luz_spot,
            "ativar_sol": st.session_state.rc_luz_dir,
            "modo_noite": modo_noite,
            "ssaa": st.session_state.rc_ssaa,
        }

        sig = inspect.signature(renderer.renderizar)
        kwargs_validos = {k: v for k, v in candidatos.items() if k in sig.parameters}

        t0 = time.perf_counter()
        res = renderer.renderizar(**kwargs_validos)
        dt = time.perf_counter() - t0
        st.session_state.rc_tempo_render = dt
    finally:
        if prims_originais is not None:
            renderer.primitivas = prims_originais

    if isinstance(res, tuple):
        img_raw, legenda = res
    else:
        img_raw = res
        legenda = f"Bloco 734 ({resolucao}×{resolucao}) • {proj.upper()} • Eye={eye} • d={d:.2f}"

    if img_raw.dtype != np.uint8:
        img_uint8 = np.clip(img_raw * 255.0, 0, 255).astype(np.uint8)
    else:
        img_uint8 = img_raw

    st.session_state.ultima_img_arr = img_uint8
    st.session_state.ultima_legenda = legenda


def _aplicar_transformacao_motor(renderer, info_pick, tipo: str, params: dict):
    """Aplica transformações e registra a matriz/operação aplicada."""
    obj_id = info_pick.get("id") or info_pick.get("objeto_id") or info_pick.get("nome", "Cena")
    registo = f"[{tipo}] em '{obj_id}': {params}"
    st.session_state.rc_transform_log.insert(0, registo)

    if hasattr(renderer, "transformar_objeto"):
        try:
            renderer.transformar_objeto(obj_id=obj_id, tipo=tipo, **params)
            return True
        except Exception as e:
            st.warning(f"Transformação registada no inspetor (motor: {e}).")
    return False


# ==============================================================================
# FUNÇÃO PRINCIPAL DA ABA 2 — RENDERIZADOR RAY CASTING & PICKING
# ==============================================================================
def render_aba_raycasting(modo_noite: bool = False):
    """Renderiza o Workbench completo de Ray Casting (500x500+) & Auditoria de Formas Puras."""
    _init_rc_state()
    st.markdown(CSS_WORKBENCH, unsafe_allow_html=True)

    resolucao = st.session_state.get("resolucao", 500)
    renderer = st.session_state.renderer
    auditoria = _auditar_composicao_cena(renderer)

    # --------------------------------------------------------------------------
    # BARRA SUPERIOR DE AUDITORIA FORMAS PURAS + PRESETS DE DEMONSTRAÇÃO
    # --------------------------------------------------------------------------
    st.markdown(
        f"""
        <div class="rc-card" style="padding: 10px 14px;">
            <div class="rc-card-header" style="margin-bottom:6px;">
                <span>📐 Motor Analítico de Formas Puras & Presets de Câmera</span>
                <div>
                    <span class="rc-badge rc-badge-ok">✓ {auditoria['qtd_puras']} Formas Puras Analíticas (0 vértices)</span>
                    <span class="rc-badge rc-badge-warn" style="margin-left:6px;">{auditoria['qtd_malhas']} Malhas Poligonais</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cols_presets = st.columns(len(PRESETS_CAMERA))
    labels_curtos = ["2 PF (Padrão)", "1 PF (Frontal)", "3+ PF (Aéreo)", "Ortográfica", "Oblíqua", "Spots / Fonte"]
    for idx, (nome_p, label_curto) in enumerate(zip(PRESETS_CAMERA.keys(), labels_curtos)):
        ativo = st.session_state.rc_preset_atual == nome_p
        if cols_presets[idx].button(
            label_curto,
            key=f"btn_preset_{idx}",
            type="primary" if ativo else "secondary",
            use_container_width=True,
        ):
            _aplicar_preset(nome_p)
            _executar_render_seguro(renderer, resolucao, modo_noite)
            st.rerun()

    st.caption(f"ℹ️ **Enquadramento ativo:** {PRESETS_CAMERA[st.session_state.rc_preset_atual]['desc']}")

    # --------------------------------------------------------------------------
    # LAYOUT EM 3 COLUNAS: [CÂMERA & LUZES] | [VIEWPORT 500x500] | [PICKING & PROVA ANALÍTICA]
    # --------------------------------------------------------------------------
    col_cam, col_view, col_insp = st.columns([1.15, 1.85, 1.35], gap="medium")

    # ==========================================================================
    # COLUNA 1: PARÂMETROS DE CÂMERA, JANELA DE VISÃO E FONTES LUMINOSAS
    # ==========================================================================
    with col_cam:
        st.markdown(
            """
            <div class="rc-card">
                <div class="rc-card-header">
                    <span>📷 Câmera & Janela</span>
                    <span class="rc-badge">Req. 2 & 3</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.expander("📍 Eye, At & Up (Orientação)", expanded=True):
            st.markdown("**Posição da Câmera (Eye):**")
            ce1, ce2, ce3 = st.columns(3)
            st.session_state.rc_eye[0] = ce1.number_input("Eye X", value=float(st.session_state.rc_eye[0]), step=1.0, key="in_ex")
            st.session_state.rc_eye[1] = ce2.number_input("Eye Y", value=float(st.session_state.rc_eye[1]), step=0.5, key="in_ey")
            st.session_state.rc_eye[2] = ce3.number_input("Eye Z", value=float(st.session_state.rc_eye[2]), step=1.0, key="in_ez")

            st.markdown("**Ponto de Visada (At):**")
            ca1, ca2, ca3 = st.columns(3)
            st.session_state.rc_at[0] = ca1.number_input("At X", value=float(st.session_state.rc_at[0]), step=1.0, key="in_ax")
            st.session_state.rc_at[1] = ca2.number_input("At Y", value=float(st.session_state.rc_at[1]), step=0.5, key="in_ay")
            st.session_state.rc_at[2] = ca3.number_input("At Z", value=float(st.session_state.rc_at[2]), step=1.0, key="in_az")

            st.markdown("**Vetor Vertical (Up):**")
            cu1, cu2, cu3 = st.columns(3)
            st.session_state.rc_up[0] = cu1.number_input("Up X", value=float(st.session_state.rc_up[0]), step=0.1, format="%.2f", key="in_ux")
            st.session_state.rc_up[1] = cu2.number_input("Up Y", value=float(st.session_state.rc_up[1]), step=0.1, format="%.2f", key="in_uy")
            st.session_state.rc_up[2] = cu3.number_input("Up Z", value=float(st.session_state.rc_up[2]), step=0.1, format="%.2f", key="in_uz")

        with st.expander("🔭 Projeção, Dist. Focal (d) & Janela", expanded=True):
            opcoes_proj = ["perspectiva", "ortografica", "obliqua"]
            idx_proj = opcoes_proj.index(st.session_state.rc_proj) if st.session_state.rc_proj in opcoes_proj else 0
            st.session_state.rc_proj = st.selectbox("Projeção:", opcoes_proj, index=idx_proj, key="sel_proj")

            cd1, cd2 = st.columns(2)
            st.session_state.rc_d = cd1.number_input(
                "Dist. Focal (d)", min_value=0.1, max_value=20.0, value=float(st.session_state.rc_d), step=0.1, key="in_d"
            )
            st.session_state.rc_fov = cd2.number_input(
                "FOV (°)", min_value=15.0, max_value=110.0, value=float(st.session_state.rc_fov), step=5.0, key="in_fov"
            )

            st.markdown("**Janela de Câmera ($x_{min}, x_{max}, y_{min}, y_{max}$):**")
            cw1, cw2 = st.columns(2)
            st.session_state.rc_win[0] = cw1.number_input("x_min", value=float(st.session_state.rc_win[0]), step=0.1, format="%.3f", key="in_xmin")
            st.session_state.rc_win[1] = cw2.number_input("x_max", value=float(st.session_state.rc_win[1]), step=0.1, format="%.3f", key="in_xmax")
            cw3, cw4 = st.columns(2)
            st.session_state.rc_win[2] = cw3.number_input("y_min", value=float(st.session_state.rc_win[2]), step=0.1, format="%.3f", key="in_ymin")
            st.session_state.rc_win[3] = cw4.number_input("y_max", value=float(st.session_state.rc_win[3]), step=0.1, format="%.3f", key="in_ymax")

            cz1, cz2 = st.columns(2)
            if cz1.button("🔍+ Zoom In", use_container_width=True):
                st.session_state.rc_fov = max(15.0, st.session_state.rc_fov - 8.0)
                st.session_state.rc_win = [round(v * 0.8, 3) for v in st.session_state.rc_win]
                _executar_render_seguro(renderer, resolucao, modo_noite)
                st.rerun()
            if cz2.button("🔍- Zoom Out", use_container_width=True):
                st.session_state.rc_fov = min(110.0, st.session_state.rc_fov + 8.0)
                st.session_state.rc_win = [round(v * 1.25, 3) for v in st.session_state.rc_win]
                _executar_render_seguro(renderer, resolucao, modo_noite)
                st.rerun()

        with st.expander("💡 Luzes & Filtro Formas Puras", expanded=True):
            st.session_state.rc_apenas_formas_puras = st.checkbox(
                "🔷 Renderizar SOMENTE Formas Puras (Ocultar Malhas)",
                value=st.session_state.rc_apenas_formas_puras,
                help="Oculta a escultura, o abrigo cisalhado e os painéis solares para provar que toda a arquitetura e vegetação são 100% analíticas.",
            )
            cl1, cl2 = st.columns(2)
            st.session_state.rc_luz_amb = cl1.checkbox("Ambiente", value=st.session_state.rc_luz_amb)
            st.session_state.rc_luz_pontual = cl2.checkbox("Pontual", value=st.session_state.rc_luz_pontual)
            cl3, cl4 = st.columns(2)
            st.session_state.rc_luz_spot = cl3.checkbox("Spot (+1.0)", value=st.session_state.rc_luz_spot)
            st.session_state.rc_luz_dir = cl4.checkbox("Direcional (+0.5)", value=st.session_state.rc_luz_dir)
            st.session_state.rc_sombras = st.checkbox("🌑 Sombras (Shadow Rays)", value=st.session_state.rc_sombras)
            st.session_state.rc_reflexos = st.checkbox("🪞 Reflexão Especular", value=st.session_state.rc_reflexos)
            st.session_state.rc_ssaa = st.checkbox("✨ Anti-Aliasing (SSAA 2x)", value=st.session_state.rc_ssaa)

    # ==========================================================================
    # COLUNA 2: VIEWPORT DE RENDERIZAÇÃO RAY CASTING (500×500+)
    # ==========================================================================
    with col_view:
        st.markdown(
            f"""
            <div class="rc-card" style="margin-bottom:8px;">
                <div class="rc-card-header" style="margin-bottom:0;">
                    <span>🖼️ Viewport Ray Casting Analítico</span>
                    <span class="rc-badge rc-badge-ok">{resolucao} × {resolucao} px</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        cb1, cb2 = st.columns([2, 1])
        btn_render = cb1.button("🚀 Renderizar Cena (Ray Casting)", type="primary", use_container_width=True)
        if resolucao < 500:
            cb2.warning("⚠️ Use ≥ 500px.")
        else:
            cb2.success("✓ ≥ 500×500 px")

        if btn_render or st.session_state.ultima_img_arr is None:
            with st.spinner(f"Traçando {resolucao * resolucao:,} raios analíticos..."):
                _executar_render_seguro(renderer, resolucao, modo_noite)

        if st.session_state.ultima_img_arr is not None:
            img_pil = Image.fromarray(st.session_state.ultima_img_arr)

            coord_atual = st.session_state.ultima_coord_clicada
            if coord_atual is not None:
                px_m, py_m = coord_atual
                if 0 <= px_m < img_pil.width and 0 <= py_m < img_pil.height:
                    img_exibicao = _desenhar_mira_pick(img_pil, px_m, py_m)
                else:
                    img_exibicao = img_pil
            else:
                img_exibicao = img_pil

            if TEM_IMG_COORDS:
                coords = streamlit_image_coordinates(img_exibicao, key="rc_workbench_canvas")
                if coords is not None:
                    cx, cy = int(coords["x"]), int(coords["y"])
                    if st.session_state.ultima_coord_clicada != (cx, cy):
                        st.session_state.ultima_coord_clicada = (cx, cy)
                        st.session_state.ultimo_pick_info = _executar_pick_analitico(renderer, cx, cy, resolucao)
                        st.rerun()
            else:
                st.image(img_exibicao, caption=st.session_state.ultima_legenda, use_container_width=True)

            coord_str = f"({coord_atual[0]}, {coord_atual[1]})" if coord_atual else "Clique na imagem"
            st.markdown(
                f"""
                <div class="rc-telemetry">
                    <span>Resolução: <b>{resolucao}×{resolucao}</b></span>
                    <span>Tempo: <b>{st.session_state.rc_tempo_render:.2f}s</b></span>
                    <span>Modo: <b>{'SÓ FORMAS PURAS' if st.session_state.rc_apenas_formas_puras else 'COMPLETO'}</b></span>
                    <span>Pick: <b>{coord_str}</b></span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            buf = io.BytesIO()
            img_pil.save(buf, format="PNG")
            st.download_button(
                "💾 Exportar Imagem PNG (Sem Mira)",
                data=buf.getvalue(),
                file_name=f"bloco734_raycasting_{resolucao}x{resolucao}.png",
                mime="image/png",
                use_container_width=True,
            )

    # ==========================================================================
    # COLUNA 3: INSPETOR DE PICKING & PROVA MATEMÁTICA DA FORMA PURA
    # ==========================================================================
    with col_insp:
        st.markdown(
            """
            <div class="rc-card">
                <div class="rc-card-header">
                    <span>🎯 Inspetor Analítico (Picking)</span>
                    <span class="rc-badge">Ray-Primitive</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.expander("⌨️ Picking por Coordenada (X, Y)", expanded=False):
            cp1, cp2 = st.columns(2)
            px_in = cp1.number_input("Pixel X", 0, resolucao - 1, resolucao // 2, key="pick_x_in")
            py_in = cp2.number_input("Pixel Y", 0, resolucao - 1, resolucao // 2, key="pick_y_in")
            if st.button("🔍 Executar Pick Analítico(X, Y)", use_container_width=True):
                st.session_state.ultima_coord_clicada = (int(px_in), int(py_in))
                st.session_state.ultimo_pick_info = _executar_pick_analitico(renderer, int(px_in), int(py_in), resolucao)
                st.rerun()

        info = st.session_state.ultimo_pick_info
        if info is None:
            st.info("👆 Clique sobre qualquer objeto na imagem ao lado para provar que sua interseção com o raio R(t) = O + t·D é calculada por equação analítica pura.")
        elif not info.get("hit", False):
            st.warning(f"**Céu / Horizonte:** {info.get('descricao', 'O raio não interceptou nenhum objeto.')}")
        else:
            eh_pura = info.get("eh_forma_pura", True)
            badge_tipo = (
                '<span class="rc-badge rc-badge-ok">✓ FORMA PURA ANALÍTICA (0 MESH)</span>'
                if eh_pura
                else '<span class="rc-badge rc-badge-warn">⚠️ MALHA POLIGONAL (3 OBJETOS DE BÔNUS)</span>'
            )

            st.markdown(
                f"""
                <div class="rc-card" style="border-left: 4px solid {'#10b981' if eh_pura else '#f59e0b'};">
                    <div style="margin-bottom:6px;">{badge_tipo}</div>
                    <div style="font-weight:700; color:#38bdf8; font-size:0.95rem; margin-bottom:6px;">
                        {info.get('nome', 'Objeto')}
                    </div>
                    <div class="rc-kv"><span>Primitiva:</span><span>{info.get('tipo_primitiva', '-')}</span></div>
                    <div class="rc-kv"><span>Origem Raio O:</span><span>{info.get('raio_O', '-')}</span></div>
                    <div class="rc-kv"><span>Direção Raio D:</span><span>{info.get('raio_D', '-')}</span></div>
                    <div class="rc-kv"><span>Raiz t (Distância):</span><span>{info.get('distancia', 0.0):.4f} m</span></div>
                    <div class="rc-kv"><span>Impacto P = O+tD:</span><span>{info.get('ponto_world', '-')}</span></div>
                    <div class="rc-kv"><span>Normal Analítica N:</span><span>{info.get('normal_world', '-')}</span></div>
                    <div class="rc-kv"><span>Material:</span><span>{info.get('material', '-')}</span></div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Caixa de Prova Matemática da Equação Implícita & Coeficientes
            eq_txt = info.get("equacao_implicita", "-")
            calc_txt = info.get("calculo_analitico", "-")
            params_puros = info.get("parametros_puros", {})
            params_html = "".join(
                f"<div style='margin-top:3px;'>• <b>{k}:</b> {v}</div>" for k, v in params_puros.items()
            )
            st.markdown(
                f"""
                <div class="rc-math-box">
                    <div style="color:#38bdf8; font-weight:700; margin-bottom:4px;">📐 Prova Analítica R(t) ∩ Superfície:</div>
                    <div><b>Equação:</b> {eq_txt}</div>
                    {params_html}
                    <div style="margin-top:5px; color:#6ee7b7;"><b>Cálculo:</b> {calc_txt}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # Auditoria da Lista Completa de Primitivas da Cena
        with st.expander(f"📋 Inventário da Cena ({auditoria['qtd_puras']} Puras / {auditoria['qtd_malhas']} Malhas)", expanded=False):
            st.markdown("**Formas Puras Analíticas (Sem vértices/triângulos):**")
            for p in auditoria["puras"]:
                st.caption(f"• `#{p.pid}` **{p.nome}** — `{p.tipo}`")
            st.markdown("**Objetos em Malha Triangular (Möller–Trumbore):**")
            for m in auditoria["malhas"]:
                st.caption(f"• `#{m.pid}` **{m.nome}** — `{len(getattr(m, 'tris', []))} triângulos`")

        # Transformações Geométricas
        with st.expander("🛠️ Aplicar Transformação no Objeto", expanded=False):
            tipo_tr = st.selectbox(
                "Operação:",
                [
                    "Translação (tx, ty, tz)",
                    "Rotação Eixo Principal (X, Y ou Z)",
                    "Rotação Eixo Arbitrário (Quatérnios)",
                    "Escala (sx, sy, sz)",
                    "Cisalhamento (+0.5)",
                    "Espelho em Plano Arbitrário (+0.5)",
                ],
                key="sel_tr_tipo",
            )
            params_tr = {}
            if "Translação" in tipo_tr or "Escala" in tipo_tr:
                val_padrao = 1.0 if "Escala" in tipo_tr else 0.5
                t1, t2, t3 = st.columns(3)
                params_tr["x"] = t1.number_input("X", value=val_padrao, step=0.25, key="tr_x")
                params_tr["y"] = t2.number_input("Y", value=val_padrao, step=0.25, key="tr_y")
                params_tr["z"] = t3.number_input("Z", value=val_padrao, step=0.25, key="tr_z")
            elif "Eixo Principal" in tipo_tr:
                eixo_p = st.selectbox("Eixo:", ["X", "Y", "Z"], index=1, key="tr_eixo_p")
                ang_p = st.slider("Ângulo (°):", -180, 180, 30, key="tr_ang_p")
                params_tr = {"eixo": eixo_p, "angulo_deg": ang_p}
            elif "Eixo Arbitrário" in tipo_tr:
                u1, u2, u3 = st.columns(3)
                ux = u1.number_input("ux", value=1.0, step=0.1, key="tr_ux")
                uy = u2.number_input("uy", value=1.0, step=0.1, key="tr_uy")
                uz = u3.number_input("uz", value=0.0, step=0.1, key="tr_uz")
                ang_a = st.slider("Ângulo θ (°):", -180, 180, 45, key="tr_ang_a")
                params_tr = {"eixo": (ux, uy, uz), "angulo_deg": ang_a, "metodo": "quaternion"}

            if st.button("✅ Aplicar & Re-renderizar", use_container_width=True):
                alvo = info if (info and info.get("hit")) else {"nome": "Cena"}
                _aplicar_transformacao_motor(renderer, alvo, tipo_tr, params_tr)
                _executar_render_seguro(renderer, resolucao, modo_noite)
                st.rerun()
