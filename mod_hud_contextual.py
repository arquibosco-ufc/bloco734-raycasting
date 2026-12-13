# mod_hud_contextual.py

def get_js_hud_contextual() -> str:
    return """
    (function() {
      if (!window.CAMPUS) return;

      const btnMain = document.getElementById('btn-interact');
      const btnSec  = document.getElementById('btn-attack');
      const btnJump = document.getElementById('btn-jump');
      const isMobile = window.matchMedia('(pointer: coarse), (max-width: 900px)').matches;

      // Simplifica rótulos nos botões fixos no mobile
      if (isMobile) {
        if (btnJump) btnJump.innerHTML = '⬆️';
        if (btnSec)  btnSec.innerHTML  = '⚔️';
      }

      // Estado atual do contexto (atualizado a cada frame)
      let contextoAtual = {
        id: 'explorar',
        icone: '🔍',
        label: 'Explorar',
        corBg: 'rgba(30, 41, 59, 0.88)',
        corBorda: '#64748b',
        executar: null
      };

      // Permite que mod_praca.py e mod_estadio.py registrem seus estados aqui
      window.CAMPUS.contexto = {
        pertoBola: false,
        comBola: false,
        pertoRefeitorio: false,
        comComida: false,
        pertoBancoRefeitorio: false,
        onGrabBola: null,
        onChutarBola: null,
        onPegarComida: null,
        onSentarBanco: null
      };

      function detectarContexto() {
        const ctx = window.CAMPUS.contexto;
        const p = window.CAMPUS.playerState.pos;

        // 1. PRIORIDADE MÁXIMA: ESTÁ COM A BOLA -> CHUTAR
        if (ctx.comBola) {
          return {
            id: 'chutar',
            icone: '👟',
            label: 'Chutar',
            corBg: 'rgba(22, 163, 74, 0.95)',
            corBorda: '#86efac',
            executar: () => { if (ctx.onChutarBola) ctx.onChutarBola(); }
          };
        }

        // 2. PERTO DA BOLA -> PEGAR (GRAB)
        if (ctx.pertoBola) {
          return {
            id: 'grab',
            icone: '⚽',
            label: 'Pegar',
            corBg: 'rgba(2, 132, 199, 0.95)',
            corBorda: '#7dd3fc',
            executar: () => { if (ctx.onGrabBola) ctx.onGrabBola(); }
          };
        }

        // 3. COM COMIDA NA MÃO + PERTO DO BANCO -> SENTAR NO REFEITÓRIO
        if (ctx.comComida && ctx.pertoBancoRefeitorio) {
          return {
            id: 'sentar',
            icone: '🪑',
            label: 'Sentar',
            corBg: 'rgba(217, 119, 6, 0.95)',
            corBorda: '#fcd34d',
            executar: () => { if (ctx.onSentarBanco) ctx.onSentarBanco(); }
          };
        }

        // 4. NO BALCÃO DO REFEITÓRIO -> PEGAR COMIDA
        if (ctx.pertoRefeitorio && !ctx.comComida) {
          return {
            id: 'comida',
            icone: '🍽️',
            label: 'Comida',
            corBg: 'rgba(234, 88, 12, 0.95)',
            corBorda: '#fdba74',
            executar: () => { if (ctx.onPegarComida) ctx.onPegarComida(); }
          };
        }

        // 5. PERTO DE JANELA QUEBRÁVEL -> ATAQUE (QUEBRAR VIDRO)
        // Verifica distância até as janelas da fachada curva (centro ~37, 42, raio ~22)
        const distCentroArco = Math.hypot(p.x - 37.0, p.z - 42.0);
        const pertoFachadaCurva = (p.x < 38.5 && p.z < 43.5 && Math.abs(distCentroArco - 22.0) < 2.6 && p.y < 3.5);
        if (pertoFachadaCurva) {
          return {
            id: 'ataque_janela',
            icone: '💥',
            label: 'Quebrar',
            corBg: 'rgba(220, 38, 38, 0.95)',
            corBorda: '#fca5a5',
            executar: () => {
              // Dispara a tecla F nativa do jogo (executarAtaque)
              window.dispatchEvent(new KeyboardEvent('keydown', { key: 'f', code: 'KeyF', bubbles: true }));
            }
          };
        }

        // 6. PERTO DO PROF. CRETO (X=9.5, Z=23.5) -> QUIZ
        if (Math.hypot(p.x - 9.5, p.z - 23.5) < 3.8 && p.y < 2.2) {
          return {
            id: 'creto',
            icone: '🎓',
            label: 'Creto',
            corBg: 'rgba(124, 58, 237, 0.95)',
            corBorda: '#ddd6fe',
            executar: null // Usa o executarInteracaoE() padrão
          };
        }

        // 7. PADRÃO: INTERAGIR / EXPLORAR
        return {
          id: 'padrao',
          icone: '🔍',
          label: 'Ação [E]',
          corBg: 'rgba(37, 99, 235, 0.90)',
          corBorda: '#60a5fa',
          executar: null
        };
      }

      // Atualiza o visual do botão continuamente dentro do loop do jogo
      window.CAMPUS.updaters.push(() => {
        if (!btnMain) return;
        const novo = detectarContexto();
        if (novo.id !== contextoAtual.id) {
          contextoAtual = novo;
          btnMain.innerHTML = isMobile
            ? `<span style="font-size:26px;">${novo.icone}</span><span>${novo.label}</span>`
            : `${novo.icone} ${novo.label}`;
          btnMain.style.background = novo.corBg;
          btnMain.style.borderColor = novo.corBorda;
        }
      });

      // Intercepta o clique no botão principal ANTES do listener genérico
      if (btnMain) {
        btnMain.addEventListener('click', (e) => {
          if (contextoAtual && typeof contextoAtual.executar === 'function') {
            e.stopImmediatePropagation(); // Impede rodar o listener antigo
            contextoAtual.executar();
          }
        }, true); // true = capture phase (roda primeiro!)
      }
    })();
    """
