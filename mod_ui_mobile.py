# mod_ui_mobile.py

def get_css_mobile_iframe() -> str:
    return """
    <style>
      /* Esconde botões secundários no celular e cria layout ergonômico de polegar */
      @media (pointer: coarse), (max-width: 900px) {
        #hud-top-left .hud-pill:nth-child(2),
        #btn-vp, #btn-iso, #btn-lantern, #btn-photo, 
        #btn-creto, #btn-dance, #btn-climb {
          display: none !important;
        }

        #hud-top-left { transform: scale(0.82); transform-origin: top left; }
        #hud-top-right { transform: scale(0.80); transform-origin: top right; gap: 4px; }

        /* Analógico esquerdo maior e mais confortável */
        #stick-walk {
          width: 136px !important; height: 136px !important;
          left: 18px !important; bottom: 28px !important;
          background: rgba(15, 23, 42, 0.65) !important;
          border: 2.5px solid rgba(56, 189, 248, 0.75) !important;
        }
        #stick-walk .knob {
          width: 54px !important; height: 54px !important;
          left: 39px !important; top: 39px !important;
        }

        /* Container dos botões direitos limpo */
        #hud-bottom-right {
          right: 16px !important;
          bottom: 24px !important;
          display: flex !important;
          align-items: flex-end !important;
          gap: 12px !important;
        }

        /* Botão Pular (Médio) */
        #btn-jump {
          width: 68px !important; height: 68px !important;
          border-radius: 50% !important;
          font-size: 24px !important;
          padding: 0 !important;
          display: flex !important; align-items: center; justify-content: center;
          background: rgba(30, 41, 59, 0.92) !important;
          border: 2px solid #93c5fd !important;
          box-shadow: 0 6px 18px rgba(0,0,0,0.5) !important;
        }

        /* Botão Secundário / Ação Extra (Médio) */
        #btn-attack {
          width: 68px !important; height: 68px !important;
          border-radius: 50% !important;
          font-size: 22px !important;
          padding: 0 !important;
          display: flex !important; align-items: center; justify-content: center;
          background: rgba(124, 45, 18, 0.92) !important;
          border: 2px solid #fb923c !important;
          box-shadow: 0 6px 18px rgba(0,0,0,0.5) !important;
        }

        /* BOTÃO PRINCIPAL CONTEXTUAL (Grande e fácil de clicar) */
        #btn-interact {
          width: 92px !important; height: 92px !important;
          border-radius: 50% !important;
          font-size: 13px !important;
          font-weight: 800 !important;
          line-height: 1.15 !important;
          text-align: center !important;
          padding: 6px !important;
          display: flex !important; flex-direction: column !important;
          align-items: center; justify-content: center;
          background: rgba(37, 99, 235, 0.95) !important;
          border: 3px solid #93c5fd !important;
          box-shadow: 0 8px 25px rgba(37, 99, 235, 0.65) !important;
          transition: transform 0.12s ease, background 0.2s ease, opacity 0.2s ease !important;
        }

        /* Discreto quando não há alvo contextual próximo */
        body:not(.ctx-creto):not(.ctx-climb):not(.ctx-photo):not(.ctx-grab):not(.ctx-biofilia):not(.ctx-interact) #btn-interact {
          opacity: 0.45 !important;
          background: rgba(15, 23, 42, 0.78) !important;
          border-color: rgba(148, 163, 184, 0.45) !important;
          box-shadow: none !important;
        }

        /* Destaque verde/esmeralda em interações de Biofilia (gatos, cachorro, desenho, natureza) */
        body.ctx-biofilia #btn-interact {
          opacity: 1 !important;
          background: rgba(5, 150, 105, 0.95) !important;
          border-color: #6ee7b7 !important;
          box-shadow: 0 8px 25px rgba(16, 185, 129, 0.65) !important;
        }

        #btn-interact:active { transform: scale(0.92) !important; }
      }
    </style>
    """
