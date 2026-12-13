import io
import numpy as np
from PIL import Image
import streamlit as st
import streamlit.components.v1 as components

from motor_ct import RenderizadorCT, construir_Mwc
from mod_praca import get_js_praca
from mod_biofilia import get_js_biofilia
from mod_estadio import get_js_estadio, render_arena_campus
from mod_camera_mobile import get_js_camera_mobile
from mod_cena_base import get_html_cena_base
from mod_ui_mobile import get_css_mobile_iframe
from mod_hud_contextual import get_js_hud_contextual

try:
    from streamlit_image_coordinates import streamlit_image_coordinates
    TEM_IMG_COORDS = True
except ImportError:
    TEM_IMG_COORDS = False


# ==============================================================================
# CONFIGURAÇÃO DA PÁGINA & ESTILO GLOBAL
# ==============================================================================
st.set_page_config(
    page_title="Bloco 734 (CT/UFC) — Ray Casting & Campus 3D Interativo",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
    .block-container {
        padding-top: 1.0rem;
        padding-bottom: 1.4rem;
    }
    .stTabs [data-baseweb="tab-list"] { gap: 8px; }
    .stTabs [data-baseweb="tab"] {
        background-color: #111827;
        color: #e5e7eb;
        border-radius: 8px 8px 0 0;
        padding: 8px 18px;
        font-weight: 600;
    }
    .stTabs [aria-selected="true"] {
        background-color: #2563eb !important;
        color: #ffffff !important;
    }
    .pick-banner {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
        border: 1px solid #38bdf8;
        border-left: 5px solid #38bdf8;
        border-radius: 10px;
        padding: 12px 16px;
        margin: 8px 0 12px 0;
        color: #f8fafc;
        box-shadow: 0 8px 24px rgba(2, 6, 23, 0.35);
    }
    .pick-banner-title {
        font-size: 1.02rem;
        font-weight: 700;
        color: #38bdf8;
        margin-bottom: 4px;
    }
    .pick-banner-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(195px, 1fr));
        gap: 6px 14px;
        font-size: 0.85rem;
        color: #cbd5e1;
        margin-top: 6px;
    }
    .pick-banner-desc {
        font-size: 0.86rem;
        color: #e2e8f0;
        margin-top: 6px;
        padding-top: 6px;
        border-top: 1px solid rgba(148, 163, 184, 0.25);
    }
            @media (pointer: coarse), (max-width: 900px) {
      /* ===== Joystick grande ===== */
      #stick-walk {
        width: 140px !important; height: 140px !important;
        left: 18px !important; bottom: 82px !important;
        border-width: 3px !important;
        background: rgba(15,23,42,0.62) !important;
      }
      #stick-walk .knob {
        width: 56px !important; height: 56px !important;
        left: 42px !important; top: 42px !important;
      }

      /* ===== Esconder botões que NÃO são essenciais no mobile ===== */
      #btn-vp, #btn-iso,
      #btn-dance, #btn-lantern,
      #btn-creto, #btn-climb, #btn-photo,
      #btn-grab-mobile { display: none !important; }

      /* ===== Botões principais fixos: Jump + Attack ===== */
      #hud-bottom-right {
        gap: 14px !important;
        max-width: none !important;
        right: 18px !important; bottom: 20px !important;
        flex-wrap: nowrap !important;
      }

      #btn-jump, #btn-attack {
        width: 76px !important; height: 76px !important;
        border-radius: 50% !important;
        font-size: 26px !important;
        padding: 0 !important;
        display: inline-flex !important;
        align-items: center !important; justify-content: center !important;
        box-shadow: 0 6px 20px rgba(0,0,0,0.55) !important;
      }
      #btn-jump   { background: rgba(30, 41, 59, 0.92) !important; border: 2px solid #93c5fd !important; }
      #btn-attack { background: rgba(124, 45, 18, 0.92) !important; border: 2px solid #fb923c !important; }

      /* ===== Botão contextual [E]: grande, acima dos fixos ===== */
      #btn-interact {
        position: fixed !important;
        right: 18px !important; bottom: 110px !important;
        width: 88px !important; height: 88px !important;
        border-radius: 50% !important;
        font-size: 30px !important;
        padding: 0 !important;
        display: inline-flex !important;
        align-items: center !important; justify-content: center !important;
        background: rgba(37, 99, 235, 0.92) !important;
        border: 3px solid #60a5fa !important;
        box-shadow: 0 6px 24px rgba(37, 99, 235, 0.6) !important;
        z-index: 30 !important;
        transition: transform 0.15s ease, box-shadow 0.15s ease !important;
      }
      #btn-interact:active {
        transform: scale(0.92) !important;
        box-shadow: 0 3px 12px rgba(37, 99, 235, 0.8) !important;
      }
      /* Quando NÃO há nada perto, o [E] fica esmaecido */
      body:not(.ctx-creto):not(.ctx-interact):not(.ctx-climb):not(.ctx-photo):not(.ctx-grab) #btn-interact {
        opacity: 0.35 !important;
        background: rgba(30, 41, 59, 0.85) !important;
        border-color: #475569 !important;
      }

      /* ===== HUD superior compacta (esconde badges menos úteis) ===== */
      #hud-top-left .hud-pill:first-child span:nth-child(n+5) { display: none !important; }
      #hud-top-left { transform: scale(0.88); transform-origin: top left; }
      #hud-top-right { transform: scale(0.82); transform-origin: top right; }

      /* ===== Botões superiores menores ===== */
      .hud-btn { padding: 6px 9px !important; font-size: 11px !important; }
    }
