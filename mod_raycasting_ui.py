import io
import time
import inspect
import numpy as np
from PIL import Image, ImageDraw
import streamlit as st

try:
    from streamlit_image_coordinates import streamlit_image_coordinates
    TEM_IMG_COORDS = True
except ImportError:
    TEM_IMG_COORDS = False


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
        "desc": "Enquadramento próximo das primitivas (esfera, cilindro, cone, malha), texturas, reflexos e luzes Spot.",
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
        "rc_win": [-0.414, 0.414, -0.414, 0.414],  # xmin, xmax, ymin, ymax
        "rc_luz_amb": True,
        "rc_luz_pontual": True,
        "rc_luz_spot": True,
        "rc_luz_dir": True,
        "rc_sombras": True,
        "rc_reflexos": True,
        "rc_ssaa": False,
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
    cor_mira = (244, 63, 94)  # Vermelho coral técnico
    cor_borda = (255, 255, 255)
    draw.ellipse((px - r - 1, py - r - 1, px + r + 1, py + r + 1), outline=cor_borda, width=2)
    draw.ellipse((px - r, py - r, px + r, py + r), outline=cor_mira, width=2)
    draw.line((px - r - 5, py, px + r + 5, py), fill=cor_mira, width=1)
    draw.line((px, py - r - 5, px, py + r + 5), fill=cor_mira, width=1)
    return img_marcada


def _executar_render_seguro(renderer, resolucao: int, modo_noite: bool):
    """Chama renderer.renderizar adaptando-se dinamicamente aos parâmetros suportados."""
    eye = tuple(st.session_state.rc_eye)
    at = tuple(st.session_state.rc_at)
    up = tuple(st.session_state.rc_up)
    proj = st.session_state.rc_proj
    fov = float(st.session_state.rc_fov)
    d = float(st.session_state.rc_d)
    xmin, xmax, ymin, ymax = st.session_state.rc_win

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

    if isinstance(res, tuple):
        img_raw, legenda = res
    else:
        img_raw = res
        legenda = (
            f"Bloco 734 ({resolucao}×{resolucao}) • {proj.upper()} • "
            f"Eye={eye} • d={d:.2f}"
        )

    if img_raw.dtype != np.uint8:
        img_uint8 = np.clip(img_raw * 255.0, 0, 255).astype(np.uint8)
    else:
        img_uint8 = img_raw

    st.session_state.ultima_img_arr = img_uint8
    st.session_state.ultima_legenda = legenda


