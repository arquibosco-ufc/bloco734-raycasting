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
        cssClass: '',
        icone: '🔍',
        label: 'Explorar',
        corBg: 'rgba(30, 41, 59, 0.88)',
        corBorda: '#64748b',
        isClimb: false,
        executar: null
      };

      // Controle de escalada contínua pelo botão contextual
      let segurandoEscalada = false;

      // Garante que window.CAMPUS.contexto exista e preserva callbacks já registrados
      const prevCtx = window.CAMPUS.contexto || {};
      window.CAMPUS.contexto = Object.assign({
        // Bola & Grab
        pertoBola: false,
        comBola: false,
        grabbedObj: null,
        onGrabBola: null,
        onChutarBola: null,
        onGrabObjeto: null,
        onSoltarObjeto: null,

        // Refeitório & Cachorro Guarda
        pertoRefeitorio: false,
        comComida: false,
        pertoBancoRefeitorio: false,
        pertoCachorroGuarda: false,
        onPegarComida: null,
        onSentarBanco: null,
        onAlimentarCachorro: null,

        // Biofilia, Animais & Quest de Desenho
        pertoGato: false,
        pertoFonte: false,
        pertoZonaDescanso: false,
        pertoPontoDesenho: false,
        deitadoBiofilia: false,
        onInteragirGato: null,
        onInteragirFonte: null,
        onDeitarBiofilia: null,
        onDesenharQuest: null,

        // Escalada
        onEscalar: null
      }, prevCtx);

      // Helper para verificar proximidade com árvore, poste ou coluna escalável
      function encontrarEscalavelProximo(p) {
        const lista = window.CAMPUS.climbables || [];
        let melhor = null;
        let menorDist = 2.3;
        for (let i = 0; i < lista.length; i++) {
          const c = lista[i];
          const maxY = c.maxY || 12.0;
          if (p.y > maxY + 0.5) continue;
          const d = Math.hypot(p.x - c.x, p.z - c.z);
          const raio = (c.r || 0.6) + 1.35;
          if (d < raio && d < menorDist) {
            menorDist = d;
            melhor = c;
          }
        }
        return melhor;
      }

      // Helper para detectar distância da bola caso mod_estadio não tenha atualizado flag
      function checarProximidadeBola(p) {
        const ctx = window.CAMPUS.contexto;
        if (ctx.pertoBola) return true;
        const ball = window.CAMPUS.ball || window.CAMPUS.bola;
        if (ball && ball.position) {
          return Math.hypot(p.x - ball.position.x, p.z - ball.position.z) < 2.2 && Math.abs(p.y - ball.position.y) < 1.8;
        }
        return false;
      }

      // Função de impulso vertical para escalada via toque/tecla [E]
      function impulsionarEscalada(alvo) {
        const pState = window.CAMPUS.playerState;
        if (!pState) return;
        if (typeof window.CAMPUS.contexto.onEscalar === 'function') {
          window.CAMPUS.contexto.onEscalar(alvo);
          return;
        }
        const maxY = (alvo && alvo.maxY) ? alvo.maxY : 12.5;
        if (pState.pos.y < maxY) {
          pState.pos.y = Math.min(maxY, pState.pos.y + 0.65);
          if (pState.vel) pState.vel.y = 3.2;
          pState.grounded = false;
        }
      }

      function detectarContexto() {
        const ctx = window.CAMPUS.contexto;
        const pState = window.CAMPUS.playerState;
        if (!pState || !pState.pos) return contextoAtual;
        const p = pState.pos;

        // ====================================================================
        // REGRA 1: SEGURANDO OBJETO / BOLA -> CHUTAR, ENTREGAR OU SOLTAR
        // ====================================================================
        if (ctx.comBola) {
          return {
            id: 'chutar',
            cssClass: 'ctx-grab',
            icone: '👟',
            label: 'Chutar',
            corBg: 'rgba(22, 163, 74, 0.95)',
            corBorda: '#86efac',
            isClimb: false,
            executar: () => { if (ctx.onChutarBola) ctx.onChutarBola(); }
          };
        }

        if (ctx.comComida && ctx.pertoCachorroGuarda) {
          return {
            id: 'alimentar_cachorro',
            cssClass: 'ctx-interact',
            icone: '🍖',
            label: 'Dar Almoço',
            corBg: 'rgba(217, 119, 6, 0.96)',
            corBorda: '#fde047',
            isClimb: false,
            executar: () => { if (ctx.onAlimentarCachorro) ctx.onAlimentarCachorro(); }
          };
        }

        if (ctx.comComida && ctx.pertoBancoRefeitorio) {
          return {
            id: 'sentar',
            cssClass: 'ctx-interact',
            icone: '🪑',
            label: 'Sentar',
            corBg: 'rgba(217, 119, 6, 0.95)',
            corBorda: '#fcd34d',
            isClimb: false,
            executar: () => { if (ctx.onSentarBanco) ctx.onSentarBanco(); }
          };
        }

        if (ctx.grabbedObj) {
          return {
            id: 'soltar_obj',
            cssClass: 'ctx-grab',
            icone: '🤲',
            label: 'Soltar',
            corBg: 'rgba(234, 88, 12, 0.95)',
            corBorda: '#fdba74',
            isClimb: false,
            executar: () => { if (ctx.onSoltarObjeto) ctx.onSoltarObjeto(); }
          };
        }

        // ====================================================================
        // REGRA 2: PERTO DA BOLA -> CHUTAR / PEGAR (GRAB UNIFICADO)
        // ====================================================================
        if (checarProximidadeBola(p)) {
          return {
            id: 'bola_ctx',
            cssClass: 'ctx-grab',
            icone: '⚽',
            label: 'Chutar/Pegar',
            corBg: 'rgba(2, 132, 199, 0.95)',
            corBorda: '#7dd3fc',
            isClimb: false,
            executar: () => {
              // Se houver função direta de chute rápido sem precisar segurar antes, prioriza chute; senão faz Grab
              if (typeof ctx.onChutarBola === 'function' && !ctx.onGrabBola) {
                ctx.onChutarBola();
              } else if (typeof ctx.onGrabBola === 'function') {
                ctx.onGrabBola();
              }
            }
          };
        }

        // ====================================================================
        // REGRA 3: PERTO DE OBJETO PEGÁVEL (ALMOÇO NO REFEITÓRIO / ITENS)
        // ====================================================================
        if (ctx.pertoRefeitorio && !ctx.comComida) {
          return {
            id: 'comida',
            cssClass: 'ctx-grab',
            icone: '🍽️',
            label: 'Pegar Almoço',
            corBg: 'rgba(234, 88, 12, 0.95)',
            corBorda: '#fdba74',
            isClimb: false,
            executar: () => { if (ctx.onPegarComida) ctx.onPegarComida(); }
          };
        }

        if (ctx.pertoObjetoPegavel && typeof ctx.onGrabObjeto === 'function') {
          return {
            id: 'grab_item',
            cssClass: 'ctx-grab',
            icone: '✋',
            label: 'Pegar',
            corBg: 'rgba(2, 132, 199, 0.95)',
            corBorda: '#7dd3fc',
            isClimb: false,
            executar: () => ctx.onGrabObjeto()
          };
        }

        // ====================================================================
        // REGRA 4: BIOFILIA, ANIMAIS E QUEST DE DESENHO
        // ====================================================================
        if (ctx.pertoPontoDesenho) {
          return {
            id: 'desenhar',
            cssClass: 'ctx-biofilia',
            icone: '🎨',
            label: 'Desenhar',
            corBg: 'rgba(147, 51, 234, 0.95)',
            corBorda: '#e9d5ff',
            isClimb: false,
            executar: () => { if (ctx.onDesenharQuest) ctx.onDesenharQuest(); }
          };
        }

        if (ctx.pertoGato) {
          return {
            id: 'gato',
            cssClass: 'ctx-biofilia',
            icone: '🐱',
            label: 'Acariciar',
            corBg: 'rgba(219, 39, 119, 0.95)',
            corBorda: '#fbcfe8',
            isClimb: false,
            executar: () => { if (ctx.onInteragirGato) ctx.onInteragirGato(); }
          };
        }

        if (ctx.pertoZonaDescanso || ctx.deitadoBiofilia) {
          return {
            id: 'biofilia_deitar',
            cssClass: 'ctx-biofilia',
            icone: ctx.deitadoBiofilia ? '🧍' : '🌿',
            label: ctx.deitadoBiofilia ? 'Levantar' : 'Deitar',
            corBg: 'rgba(5, 150, 105, 0.95)',
            corBorda: '#6ee7b7',
            isClimb: false,
            executar: () => { if (ctx.onDeitarBiofilia) ctx.onDeitarBiofilia(); }
          };
        }

        // Fonte d'água da praça (~ X: 18..22, Z: 19..24) ou flag explícita
        const pertoFonteAuto = ctx.pertoFonte || (Math.hypot(p.x - 19.5, p.z - 22.0) < 3.4 && p.y < 2.2);
        if (pertoFonteAuto) {
          return {
            id: 'biofilia_fonte',
            cssClass: 'ctx-biofilia',
            icone: '⛲',
            label: 'Curtir Fonte',
            corBg: 'rgba(13, 148, 136, 0.95)',
            corBorda: '#5eead4',
            isClimb: false,
            executar: () => {
              if (typeof ctx.onInteragirFonte === 'function') {
                ctx.onInteragirFonte();
              } else if (typeof window.CAMPUS.addBiophilia === 'function') {
                window.CAMPUS.addBiophilia(15, 'Contemplando a fonte do CT!');
              }
            }
          };
        }

        // ====================================================================
        // REGRA 5: ESCALADA EM ÁRVORES, POSTES E COLUNAS
        // ====================================================================
        const alvoEscalavel = encontrarEscalavelProximo(p);
        if (alvoEscalavel) {
          return {
            id: 'escalar',
            cssClass: 'ctx-climb',
            icone: '🧗',
            label: 'Subir',
            corBg: 'rgba(101, 163, 13, 0.95)',
            corBorda: '#bef264',
            isClimb: true,
            executar: () => impulsionarEscalada(alvoEscalavel)
          };
        }

        // ====================================================================
        // REGRA 6: JANELA QUEBRÁVEL, PROF. CRETO E EXPLORAÇÃO PADRÃO
        // ====================================================================
        const distCentroArco = Math.hypot(p.x - 37.0, p.z - 42.0);
        const pertoFachadaCurva = (p.x < 38.5 && p.z < 43.5 && Math.abs(distCentroArco - 22.0) < 2.6 && p.y < 3.5);
        if (pertoFachadaCurva) {
          return {
            id: 'ataque_janela',
            cssClass: 'ctx-interact',
            icone: '💥',
            label: 'Quebrar',
            corBg: 'rgba(220, 38, 38, 0.95)',
            corBorda: '#fca5a5',
            isClimb: false,
            executar: () => {
              window.dispatchEvent(new KeyboardEvent('keydown', { key: 'f', code: 'KeyF', bubbles: true }));
            }
          };
        }

        if (Math.hypot(p.x - 9.5, p.z - 23.5) < 3.8 && p.y < 2.2) {
          return {
            id: 'creto',
            cssClass: 'ctx-creto',
            icone: '🎓',
            label: 'Creto',
            corBg: 'rgba(124, 58, 237, 0.95)',
            corBorda: '#ddd6fe',
            isClimb: false,
            executar: null
          };
        }

        return {
          id: 'padrao',
          cssClass: '',
          icone: '🔍',
          label: 'Ação [E]',
          corBg: 'rgba(37, 99, 235, 0.90)',
          corBorda: '#60a5fa',
          isClimb: false,
          executar: null
        };
      }

      // Atualiza classes do <body> para acender o botão no mobile (mod_ui_mobile.py)
      function sincronizarClassesBody(cssClass) {
        const todas = ['ctx-creto', 'ctx-interact', 'ctx-climb', 'ctx-photo', 'ctx-grab', 'ctx-biofilia'];
        document.body.classList.remove(...todas);
        if (cssClass) {
          document.body.classList.add(cssClass);
        }
      }

      // Loop contínuo de atualização visual + subida contínua se segurar o botão
      window.CAMPUS.updaters.push((dt) => {
        if (!btnMain) return;
        const novo = detectarContexto();

        if (segurandoEscalada && novo.isClimb && typeof novo.executar === 'function') {
          const pState = window.CAMPUS.playerState;
          if (pState && pState.pos) {
            pState.pos.y += (dt || 0.016) * 5.2;
            if (pState.vel) pState.vel.y = 0;
          }
        }

        if (novo.id !== contextoAtual.id || novo.cssClass !== contextoAtual.cssClass) {
          contextoAtual = novo;
          sincronizarClassesBody(novo.cssClass);
          btnMain.innerHTML = isMobile
            ? `<span style="font-size:24px; line-height:1;">${novo.icone}</span><span style="font-size:10px; font-weight:700; margin-top:2px;">${novo.label}</span>`
            : `${novo.icone} ${novo.label}`;
          btnMain.style.flexDirection = isMobile ? 'column' : 'row';
          btnMain.style.background = novo.corBg;
          btnMain.style.borderColor = novo.corBorda;
        }
      });

      // Suporte a segurar o botão (touchstart/mousedown) para escalada contínua no mobile
      if (btnMain) {
        const iniciarSegurar = () => {
          if (contextoAtual && contextoAtual.isClimb) segurandoEscalada = true;
        };
        const pararSegurar = () => { segurandoEscalada = false; };

        btnMain.addEventListener('touchstart', iniciarSegurar, { passive: true });
        btnMain.addEventListener('touchend', pararSegurar);
        btnMain.addEventListener('touchcancel', pararSegurar);
        btnMain.addEventListener('mousedown', iniciarSegurar);
        window.addEventListener('mouseup', pararSegurar);

        // Clique no botão principal
        btnMain.addEventListener('click', (e) => {
          if (contextoAtual && typeof contextoAtual.executar === 'function') {
            e.stopImmediatePropagation();
            contextoAtual.executar();
          }
        }, true);
      }

      // Unifica a tecla [E] no PC com a exata mesma lógica contextual do botão
      window.addEventListener('keydown', (e) => {
        if (e.key === 'e' || e.key === 'E') {
          if (contextoAtual && typeof contextoAtual.executar === 'function') {
            e.preventDefault();
            e.stopImmediatePropagation();
            contextoAtual.executar();
          }
        }
      }, true);
    })();
    """