</style>
""",
    unsafe_allow_html=True,
)


# ==============================================================================
# GERENCIAMENTO DE ESTADO DA SESSÃO
# ==============================================================================
if "resolucao" not in st.session_state:
    st.session_state.resolucao = 500
if (
    "renderer" not in st.session_state
    or getattr(st.session_state.renderer, "VERSAO", 0) != getattr(RenderizadorCT, "VERSAO", 3)
    or st.session_state.renderer.W != st.session_state.resolucao
):
    st.session_state.renderer = RenderizadorCT(
        largura=st.session_state.resolucao, altura=st.session_state.resolucao
    )
if "ultima_img_arr" not in st.session_state:
    st.session_state.ultima_img_arr = None
if "ultima_legenda" not in st.session_state:
    st.session_state.ultima_legenda = ""
if "ultimo_pick_info" not in st.session_state:
    st.session_state.ultimo_pick_info = None
if "ultima_coord_clicada" not in st.session_state:
    st.session_state.ultima_coord_clicada = None


def renderizar_banner_pick(info, px=None, py=None):
    if not info:
        return
    if not info.get("hit", False):
        st.markdown(
            f"""
            <div class="pick-banner" style="border-left-color:#94a3b8; border-color:#475569;">
                <div class="pick-banner-title" style="color:#cbd5e1;">
                    🎯 Pixel ({px}, {py}) — {info.get('nome', 'Céu / Horizonte')}
                </div>
                <div class="pick-banner-desc">{info.get('descricao', '')}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    coord_txt = f"Pixel ({px}, {py}) • " if (px is not None and py is not None) else ""
    st.markdown(
        f"""
        <div class="pick-banner">
            <div class="pick-banner-title">
                🎯 {coord_txt}{info['nome']} <span style="font-size:0.8rem; color:#94a3b8;">[{info['tipo_primitiva']}]</span>
            </div>
            <div class="pick-banner-grid">
                <div><b>Grupo:</b> {info['grupo']}</div>
                <div><b>Material:</b> {info['material']}</div>
                <div><b>Distância (t):</b> {info['distancia']:.2f} m</div>
                <div><b>Ponto 3D (Mundo):</b> {info['ponto_world']}</div>
                <div><b>Normal N:</b> {info['normal_world']}</div>
                <div><b>Kd / Refl:</b> {info['kd']} | R={info['refletividade']:.2f}</div>
            </div>
            <div class="pick-banner-desc">
                <b>Transformação:</b> {info['transformacao']}<br/>
                <b>Descrição:</b> {info['descricao']}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ============================================================
    # INJEÇÃO DOS MÓDULOS (plugins) ANTES DE </body>
    # Eles rodam DEPOIS que a IIFE do jogo terminou, então window.CAMPUS
    # já existe. Cada módulo deve auto-registrar em window.CAMPUS.
    # ============================================================
    scripts_modulos = "\n".join([
        f"<script>\n{get_js_camera_mobile()}\n</script>" if "get_js_camera_mobile" in globals() else "",
        f"<script>\n{get_js_praca()}\n</script>" if get_js_praca else "",
        f"<script>\n{get_js_biofilia()}\n</script>" if get_js_biofilia else "",
        f"<script>\n{get_js_estadio()}\n</script>" if "get_js_estadio" in globals() else "",
    ])

    html_final = html_final.replace(
        "</body>",
        scripts_modulos + "\n</body>"
    )
    return html_final

# ==============================================================================
# INTERFACE STREAMLIT — CABEÇALHO & SIDEBAR
# ==============================================================================
st.title("🏛️ Bloco 734 (CT/UFC) — Ray Casting & Campus 3D Interativo")
st.caption(
    "Projeto de Computação Gráfica I • Primeiro Octante (X, Y, Z ≥ 0) • "
    "Modo Jogo 3D WebGL Interativo + Motor de Ray Casting 500×500 com Picking O(1)"
)

with st.sidebar:
    st.header("🎮 Configurações Gerais")
    modo_noite = st.toggle("🌙 Modo Noturno no Campus", value=False)
    ativar_sol = st.toggle("☀️ Luz Direcional (Sol)", value=True)
    ativar_spots = st.toggle("🔦 Holofotes / Spots", value=True)

    st.divider()
    st.header("📷 Câmera & Projeção (Ray Casting)")
    preset = st.selectbox(
        "Ponto de Vista / Enquadramento:",
        [
            "2 Pontos de Fuga — Visão Geral CT (Padrão)",
            "1 Ponto de Fuga — Fachada Frontal Alinhada",
            "3+ Pontos de Fuga — Plongée Aéreo",
            "Projeção Isométrica (Ortográfica)",
            "Projeção Oblíqua (Cavaleira 45°)",
            "Detalhe da Escultura & Fonte (Spots)",
            "Panorâmica Geral do Campus",
        ],
    )

    presets_cfg = {
        "2 Pontos de Fuga — Visão Geral CT (Padrão)": ((16.0, 2.5, 4.0), (26.0, 2.3, 19.0), "perspectiva", 45.0),
        "1 Ponto de Fuga — Fachada Frontal Alinhada": ((27.0, 2.3, 5.0), (27.0, 2.3, 25.0), "perspectiva", 45.0),
        "3+ Pontos de Fuga — Plongée Aéreo": ((10.0, 26.0, 2.0), (28.0, 2.0, 22.0), "perspectiva", 52.0),
        "Projeção Isométrica (Ortográfica)": ((4.0, 18.0, -2.0), (27.0, 2.5, 22.0), "ortografica", 42.0),
        "Projeção Oblíqua (Cavaleira 45°)": ((27.0, 3.0, 2.0), (27.0, 3.0, 24.0), "obliqua", 42.0),
        "Detalhe da Escultura & Fonte (Spots)": ((11.0, 3.2, 13.0), (19.0, 1.5, 22.5), "perspectiva", 45.0),
        "Panorâmica Geral do Campus": ((2.0, 15.0, -4.0), (28.0, 2.5, 23.0), "perspectiva", 50.0),
    }
    eye_def, at_def, proj_def, fov_def = presets_cfg[preset]

    with st.expander("Ajuste Fino de Eye / At / FOV", expanded=False):
        c1, c2, c3 = st.columns(3)
        ex = c1.number_input("Eye X", value=float(eye_def[0]), step=1.0)
        ey = c2.number_input("Eye Y", value=float(eye_def[1]), step=0.5)
        ez = c3.number_input("Eye Z", value=float(eye_def[2]), step=1.0)

        c4, c5, c6 = st.columns(3)
        ax = c4.number_input("At X", value=float(at_def[0]), step=1.0)
        ay = c5.number_input("At Y", value=float(at_def[1]), step=0.5)
        az = c6.number_input("At Z", value=float(at_def[2]), step=1.0)

        proj_tipo = st.selectbox(
            "Tipo de Projeção:",
            ["perspectiva", "ortografica", "obliqua"],
            index=["perspectiva", "ortografica", "obliqua"].index(proj_def),
        )
        fov_graus = st.slider("FOV / Escala:", 25, 80, int(fov_def))

    resolucao = st.select_slider(
        "Resolução Ray Casting (px):",
        options=[250, 350, 500],
        value=st.session_state.resolucao,
    )
    if resolucao != st.session_state.resolucao:
        st.session_state.resolucao = resolucao
        st.session_state.renderer = RenderizadorCT(largura=resolucao, altura=resolucao)
        st.session_state.ultima_img_arr = None
        st.session_state.ultimo_pick_info = None


# ==============================================================================
# ABAS PRINCIPAIS DA APLICAÇÃO
# ==============================================================================
aba_jogo, aba_ray, aba_matriz = st.tabs(
    [
        "🕹️ Modo Jogo 3D Interativo (WebGL)",
        "🖼️ Renderizador Ray Casting (500×500) & Picking",
        "📐 Matriz de Câmera (M_wc) & Documentação Técnica",
    ]
)

with aba_jogo:
    html_jogo = get_html_cena_base(
        modo_noite=modo_noite,
        ativar_sol=ativar_sol,
        ativar_spots=ativar_spots,
    )
    # 1. Injeta o CSS responsivo mobile dentro do iframe
    html_jogo = html_jogo.replace("__CSS_EXTRA__", get_css_mobile_iframe())

    # 2. Injeta o cérebro do botão contextual + módulos existentes
    scripts_modulos = "\n".join([
        f"<script>\n{get_js_hud_contextual()}\n</script>",
        f"<script>\n{get_js_camera_mobile()}\n</script>",
        f"<script>\n{get_js_praca()}\n</script>",
        f"<script>\n{get_js_biofilia()}\n</script>",
        f"<script>\n{get_js_estadio()}\n</script>",
    ])
    html_jogo = html_jogo.replace("__SCRIPTS_MODULOS__", scripts_modulos)

    components.html(html_jogo, height=680, scrolling=False)

with aba_ray:
    col_ctrl, col_view = st.columns([1, 2.2])
    with col_ctrl:
        st.subheader("⚙️ Pipeline Ray Casting")
        sombras_rc = st.checkbox("🌑 Sombras Duras (Shadow Rays)", value=True)
        reflexos_rc = st.checkbox("🪞 Reflexão Especular (Água & Vidro)", value=True)
        ssaa_rc = st.checkbox("✨ Anti-Aliasing (SSAA 2x)", value=False)
        render_sob_demanda = st.checkbox("⏸️ Render Sob Demanda (só ao clicar)", value=True)
        btn_render = st.button("🚀 Renderizar Cena 3D", type="primary", use_container_width=True)

        st.markdown("---")
        st.markdown("**🎯 Picking Manual por Coordenada:**")
        px_in = st.number_input("Pixel X", min_value=0, max_value=resolucao - 1, value=resolucao // 2)
        py_in = st.number_input("Pixel Y", min_value=0, max_value=resolucao - 1, value=resolucao // 2)
        btn_pick_manual = st.button("🔍 Inspecionar Pixel (X, Y)", use_container_width=True)

    with col_view:
        deve_renderizar = btn_render or (
            st.session_state.ultima_img_arr is None and not render_sob_demanda
        )
        if deve_renderizar:
            with st.spinner(f"Traçando raios ({resolucao}×{resolucao})..."):
                res_render = st.session_state.renderer.renderizar(
                    eye=(ex, ey, ez),
                    at=(ax, ay, az),
                    up=(0.0, 1.0, 0.0),
                    fov_deg=float(fov_graus),
                    tipo_projecao=proj_tipo,
                    ativar_sombras=sombras_rc,
                    max_profundidade=1 if reflexos_rc else 0,
                    ativar_sol=ativar_sol,
                    ativar_spots=ativar_spots,
                    modo_noite=modo_noite,
                    ssaa=ssaa_rc,
                )
                if isinstance(res_render, tuple):
                    img_raw, legenda_rc = res_render
                else:
                    img_raw = res_render
                    legenda_rc = (
                        f"Bloco 734 ({resolucao}×{resolucao}) • Projeção: {proj_tipo.upper()} • "
                        f"Eye=({ex:.1f}, {ey:.1f}, {ez:.1f})"
                    )
                if img_raw.dtype != np.uint8:
                    img_uint8 = np.clip(img_raw * 255.0, 0, 255).astype(np.uint8)
                else:
                    img_uint8 = img_raw
                st.session_state.ultima_img_arr = img_uint8
                st.session_state.ultima_legenda = legenda_rc

        if st.session_state.ultima_img_arr is not None:
            img_pil = Image.fromarray(st.session_state.ultima_img_arr)
            if TEM_IMG_COORDS:
                coords = streamlit_image_coordinates(img_pil, key="rc_pick_canvas")
                if coords is not None:
                    cx, cy = int(coords["x"]), int(coords["y"])
                    if st.session_state.ultima_coord_clicada != (cx, cy):
                        st.session_state.ultima_coord_clicada = (cx, cy)
                        st.session_state.ultimo_pick_info = st.session_state.renderer.pick_pixel(cx, cy)
            else:
                st.image(img_pil, caption=st.session_state.ultima_legenda, use_container_width=True)

            if btn_pick_manual:
                st.session_state.ultima_coord_clicada = (int(px_in), int(py_in))
                st.session_state.ultimo_pick_info = st.session_state.renderer.pick_pixel(
                    int(px_in), int(py_in)
                )

            if st.session_state.ultimo_pick_info is not None:
                c_p = st.session_state.ultima_coord_clicada or (px_in, py_in)
                renderizar_banner_pick(st.session_state.ultimo_pick_info, c_p[0], c_p[1])

            buf = io.BytesIO()
            img_pil.save(buf, format="PNG")
            st.download_button(
                "💾 Baixar Render PNG",
                data=buf.getvalue(),
                file_name=f"bloco734_{resolucao}x{resolucao}.png",
                mime="image/png",
            )
        else:
            st.info("⏸️ Modo **Render Sob Demanda** ativo. Ajuste a câmera na barra lateral e clique em **🚀 Renderizar Cena 3D** para gerar a imagem.")

with aba_matriz:
    st.subheader("📐 Matriz de Transformação Mundo → Câmera ($M_{wc}$)")
    Mwc = construir_Mwc((ex, ey, ez), (ax, ay, az), (0.0, 1.0, 0.0))
    Mcw = np.linalg.inv(Mwc)
    col_m1, col_m2 = st.columns(2)
    with col_m1:
        st.markdown("**Matriz $M_{wc}$ (4×4):**")
        st.dataframe(np.round(Mwc, 4), use_container_width=True)
    with col_m2:
        st.markdown("**Matriz Inversa $M_{cw} = M_{wc}^{-1}$ (4×4):**")
        st.dataframe(np.round(Mcw, 4), use_container_width=True)

    st.markdown(
        """
        ### 🏛️ Resumo Arquitetônico & Computacional (Bloco 734 — CT/UFC)
        - **Sistema de Coordenadas:** Primeiro Octante ($X, Y, Z \ge 0$), com via arterial deslocada ($Z \in [1.0, 11.5]$), calçada em bloco intertravado ($Z \ge 11.5$) e Bloco 734 contendo internamente o Laboratório de Asfalto.
        - **Primitivas & Transformações:** Cubos/paralelepípedos, cilindros (fachada curva, postes, troncos), esferas (copas, spots submersos, bola), cones (sinalização, coruja), toro e malhas compostas com translação, rotação, escala e cisalhamento.
        - **Iluminação & Materiais:** Modelo de Phong (Ambiente + Difusa Lambertiana + Especular), luz direcional solar, holofotes spot e reflexão especular na lâmina d'água ($n=1.333$).
        """
    )
