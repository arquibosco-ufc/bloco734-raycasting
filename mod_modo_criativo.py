# mod_modo_criativo.py
import json
import streamlit as st


def get_js_modo_criativo(transformacoes_iniciais=None, modo_criativo_ativo=False) -> str:
    """
    Retorna o script JS que injeta o Modo Criativo 3D na cena base:
    - Gizmo visual do Ponto Arbitrário P0 (esfera magenta + eixos locais)
    - Criação de novos objetos 3D em tempo real
    - Translação, Rotação (eixos e ponto arbitrário P0), Escala, Espelhamento e Cisalhamento
    - Painel flutuante [T] + sincronização automática com a aba do Streamlit
    """
    tf_json = json.dumps(transformacoes_iniciais or [], ensure_ascii=False)
    ativo_js = "true" if modo_criativo_ativo else "false"

    return f"""
    (function() {{
      const CAMPUS = window.CAMPUS;
      if (!CAMPUS || !CAMPUS.scene || !CAMPUS.THREE) {{
        console.warn('[Modo Criativo] window.CAMPUS ainda não está pronto.');
        return;
      }}
      const THREE = CAMPUS.THREE;
      const scene = CAMPUS.scene;
      const INITIAL_TRANSFORMS = {tf_json};
      const MODO_CRIATIVO_ABERTO = {ativo_js};

      // 1. Marcador Visual 3D do Ponto Arbitrário P0(x0, y0, z0)
      const p0Marker = new THREE.Group();
      const p0Sphere = new THREE.Mesh(
        new THREE.SphereGeometry(0.28, 20, 20),
        new THREE.MeshBasicMaterial({{ color: 0xf43f5e, depthTest: false }})
      );
      const p0Ring = new THREE.Mesh(
        new THREE.RingGeometry(0.38, 0.52, 32),
        new THREE.MeshBasicMaterial({{ color: 0xfde047, side: THREE.DoubleSide, depthTest: false }})
      );
      p0Ring.rotation.x = -Math.PI / 2;
      const p0Axes = new THREE.AxesHelper(2.2);
      p0Marker.add(p0Sphere, p0Ring, p0Axes);
      p0Marker.position.set(15.0, 0.2, 24.5);
      p0Marker.visible = MODO_CRIATIVO_ABERTO;
      scene.add(p0Marker);

      // 2. Registro de objetos manipuláveis na cena
      const objetosCriativos = [];
      let contadorNovos = 1;

      function registrarAlvo(nome, obj) {{
        if (!obj) return;
        obj.userData.creativeName = nome;
        obj.userData.initPos = obj.position.clone();
        obj.userData.initQuat = obj.quaternion.clone();
        obj.userData.initScale = obj.scale.clone();
        obj.userData.initMatrix = obj.matrix.clone();
        objetosCriativos.push({{ nome, obj }});
      }}

      // Descobre automaticamente objetos principais já existentes na cena
      scene.traverse((child) => {{
        if (!child.parent || child.parent !== scene) return;
        if (child === p0Marker || child === CAMPUS.player) return;
        if (child.isGroup || child.isMesh) {{
          const p = child.position;
          // Identifica grupos/objetos notáveis pela posição aproximada na cena
          if (Math.hypot(p.x - 15.0, p.z - 24.5) < 1.0) {{
            registrarAlvo("Escultura Cinética", child);
          }} else if (Math.hypot(p.x - 24.0, p.z - 40.0) < 2.0) {{
            registrarAlvo("Prof. Creto (NPC)", child);
          }} else if (Math.hypot(p.x - 18.0, p.z - 28.0) < 2.5) {{
            registrarAlvo("Cachorro Guardião", child);
          }}
        }}
      }});

      //Fallback caso algum objeto tenha nome customizado
      if (objetosCriativos.length === 0) {{
        const cuboDefault = new THREE.Mesh(
          new THREE.BoxGeometry(2, 2, 2),
          new THREE.MeshStandardMaterial({{ color: 0x38bdf8, roughness: 0.35, metalness: 0.2 }})
        );
        cuboDefault.position.set(15.0, 1.2, 24.5);
        cuboDefault.castShadow = true;
        scene.add(cuboDefault);
        registrarAlvo("Cubo Demonstrativo", cuboDefault);
      }}

      // 3. Núcleo Matemático: Transformação em Coordenadas Homogêneas 4x4
      // M = T(P0) * M_op * T(-P0)
      function aplicarMatrizHomogenea(obj, p0, matOp) {{
        const tNeg = new THREE.Matrix4().makeTranslation(-p0.x, -p0.y, -p0.z);
        const tPos = new THREE.Matrix4().makeTranslation(p0.x, p0.y, p0.z);
        const mFinal = new THREE.Matrix4().multiplyMatrices(tPos, matOp).multiply(tNeg);

        obj.updateMatrix();
        obj.applyMatrix4(mFinal);
        obj.updateMatrixWorld(true);

        // Garante renderização dupla face quando o determinante for negativo (espelhamento)
        if (mFinal.determinant() < 0) {{
          obj.traverse((c) => {{
            if (c.isMesh && c.material) {{
              c.material.side = THREE.DoubleSide;
              c.material.needsUpdate = true;
            }}
          }});
        }}
        return mFinal;
      }}

      function criarObjetoPrimitivo(tipo, corHex, pos) {{
        let geom;
        let label;
        if (tipo === 'esfera') {{
          geom = new THREE.SphereGeometry(1.1, 24, 24);
          label = `Esfera #${{contadorNovos++}}`;
        }} else if (tipo === 'cone') {{
          geom = new THREE.ConeGeometry(1.1, 2.2, 20);
          label = `Cone #${{contadorNovos++}}`;
        }} else if (tipo === 'cilindro') {{
          geom = new THREE.CylinderGeometry(0.9, 0.9, 2.2, 20);
          label = `Cilindro #${{contadorNovos++}}`;
        }} else if (tipo === 'torus') {{
          geom = new THREE.TorusGeometry(1.0, 0.35, 16, 32);
          label = `Torus #${{contadorNovos++}}`;
        }} else {{
          geom = new THREE.BoxGeometry(1.8, 1.8, 1.8);
          label = `Cubo #${{contadorNovos++}}`;
        }}

        const mat = new THREE.MeshStandardMaterial({{
          color: new THREE.Color(corHex || '#a855f7'),
          roughness: 0.35,
          metalness: 0.25
        }});
        const mesh = new THREE.Mesh(geom, mat);
        mesh.castShadow = true;
        mesh.receiveShadow = true;
        mesh.position.set(pos.x, pos.y, pos.z);
        scene.add(mesh);
        registrarAlvo(label, mesh);
        atualizarSelectUI();
        return label;
      }}

      function executarOperacao(tf) {{
        if (tf.operacao === 'Criar Primitivo') {{
          criarObjetoPrimitivo(tf.primitivo, tf.cor, {{ x: tf.x, y: tf.y, z: tf.z }});
          return;
        }}

        const alvo = objetosCriativos.find(o => o.nome === tf.objeto) || objetosCriativos[0];
        if (!alvo) return;
        const obj = alvo.obj;
        const op = tf.operacao || '';
        const p0 = new THREE.Vector3(Number(tf.x0 || 0), Number(tf.y0 || 0), Number(tf.z0 || 0));
        p0Marker.position.copy(p0);

        if (op.startsWith('Translação')) {{
          const mT = new THREE.Matrix4().makeTranslation(Number(tf.x || 0), Number(tf.y || 0), Number(tf.z || 0));
          aplicarMatrizHomogenea(obj, new THREE.Vector3(0, 0, 0), mT);
        }} else if (op.startsWith('Rotação Eixos')) {{
          const euler = new THREE.Euler(
            THREE.MathUtils.degToRad(Number(tf.x || 0)),
            THREE.MathUtils.degToRad(Number(tf.y || 0)),
            THREE.MathUtils.degToRad(Number(tf.z || 0)),
            'XYZ'
          );
          const mR = new THREE.Matrix4().makeRotationFromEuler(euler);
          aplicarMatrizHomogenea(obj, obj.position.clone(), mR);
        }} else if (op.includes('Ponto Arbitrário')) {{
          const euler = new THREE.Euler(
            THREE.MathUtils.degToRad(Number(tf.x || 0)),
            THREE.MathUtils.degToRad(Number(tf.y || 0)),
            THREE.MathUtils.degToRad(Number(tf.z || 0)),
            'XYZ'
          );
          const mR = new THREE.Matrix4().makeRotationFromEuler(euler);
          aplicarMatrizHomogenea(obj, p0, mR);
        }} else if (op.startsWith('Escala')) {{
          const mS = new THREE.Matrix4().makeScale(
            Number(tf.x || 1),
            Number(tf.y || 1),
            Number(tf.z || 1)
          );
          const piv = tf.usarP0 ? p0 : obj.position.clone();
          aplicarMatrizHomogenea(obj, piv, mS);
        }} else if (op.startsWith('Espelhamento')) {{
          const plano = tf.plano || '';
          let sx = 1, sy = 1, sz = 1;
          if (plano.includes('Plano YZ')) sx = -1;
          else if (plano.includes('Plano XZ')) sy = -1;
          else if (plano.includes('Plano XY')) sz = -1;
          else {{ sx = -1; sy = -1; sz = -1; }} // Espelhamento pontual central em P0
          const mEsp = new THREE.Matrix4().makeScale(sx, sy, sz);
          aplicarMatrizHomogenea(obj, p0, mEsp);
        }} else if (op.startsWith('Cisalhamento')) {{
          const shxy = Number(tf.x || 0);
          const shxz = Number(tf.y || 0);
          const shyz = Number(tf.z || 0);
          const mShear = new THREE.Matrix4().makeShear(shxy, shxz, 0, shyz, 0, 0);
          aplicarMatrizHomogenea(obj, obj.position.clone(), mShear);
        }}
      }}

      // 4. Interface Flutuante In-Game ([T]) para manipulação instantânea sem recarregar
      const hudRight = document.getElementById('hud-top-right');
      if (hudRight && !document.getElementById('btn-modo-criativo')) {{
        const btn = document.createElement('button');
        btn.id = 'btn-modo-criativo';
        btn.className = 'hud-btn';
        btn.style.borderColor = '#e879f9';
        btn.style.color = '#f5d0fe';
        btn.textContent = '🎨 Modo Criativo [T]';
        hudRight.prepend(btn);

        const panel = document.createElement('div');
        panel.id = 'creative-studio-panel';
        panel.style.cssText = `
          display: ${{MODO_CRIATIVO_ABERTO ? 'block' : 'none'}};
          position: absolute; top: 64px; right: 14px; width: 340px; max-height: 82%;
          overflow-y: auto; background: rgba(10, 15, 30, 0.94); backdrop-filter: blur(10px);
          border: 1px solid #e879f9; border-left: 4px solid #e879f9; border-radius: 12px;
          padding: 12px 14px; color: #f8fafc; z-index: 30; font-size: 12px;
          box-shadow: 0 14px 34px rgba(0,0,0,0.7);
        `;
        panel.innerHTML = `
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
            <b style="color:#f0abfc; font-size:13.5px;">🎨 Estúdio Criativo — Transformações 3D</b>
            <button id="cs-close" class="hud-btn" style="padding:2px 8px;">✕</button>
          </div>

          <label style="color:#94a3b8; font-size:11px;">Objeto Selecionado:</label>
          <select id="cs-target" style="width:100%; margin:4px 0 8px 0; padding:6px; border-radius:8px; background:#0f172a; color:#fff; border:1px solid #475569;"></select>

          <div style="display:flex; gap:5px; margin-bottom:8px;">
            <button id="cs-add-cube" class="hud-btn" style="flex:1; padding:5px;">+ Cubo</button>
            <button id="cs-add-sphere" class="hud-btn" style="flex:1; padding:5px;">+ Esfera</button>
            <button id="cs-add-cone" class="hud-btn" style="flex:1; padding:5px;">+ Cone</button>
          </div>

          <div style="background:#1e293b; padding:8px; border-radius:8px; margin-bottom:8px;">
            <b style="color:#f43f5e;">📍 Ponto Arbitrário P₀ (x₀, y₀, z₀):</b>
            <div style="display:grid; grid-template-columns:1fr 1fr 1fr; gap:4px; margin-top:4px;">
              <input id="cs-x0" type="number" step="0.5" value="15.0" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
              <input id="cs-y0" type="number" step="0.5" value="0.2" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
              <input id="cs-z0" type="number" step="0.5" value="24.5" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
            </div>
          </div>

          <div style="background:#1e293b; padding:8px; border-radius:8px; margin-bottom:8px;">
            <b style="color:#38bdf8;">🧭 Translação (ΔX, ΔY, ΔZ):</b>
            <div style="display:grid; grid-template-columns:1fr 1fr 1fr; gap:4px; margin-top:4px;">
              <input id="cs-tx" type="number" step="0.5" value="0" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
              <input id="cs-ty" type="number" step="0.5" value="1" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
              <input id="cs-tz" type="number" step="0.5" value="0" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
            </div>
            <button id="cs-btn-trans" class="hud-btn" style="width:100%; margin-top:5px;">Aplicar Translação</button>
          </div>

          <div style="background:#1e293b; padding:8px; border-radius:8px; margin-bottom:8px;">
            <b style="color:#facc15;">🔄 Rotação (Rx°, Ry°, Rz°):</b>
            <div style="display:grid; grid-template-columns:1fr 1fr 1fr; gap:4px; margin-top:4px;">
              <input id="cs-rx" type="number" step="15" value="0" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
              <input id="cs-ry" type="number" step="15" value="45" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
              <input id="cs-rz" type="number" step="15" value="0" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
            </div>
            <div style="display:flex; gap:5px; margin-top:5px;">
              <button id="cs-btn-rot-eixo" class="hud-btn" style="flex:1;">No Próprio Eixo</button>
              <button id="cs-btn-rot-p0" class="hud-btn" style="flex:1; border-color:#f43f5e;">Em Torno de P₀</button>
            </div>
          </div>

          <div style="background:#1e293b; padding:8px; border-radius:8px; margin-bottom:8px;">
            <b style="color:#4ade80;">📐 Escala & 🪞 Espelhamento em P₀:</b>
            <div style="display:grid; grid-template-columns:1fr 1fr 1fr; gap:4px; margin-top:4px;">
              <input id="cs-sx" type="number" step="0.1" value="1.2" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
              <input id="cs-sy" type="number" step="0.1" value="1.2" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
              <input id="cs-sz" type="number" step="0.1" value="1.2" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
            </div>
            <button id="cs-btn-scale" class="hud-btn" style="width:100%; margin-top:5px;">Aplicar Escala</button>
            <div style="display:grid; grid-template-columns:1fr 1fr; gap:4px; margin-top:5px;">
              <button id="cs-esp-yz" class="hud-btn">🪞 Plano YZ (-X)</button>
              <button id="cs-esp-xz" class="hud-btn">🪞 Plano XZ (-Y)</button>
              <button id="cs-esp-xy" class="hud-btn">🪞 Plano XY (-Z)</button>
              <button id="cs-esp-p0" class="hud-btn" style="border-color:#f43f5e;">🪞 Central em P₀</button>
            </div>
          </div>

          <div style="background:#020617; border:1px solid #334155; padding:7px; border-radius:8px; font-family:monospace; font-size:10.5px; color:#7dd3fc;">
            <div style="color:#94a3b8; margin-bottom:2px;">Matriz Homogênea 4×4 Atual:</div>
            <pre id="cs-matrix" style="margin:0; line-height:1.3;"></pre>
          </div>
        `;
        document.body.appendChild(panel);

        function atualizarSelectUI() {{
          const sel = document.getElementById('cs-target');
          if (!sel) return;
          const prev = sel.value;
          sel.innerHTML = '';
          objetosCriativos.forEach((item) => {{
            const opt = document.createElement('option');
            opt.value = item.nome;
            opt.textContent = item.nome;
            sel.appendChild(opt);
          }});
          if (prev) sel.value = prev;
          atualizarMatrizHUD();
        }}

        function atualizarMatrizHUD() {{
          const sel = document.getElementById('cs-target');
          const pre = document.getElementById('cs-matrix');
          if (!sel || !pre) return;
          const alvo = objetosCriativos.find(o => o.nome === sel.value) || objetosCriativos[0];
          if (!alvo) return;
          alvo.obj.updateMatrix();
          const e = alvo.obj.matrix.elements;
          const f = (n) => (Math.abs(n) < 1e-4 ? 0 : n).toFixed(2).padStart(6, ' ');
          pre.textContent =
            `[${{f(e[0])}} ${{f(e[4])}} ${{f(e[8])}} ${{f(e[12])}}]\\n` +
            `[${{f(e[1])}} ${{f(e[5])}} ${{f(e[9])}} ${{f(e[13])}}]\\n` +
            `[${{f(e[2])}} ${{f(e[6])}} ${{f(e[10])}} ${{f(e[14])}}]\\n` +
            `[${{f(e[3])}} ${{f(e[7])}} ${{f(e[11])}} ${{f(e[15])}}]`;
        }}

        function getP0UI() {{
          return {{
            x0: parseFloat(document.getElementById('cs-x0').value) || 0,
            y0: parseFloat(document.getElementById('cs-y0').value) || 0,
            z0: parseFloat(document.getElementById('cs-z0').value) || 0
          }};
        }}

        function sincronizarP0Marker() {{
          const p = getP0UI();
          p0Marker.position.set(p.x0, p.y0, p.z0);
        }}
        ['cs-x0', 'cs-y0', 'cs-z0'].forEach(id => {{
          document.getElementById(id).addEventListener('input', sincronizarP0Marker);
        }});

        btn.addEventListener('click', () => {{
          const vis = panel.style.display === 'block';
          panel.style.display = vis ? 'none' : 'block';
          p0Marker.visible = !vis;
          atualizarSelectUI();
        }});
        document.getElementById('cs-close').addEventListener('click', () => {{
          panel.style.display = 'none';
          p0Marker.visible = false;
        }});
        document.getElementById('cs-target').addEventListener('change', atualizarMatrizHUD);

        document.getElementById('cs-add-cube').addEventListener('click', () => {{
          const p = getP0UI();
          criarObjetoPrimitivo('cubo', '#38bdf8', {{ x: p.x0, y: p.y0 + 1.0, z: p.z0 }});
        }});
        document.getElementById('cs-add-sphere').addEventListener('click', () => {{
          const p = getP0UI();
          criarObjetoPrimitivo('esfera', '#f43f5e', {{ x: p.x0 + 2.5, y: p.y0 + 1.1, z: p.z0 }});
        }});
        document.getElementById('cs-add-cone').addEventListener('click', () => {{
          const p = getP0UI();
          criarObjetoPrimitivo('cone', '#facc15', {{ x: p.x0 - 2.5, y: p.y0 + 1.1, z: p.z0 }});
        }});

        document.getElementById('cs-btn-trans').addEventListener('click', () => {{
          executarOperacao({{
            objeto: document.getElementById('cs-target').value,
            operacao: 'Translação',
            x: parseFloat(document.getElementById('cs-tx').value) || 0,
            y: parseFloat(document.getElementById('cs-ty').value) || 0,
            z: parseFloat(document.getElementById('cs-tz').value) || 0
          }});
          atualizarMatrizHUD();
        }});

        document.getElementById('cs-btn-rot-eixo').addEventListener('click', () => {{
          executarOperacao({{
            objeto: document.getElementById('cs-target').value,
            operacao: 'Rotação Eixos',
            x: parseFloat(document.getElementById('cs-rx').value) || 0,
            y: parseFloat(document.getElementById('cs-ry').value) || 0,
            z: parseFloat(document.getElementById('cs-rz').value) || 0
          }});
          atualizarMatrizHUD();
        }});

        document.getElementById('cs-btn-rot-p0').addEventListener('click', () => {{
          const p0 = getP0UI();
          executarOperacao({{
            objeto: document.getElementById('cs-target').value,
            operacao: 'Rotação em torno de Ponto Arbitrário P0',
            x: parseFloat(document.getElementById('cs-rx').value) || 0,
            y: parseFloat(document.getElementById('cs-ry').value) || 0,
            z: parseFloat(document.getElementById('cs-rz').value) || 0,
            ...p0
          }});
          atualizarMatrizHUD();
        }});

        document.getElementById('cs-btn-scale').addEventListener('click', () => {{
          const p0 = getP0UI();
          executarOperacao({{
            objeto: document.getElementById('cs-target').value,
            operacao: 'Escala',
            x: parseFloat(document.getElementById('cs-sx').value) || 1,
            y: parseFloat(document.getElementById('cs-sy').value) || 1,
            z: parseFloat(document.getElementById('cs-sz').value) || 1,
            usarP0: false,
            ...p0
          }});
          atualizarMatrizHUD();
        }});

        [
          ['cs-esp-yz', 'Plano YZ'],
          ['cs-esp-xz', 'Plano XZ'],
          ['cs-esp-xy', 'Plano XY'],
          ['cs-esp-p0', 'Central P0']
        ].forEach(([btnId, plano]) => {{
          document.getElementById(btnId).addEventListener('click', () => {{
            const p0 = getP0UI();
            executarOperacao({{
              objeto: document.getElementById('cs-target').value,
              operacao: 'Espelhamento',
              plano,
              ...p0
            }});
            atualizarMatrizHUD();
          }});
        }});

        // Atalho de teclado [T]
        window.addEventListener('keydown', (e) => {{
          if (e.key && e.key.toLowerCase() === 't') {{
            btn.click();
          }}
        }});

        atualizarSelectUI();
      }}

      // Executa histórico vindo da aba Modo Criativo do Streamlit
      if (Array.isArray(INITIAL_TRANSFORMS)) {{
        INITIAL_TRANSFORMS.forEach(tf => executarOperacao(tf));
      }}
    }})();
    """