def _aplicar_transformacao_motor(renderer, info_pick, tipo: str, params: dict):
    """
    Aplica transformações (Translação, Rotação Eixo/Arbitrária, Escala,
    Cisalhamento, Espelho Plano) se o motor expuser métodos de cena, e regista
    a matriz/operação aplicada para demonstração acadêmica.
    """
    obj_id = info_pick.get("id") or info_pick.get("objeto_id") or info_pick.get("nome", "Cena")
    registo = f"[{tipo}] em '{obj_id}': {params}"
    st.session_state.rc_transform_log.insert(0, registo)

    # Tenta delegar ao motor_ct caso possua método transformar_objeto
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
    """Renderiza o Workbench completo de Ray Casting (500x500+) & Picking."""
    _init_rc_state()
    st.markdown(CSS_WORKBENCH, unsafe_allow_html=True)

    resolucao = st.session_state.get("resolucao", 500)
    renderer = st.session_state.renderer

    # --------------------------------------------------------------------------
    # BARRA SUPERIOR DE PRESETS DE DEMONSTRAÇÃO (1 PF, 2 PF, 3+ PF, ORTO, OBLÍQUA)
    # --------------------------------------------------------------------------
    st.markdown(
        """
        <div class="rc-card" style="padding: 10px 14px;">
            <div class="rc-card-header" style="margin-bottom:6px;">
                <span>🎬 Presets de Câmera & Projeções (Demonstração Rápida)</span>
                <span class="rc-badge rc-badge-ok">1º Octante (X, Y, Z ≥ 0)</span>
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
    # LAYOUT EM 3 COLUNAS: [CÂMERA & LUZES] | [VIEWPORT 500x500] | [PICKING & TRANSF.]
    # --------------------------------------------------------------------------
    col_cam, col_view, col_insp = st.columns([1.15, 1.9, 1.25], gap="medium")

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

            # Botões diretos de Zoom In / Zoom Out (Req. 3.1.1.1 e 3.1.1.2)
            cz1, cz2 = st.columns(2)
            if cz1.button("🔍+ Zoom In", use_container_width=True, help="Diminui o campo de visão / janela"):
                st.session_state.rc_fov = max(15.0, st.session_state.rc_fov - 8.0)
                st.session_state.rc_win = [round(v * 0.8, 3) for v in st.session_state.rc_win]
                _executar_render_seguro(renderer, resolucao, modo_noite)
                st.rerun()
            if cz2.button("🔍- Zoom Out", use_container_width=True, help="Aumenta o campo de visão / janela"):
                st.session_state.rc_fov = min(110.0, st.session_state.rc_fov + 8.0)
                st.session_state.rc_win = [round(v * 1.25, 3) for v in st.session_state.rc_win]
                _executar_render_seguro(renderer, resolucao, modo_noite)
                st.rerun()

        with st.expander("💡 Fontes Luminosas & Sombras", expanded=True):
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
                    <span>🖼️ Viewport Ray Casting</span>
                    <span class="rc-badge rc-badge-ok">{resolucao} × {resolucao} px</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        cb1, cb2 = st.columns([2, 1])
        btn_render = cb1.button("🚀 Renderizar Cena (Ray Casting)", type="primary", use_container_width=True)
        if resolucao < 500:
            cb2.warning("⚠️ Use ≥ 500px na barra lateral para a rubrica.")
        else:
            cb2.success("✓ ≥ 500×500 px")

        if btn_render or st.session_state.ultima_img_arr is None:
            with st.spinner(f"Traçando {resolucao * resolucao:,} raios primários..."):
                _executar_render_seguro(renderer, resolucao, modo_noite)

        if st.session_state.ultima_img_arr is not None:
            img_pil = Image.fromarray(st.session_state.ultima_img_arr)

            # Desenha mira visual se já houve picking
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
                        st.session_state.ultimo_pick_info = renderer.pick_pixel(cx, cy)
                        st.rerun()
            else:
                st.image(img_exibicao, caption=st.session_state.ultima_legenda, use_container_width=True)

            # Barra de telemetria técnica
            coord_str = f"({coord_atual[0]}, {coord_atual[1]})" if coord_atual else "Clique na imagem"
            st.markdown(
                f"""
                <div class="rc-telemetry">
                    <span>Resolução: <b>{resolucao}×{resolucao}</b></span>
                    <span>Tempo: <b>{st.session_state.rc_tempo_render:.2f}s</b></span>
                    <span>Projeção: <b>{st.session_state.rc_proj.upper()}</b></span>
                    <span>Pick Pixel: <b>{coord_str}</b></span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Exportação PNG limpa (sem a mira de debug)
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
    # COLUNA 3: INSPETOR DE PICKING & TRANSFORMAÇÕES GEOMÉTRICAS
    # ==========================================================================
    with col_insp:
        st.markdown(
            """
            <div class="rc-card">
                <div class="rc-card-header">
                    <span>🎯 Inspetor de Picking</span>
                    <span class="rc-badge">Req. 1.3 & 5.1</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Picking manual por coordenada
        with st.expander("⌨️ Picking por Coordenada (X, Y)", expanded=False):
            cp1, cp2 = st.columns(2)
            px_in = cp1.number_input("Pixel X", 0, resolucao - 1, resolucao // 2, key="pick_x_in")
            py_in = cp2.number_input("Pixel Y", 0, resolucao - 1, resolucao // 2, key="pick_y_in")
            if st.button("🔍 Executar Pick(X, Y)", use_container_width=True):
                st.session_state.ultima_coord_clicada = (int(px_in), int(py_in))
                st.session_state.ultimo_pick_info = renderer.pick_pixel(int(px_in), int(py_in))
                st.rerun()

        info = st.session_state.ultimo_pick_info
        if info is None:
            st.info("👆 Clique sobre qualquer objeto na imagem ao lado para inspecionar sua geometria, material e coordenadas no 1º octante.")
        elif not info.get("hit", False):
            st.warning(f"**Céu / Horizonte:** {info.get('descricao', 'O raio não interceptou nenhum objeto.')}")
        else:
            st.markdown(
                f"""
                <div class="rc-card" style="border-left: 4px solid #38bdf8;">
                    <div style="font-weight:700; color:#38bdf8; font-size:0.95rem; margin-bottom:6px;">
                        {info.get('nome', 'Objeto')}
                    </div>
                    <div class="rc-kv"><span>Primitiva:</span><span>{info.get('tipo_primitiva', '-')}</span></div>
                    <div class="rc-kv"><span>Grupo:</span><span>{info.get('grupo', '-')}</span></div>
                    <div class="rc-kv"><span>Material:</span><span>{info.get('material', '-')}</span></div>
                    <div class="rc-kv"><span>Distância (t):</span><span>{info.get('distancia', 0.0):.2f} m</span></div>
                    <div class="rc-kv"><span>Ponto (1º Oct.):</span><span>{info.get('ponto_world', '-')}</span></div>
                    <div class="rc-kv"><span>Normal N:</span><span>{info.get('normal_world', '-')}</span></div>
                    <div class="rc-kv"><span>Kd / Refl:</span><span>{info.get('kd', '-')} | R={info.get('refletividade', 0.0):.2f}</span></div>
                    <div style="font-size:0.78rem; color:#cbd5e1; margin-top:8px;">
                        <b>Transformação:</b> {info.get('transformacao', '-')}<br/>
                        <b>Detalhes:</b> {info.get('descricao', '-')}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # ----------------------------------------------------------------------
        # TRANSFORMAÇÕES GEOMÉTRICAS (Req. 1.4: Translação, Rotação, Escala,
        # Eixo Arbitrário [Quatérnio/Base], Cisalhamento +0.5, Espelho +0.5)
        # ----------------------------------------------------------------------
        st.markdown(
            """
            <div class="rc-card" style="margin-top:8px;">
                <div class="rc-card-header">
                    <span>🔄 Transformações (Req. 1.4)</span>
                    <span class="rc-badge">+1.0 Bônus</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.expander("🛠️ Aplicar Transformação no Objeto", expanded=False):
            tipo_tr = st.selectbox(
                "Operação:",
                [
                    "Translação (tx, ty, tz)",
                    "Rotação Eixo Principal (X, Y ou Z)",
                    "Rotação Eixo Arbitrário (Quatérnios)",
                    "Rotação Eixo Arbitrário (Mudança de Base)",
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
                st.caption("Vetor diretor do eixo arbitrário $\\vec{u} = (u_x, u_y, u_z)$:")
                u1, u2, u3 = st.columns(3)
                ux = u1.number_input("ux", value=1.0, step=0.1, key="tr_ux")
                uy = u2.number_input("uy", value=1.0, step=0.1, key="tr_uy")
                uz = u3.number_input("uz", value=0.0, step=0.1, key="tr_uz")
                ang_a = st.slider("Ângulo θ (°):", -180, 180, 45, key="tr_ang_a")
                metodo = "quaternion" if "Quatérnios" in tipo_tr else "mudanca_base"
                params_tr = {"eixo": (ux, uy, uz), "angulo_deg": ang_a, "metodo": metodo}

            elif "Cisalhamento" in tipo_tr:
                sh1, sh2 = st.columns(2)
                params_tr["sh_xy"] = sh1.number_input("sh_xy", value=0.3, step=0.1, key="tr_shxy")
                params_tr["sh_xz"] = sh2.number_input("sh_xz", value=0.0, step=0.1, key="tr_shxz")

            elif "Espelho" in tipo_tr:
                st.caption("Plano refletor: ponto $P_0$ e normal $\\vec{n}$:")
                p1, p2, p3 = st.columns(3)
                px0 = p1.number_input("P0.x", value=25.0, step=1.0, key="tr_px0")
                py0 = p2.number_input("P0.y", value=0.0, step=1.0, key="tr_py0")
                pz0 = p3.number_input("P0.z", value=20.0, step=1.0, key="tr_pz0")
                n1, n2, n3 = st.columns(3)
                nx0 = n1.number_input("nx", value=1.0, step=0.1, key="tr_nx0")
                ny0 = n2.number_input("ny", value=0.0, step=0.1, key="tr_ny0")
                nz0 = n3.number_input("nz", value=0.0, step=0.1, key="tr_nz0")
                params_tr = {"ponto_plano": (px0, py0, pz0), "normal_plano": (nx0, ny0, nz0)}

            if st.button("✅ Aplicar & Re-renderizar", use_container_width=True):
                alvo = info if (info and info.get("hit")) else {"nome": "Escultura Cinética"}
                _aplicar_transformacao_motor(renderer, alvo, tipo_tr, params_tr)
                _executar_render_seguro(renderer, resolucao, modo_noite)
                st.rerun()

            if st.session_state.rc_transform_log:
                st.markdown("**Histórico de Transformações Aplicadas:**")
                for item_log in st.session_state.rc_transform_log[:4]:
                    st.caption(f"• {item_log}")
