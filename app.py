import numpy as np
import streamlit as st
import streamlit.components.v1 as components

from motor_ct import RenderizadorCT, construir_Mwc
from mod_praca import get_js_praca
from mod_biofilia import get_js_biofilia
from mod_estadio import get_js_estadio
from mod_camera_mobile import get_js_camera_mobile
from mod_cena_base import get_html_cena_base
from mod_ui_mobile import get_css_mobile_iframe
from mod_hud_contextual import get_js_hud_contextual
from mod_raycasting_ui import render_aba_raycasting
from mod_modo_criativo import get_js_modo_criativo, render_aba_modo_criativo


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
    @media (pointer: coarse), (max-width: 900px) {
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
      #btn-vp, #btn-iso,
      #btn-dance, #btn-lantern,
      #btn-creto, #btn-climb, #btn-photo,
      #btn-grab-mobile { display: none !important; }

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
      body:not(.ctx-creto):not(.ctx-interact):not(.ctx-climb):not(.ctx-photo):not(.ctx-grab) #btn-interact {
        opacity: 0.35 !important;
        background: rgba(30, 41, 59, 0.85) !important;
        border-color: #475569 !important;
      }
      #hud-top-left .hud-pill:first-child span:nth-child(n+5) { display: none !important; }
      #hud-top-left { transform: scale(0.88); transform-origin: top left; }
      #hud-top-right { transform: scale(0.82); transform-origin: top right; }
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
aba_jogo, aba_criativo, aba_ray, aba_matriz = st.tabs(
    [
        "🕹️ Modo Jogo 3D Interativo (WebGL)", 
        "🎨 Modo Criativo (Transformações 3D)",
        "🖼️ Renderizador Ray Casting (500×500) & Picking",
        "📐 Matriz de Câmera (M_wc) & Documentação Técnica",
    ]
)

with aba_criativo:
    lista_tf = render_aba_modo_criativo()

with aba_jogo:
    # Garante que mesmo antes de clicar na aba criativa, o histórico salvo seja lido
    lista_tf = st.session_state.get("creative_transforms", [])

    html_jogo = get_html_cena_base(
        modo_noite=modo_noite,
        ativar_sol=ativar_sol,
        ativar_spots=ativar_spots,
    )
    html_jogo = html_jogo.replace("__CSS_EXTRA__", get_css_mobile_iframe())

    scripts_modulos = "\n".join([
        f"<script>\n{get_js_hud_contextual()}\n</script>",
        f"<script>\n{get_js_camera_mobile()}\n</script>",
        f"<script>\n{get_js_praca()}\n</script>",
        f"<script>\n{get_js_biofilia()}\n</script>",
        f"<script>\n{get_js_estadio()}\n</script>",
        f"<script>\n{get_js_modo_criativo(transformacoes_iniciais=lista_tf, modo_criativo_ativo=bool(lista_tf))}\n</script>",
    ])
    html_jogo = html_jogo.replace("__SCRIPTS_MODULOS__", scripts_modulos)

    components.html(html_jogo, height=680, scrolling=False)

with aba_ray:
    render_aba_raycasting(modo_noite=modo_noite)

with aba_matriz:
    st.subheader("📐 Matriz de Transformação Mundo → Câmera ($M_{wc}$)")
    eye_atual = tuple(st.session_state.get("rc_eye", [16.0, 2.5, 4.0]))
    at_atual = tuple(st.session_state.get("rc_at", [26.0, 2.3, 19.0]))
    up_atual = tuple(st.session_state.get("rc_up", [0.0, 1.0, 0.0]))

    Mwc = construir_Mwc(eye_atual, at_atual, up_atual)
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
        - **Sistema de Coordenadas:** Primeiro Octante ($X, Y, Z \\ge 0$), com via arterial deslocada ($Z \\in [1.0, 11.5]$), calçada em bloco intertravado ($Z \\ge 11.5$) e Bloco 734 contendo internamente o Laboratório de Asfalto.
        - **Primitivas & Transformações:** Cubos/paralelepípedos, cilindros (fachada curva, postes, troncos), esferas (copas, spots submersos, bola), cones (sinalização, coruja), toro e malhas compostas com translação, rotação, escala e cisalhamento.
        - **Iluminação & Materiais:** Modelo de Phong (Ambiente + Difusa Lambertiana + Especular), luz direcional solar, holofotes spot e reflexão especular na lâmina d'água ($n=1.333$).
        """
    )