def render_aba_modo_criativo():
    """
    Renderiza a aba dedicada '🎨 Modo Criativo 3D' no Streamlit,
    retornando a lista de transformações acumuladas para injeção na cena.
    """
    st.session_state.setdefault("creative_transforms", [])

    st.subheader("🎨 Modo Criativo — Laboratório de Transformações Geométricas 3D")
    st.caption(
        "Crie sólidos primitivos e aplique Translação, Rotação (eixos locais ou Ponto Arbitrário P₀), "
        "Escala, Cisalhamento e Espelhamento (planos coordenados ou simetria central em P₀)."
    )

    col_esq, col_dir = st.columns([1.15, 1])

    with col_esq:
        st.markdown("#### 1️⃣ Criar Novo Objeto na Cena")
        c_p1, c_p2, c_p3 = st.columns([1.2, 0.8, 1])
        tipo_prim = c_p1.selectbox("Primitivo 3D:", ["cubo", "esfera", "cone", "cilindro", "torus"])
        cor_prim = c_p2.color_picker("Cor:", "#a855f7")
        pos_ini = c_p3.selectbox("Local Inicial:", ["Praça (15, 1.2, 24.5)", "Centro (0, 1.2, 0)", "Estádio (-20, 1.2, 10)"])

        if st.button("➕ Inserir Objeto na Cena", use_container_width=True):
            coords = {"Praça": (15.0, 1.2, 24.5), "Centro": (0.0, 1.2, 0.0), "Estádio": (-20.0, 1.2, 10.0)}
            chave = pos_ini.split(" ")[0]
            px, py, pz = coords[chave]
            st.session_state["creative_transforms"].append({
                "operacao": "Criar Primitivo",
                "primitivo": tipo_prim,
                "cor": cor_prim,
                "x": px, "y": py, "z": pz,
            })
            st.rerun()

        st.divider()
        st.markdown("#### 2️⃣ Aplicar Transformação Matricial")

        nomes_criados = [
            f"{t['primitivo'].capitalize()} #{i+1}"
            for i, t in enumerate([x for x in st.session_state["creative_transforms"] if x.get("operacao") == "Criar Primitivo"])
        ]
        lista_objetos = ["Escultura Cinética", "Prof. Creto (NPC)", "Cachorro Guardião"] + nomes_criados

        objeto_sel = st.selectbox("Objeto Alvo:", lista_objetos)
        operacao = st.selectbox(
            "Operação Geométrica:",
            [
                "Translação (tx, ty, tz)",
                "Rotação Eixos (rx, ry, rz)",
                "Rotação em torno de Ponto Arbitrário P0",
                "Escala (sx, sy, sz)",
                "Espelhamento (Plano / Ponto Arbitrário P0)",
                "Cisalhamento (Shxy, Shxz, Shyz)",
            ],
        )

        c1, c2, c3 = st.columns(3)
        plano_esp = ""
        usar_p0_escala = False

        if operacao.startswith("Escala"):
            vx = c1.number_input("Sx", value=1.2, step=0.1)
            vy = c2.number_input("Sy", value=1.2, step=0.1)
            vz = c3.number_input("Sz", value=1.2, step=0.1)
            usar_p0_escala = st.checkbox("Escalonar em relação ao Ponto Arbitrário P₀", value=False)
        elif operacao.startswith("Espelhamento"):
            plano_esp = st.selectbox(
                "Plano / Centro de Reflexão:",
                [
                    "Plano YZ (inverte X em relação a x₀)",
                    "Plano XZ (inverte Y em relação a y₀)",
                    "Plano XY (inverte Z em relação a z₀)",
                    "Espelhamento Central Pontual em P₀ (-X, -Y, -Z)",
                ],
            )
            vx, vy, vz = 0.0, 0.0, 0.0
        elif operacao.startswith("Cisalhamento"):
            vx = c1.number_input("Sh_xy", value=0.25, step=0.05)
            vy = c2.number_input("Sh_xz", value=0.0, step=0.05)
            vz = c3.number_input("Sh_yz", value=0.0, step=0.05)
        else:
            vx = c1.number_input("X (m ou °)", value=45.0 if "Rotação" in operacao else 1.0, step=1.0)
            vy = c2.number_input("Y (m ou °)", value=0.0, step=1.0)
            vz = c3.number_input("Z (m ou °)", value=0.0, step=1.0)

        p1, p2, p3 = st.columns(3)
        st.caption("📍 Coordenadas do Ponto Arbitrário / Pivô P₀(x₀, y₀, z₀):")
        x0 = p1.number_input("x₀", value=15.0, step=0.5)
        y0 = p2.number_input("y₀", value=0.2, step=0.5)
        z0 = p3.number_input("z₀", value=24.5, step=0.5)

        b1, b2 = st.columns(2)
        if b1.button("✅ Aplicar & Renderizar Cena", type="primary", use_container_width=True):
            st.session_state["creative_transforms"].append({
                "objeto": objeto_sel,
                "operacao": operacao,
                "x": vx, "y": vy, "z": vz,
                "x0": x0, "y0": y0, "z0": z0,
                "plano": plano_esp,
                "usarP0": usar_p0_escala,
            })
            st.rerun()

        if b2.button("🗑️ Resetar Cena Criativa", use_container_width=True):
            st.session_state["creative_transforms"] = []
            st.rerun()

    with col_dir:
        st.markdown("#### 📐 Formulação Matricial Homogênea ($4\\times 4$)")
        st.latex(r"M_{\text{total}} = T(x_0, y_0, z_0) \cdot M_{\text{op}} \cdot T(-x_0, -y_0, -z_0)")
        st.info(
            "**Dica:** Você também pode pressionar **`[T]`** diretamente dentro da janela 3D "
            "para abrir o **Estúdio Criativo Flutuante**, ver o marcador vermelho/amarelo do ponto $P_0$ "
            "na praça e testar rotações e espelhamentos em tempo real!"
        )

        st.markdown("#### 📜 Pilha de Transformações Aplicadas")
        hist = st.session_state["creative_transforms"]
        if not hist:
            st.caption("Nenhuma transformação aplicada ainda.")
        else:
            for idx, item in enumerate(reversed(hist), 1):
                if item.get("operacao") == "Criar Primitivo":
                    st.write(f"**{idx}.** ➕ Criado `{item['primitivo']}` em `({item['x']}, {item['y']}, {item['z']})`")
                else:
                    st.write(
                        f"**{idx}.** `{item['operacao']}` em **{item['objeto']}** → "
                        f"vals=`({item['x']}, {item['y']}, {item['z']})` | P₀=`({item['x0']}, {item['y0']}, {item['z0']})`"
                    )

    return st.session_state["creative_transforms"]
