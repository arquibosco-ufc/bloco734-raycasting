# mod_modo_criativo.py
import streamlit as st
import streamlit.components.v1 as components
from mod_cena_base import get_html_cena_base
from mod_praca import get_js_praca
from mod_biofilia import get_js_biofilia
from mod_estadio import get_js_estadio


def get_js_estudio_sketchup() -> str:
    """
    Transforma a cena base do Bloco 734 em um Estúdio 3D interativo estilo SketchUp:
    - Inicia automaticamente sem tela de título e com câmera orbital livre (Orbit + Pan + Zoom)
    - Seleção de qualquer objeto 3D da cena por clique (Raycaster) com BoxHelper
    - Shift+Clique define o Ponto Arbitrário P0(x0, y0, z0) diretamente no cenário 3D
    - Translação, Rotação (eixos locais e Ponto Arbitrário P0), Escala, Cisalhamento e Espelhamento
    - Criação de primitivos 3D e exibição da Matriz Homogênea 4x4 ao vivo
    """
    return """
    (function() {
      const CAMPUS = window.CAMPUS;
      if (!CAMPUS || !CAMPUS.scene || !CAMPUS.THREE || !CAMPUS.camera || !CAMPUS.renderer) {
        console.error('[Estúdio 3D] window.CAMPUS não disponível.');
        return;
      }

      const THREE = CAMPUS.THREE;
      const scene = CAMPUS.scene;
      const camera = CAMPUS.camera;
      const renderer = CAMPUS.renderer;
      const dom = renderer.domElement;

      // 1. Pula automaticamente a tela inicial do jogo e esconde HUD de combate/energia
      const startBtn = document.getElementById('btn-start') || document.querySelector('#start-screen button');
      if (startBtn) startBtn.click();
      const startScreen = document.getElementById('start-screen');
      if (startScreen) startScreen.style.display = 'none';

      ['hud-top-left', 'hud-bottom-right', 'stick-walk', 'mobile-controls'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.style.display = 'none';
      });
      if (CAMPUS.player) CAMPUS.player.visible = false;

      // 2. Câmera Orbital Livre (Estilo SketchUp: Arrastar = Orbitar, Botão Direito/Ctrl = Pan, Scroll = Zoom)
      const camTarget = new THREE.Vector3(24.0, 2.2, 22.0);
      let spherical = { radius: 34.0, theta: 0.62, phi: 1.08 };
      let isDragging = false;
      let dragMode = 'orbit'; // 'orbit' | 'pan'
      let prevMouse = { x: 0, y: 0 };
      let downMouse = { x: 0, y: 0 };

      function atualizarCameraOrbital() {
        spherical.phi = Math.max(0.08, Math.min(Math.PI / 2 - 0.03, spherical.phi));
        spherical.radius = Math.max(3.0, Math.min(130.0, spherical.radius));
        const sinPhi = Math.sin(spherical.phi);
        camera.position.set(
          camTarget.x + spherical.radius * sinPhi * Math.sin(spherical.theta),
          camTarget.y + spherical.radius * Math.cos(spherical.phi),
          camTarget.z + spherical.radius * sinPhi * Math.cos(spherical.theta)
        );
        camera.lookAt(camTarget);
      }

      // Garante que o loop da cena respeite nossa câmera orbital
      if (Array.isArray(CAMPUS.updaters)) {
        CAMPUS.updaters.push(() => {
          atualizarCameraOrbital();
        });
      }
      atualizarCameraOrbital();

      // 3. Marcador Visual 3D do Ponto Arbitrário P0(x0, y0, z0)
      const p0Marker = new THREE.Group();
      p0Marker.name = '__P0_MARKER__';
      const p0Sphere = new THREE.Mesh(
        new THREE.SphereGeometry(0.32, 20, 20),
        new THREE.MeshBasicMaterial({ color: 0xf43f5e, depthTest: false })
      );
      const p0Ring = new THREE.Mesh(
        new THREE.RingGeometry(0.45, 0.62, 32),
        new THREE.MeshBasicMaterial({ color: 0xfde047, side: THREE.DoubleSide, depthTest: false })
      );
      p0Ring.rotation.x = -Math.PI / 2;
      const p0Axes = new THREE.AxesHelper(2.6);
      p0Marker.add(p0Sphere, p0Ring, p0Axes);
      p0Marker.position.set(15.0, 0.2, 24.5);
      scene.add(p0Marker);

      // 4. Caixa de Seleção estilo SketchUp (BoxHelper)
      let selectedObj = null;
      const selectionBox = new THREE.BoxHelper(new THREE.Mesh(), 0x38bdf8);
      selectionBox.visible = false;
      selectionBox.name = '__SELECTION_BOX__';
      scene.add(selectionBox);

      function selecionarObjeto(obj) {
        if (!obj) {
          selectedObj = null;
          selectionBox.visible = false;
          document.getElementById('sk-sel-name').textContent = 'Nenhum (clique em um objeto 3D)';
          document.getElementById('sk-matrix').textContent = 'Selecione um objeto para ver M (4×4)';
          return;
        }
        selectedObj = obj;
        selectionBox.setFromObject(obj);
        selectionBox.visible = true;
        const nome = obj.userData.nome || obj.name || `${obj.type} #${obj.id}`;
        document.getElementById('sk-sel-name').textContent = nome;
        atualizarMatrizHUD();
      }

      // 5. Raycaster para clicar nos objetos e definir P0 com Shift+Clique
      const raycaster = new THREE.Raycaster();
      const mouseNDC = new THREE.Vector2();

      function getIntersecoes(clientX, clientY) {
        const rect = dom.getBoundingClientRect();
        mouseNDC.x = ((clientX - rect.left) / rect.width) * 2 - 1;
        mouseNDC.y = -((clientY - rect.top) / rect.height) * 2 + 1;
        raycaster.setFromCamera(mouseNDC, camera);

        const candidatos = [];
        scene.traverse((child) => {
          if (!child.isMesh || !child.visible) return;
          if (child === selectionBox || child.parent === p0Marker) return;
          if (CAMPUS.player && (child === CAMPUS.player || child.parent === CAMPUS.player)) return;
          // Ignora o plano gigante do chão na seleção normal de objetos
          if (child.geometry && child.geometry.type === 'PlaneGeometry' && child.position.y <= 0.05) return;
          candidatos.push(child);
        });
        return raycaster.intersectObjects(candidatos, false);
      }

      function encontrarAlvoTransformavel(mesh) {
        // Sobe até um Group nomeado/relevante (ex.: Escultura Cinética, NPC, Árvore) sem pegar a Scene inteira
        let curr = mesh;
        while (curr.parent && curr.parent !== scene) {
          if (curr.parent.isGroup && curr.parent.children.length <= 25) {
            curr = curr.parent;
          } else {
            break;
          }
        }
        return curr;
      }

      dom.addEventListener('contextmenu', (e) => e.preventDefault());

      dom.addEventListener('mousedown', (e) => {
        isDragging = true;
        downMouse = { x: e.clientX, y: e.clientY };
        prevMouse = { x: e.clientX, y: e.clientY };
        dragMode = (e.button === 2 || e.button === 1 || e.ctrlKey) ? 'pan' : 'orbit';
      });

      window.addEventListener('mousemove', (e) => {
        if (!isDragging) return;
        const dx = e.clientX - prevMouse.x;
        const dy = e.clientY - prevMouse.y;
        prevMouse = { x: e.clientX, y: e.clientY };

        if (dragMode === 'orbit') {
          spherical.theta -= dx * 0.0065;
          spherical.phi -= dy * 0.0065;
        } else {
          // Pan lateral e vertical proporcional à distância
          const forward = new THREE.Vector3();
          camera.getWorldDirection(forward);
          forward.y = 0;
          forward.normalize();
          const right = new THREE.Vector3().crossVectors(forward, new THREE.Vector3(0, 1, 0)).normalize();
          const panSpeed = spherical.radius * 0.0014;
          camTarget.addScaledVector(right, -dx * panSpeed);
          camTarget.y = Math.max(0, camTarget.y + dy * panSpeed);
        }
        atualizarCameraOrbital();
      });

      window.addEventListener('mouseup', (e) => {
        if (!isDragging) return;
        isDragging = false;
        const distClick = Math.hypot(e.clientX - downMouse.x, e.clientY - downMouse.y);

        // Clique simples (sem arrastar) -> Seleciona objeto ou define P0 com Shift
        if (distClick < 5 && e.target === dom) {
          if (e.shiftKey) {
            // Shift + Clique: posiciona o Ponto Arbitrário P0 exatamente no ponto clicado!
            const rect = dom.getBoundingClientRect();
            mouseNDC.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
            mouseNDC.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
            raycaster.setFromCamera(mouseNDC, camera);
            const hitsAll = raycaster.intersectObjects(scene.children, true).filter(
              h => h.object !== selectionBox && h.object.parent !== p0Marker
            );
            if (hitsAll.length > 0) {
              const pt = hitsAll[0].point;
              document.getElementById('sk-x0').value = pt.x.toFixed(2);
              document.getElementById('sk-y0').value = pt.y.toFixed(2);
              document.getElementById('sk-z0').value = pt.z.toFixed(2);
              p0Marker.position.copy(pt);
            }
            return;
          }

          const hits = getIntersecoes(e.clientX, e.clientY);
          if (hits.length > 0) {
            const alvo = encontrarAlvoTransformavel(hits[0].object);
            selecionarObjeto(alvo);
          } else {
            selecionarObjeto(null);
          }
        }
      });

      dom.addEventListener('wheel', (e) => {
        e.preventDefault();
        spherical.radius *= (e.deltaY > 0 ? 1.09 : 0.91);
        atualizarCameraOrbital();
      }, { passive: false });

      // 6. Núcleo Matemático: Transformação Homogênea 4x4 -> M = T(P0) * M_op * T(-P0)
      function aplicarMatrizHomogenea(obj, p0, matOp) {
        if (!obj) return;
        const tNeg = new THREE.Matrix4().makeTranslation(-p0.x, -p0.y, -p0.z);
        const tPos = new THREE.Matrix4().makeTranslation(p0.x, p0.y, p0.z);
        const mFinal = new THREE.Matrix4().multiplyMatrices(tPos, matOp).multiply(tNeg);

        obj.updateMatrix();
        obj.applyMatrix4(mFinal);
        obj.updateMatrixWorld(true);

        if (mFinal.determinant() < 0) {
          obj.traverse((c) => {
            if (c.isMesh && c.material) {
              c.material.side = THREE.DoubleSide;
              c.material.needsUpdate = true;
            }
          });
        }
        selectionBox.setFromObject(obj);
        atualizarMatrizHUD();
      }

      // 7. Painel Estilo SketchUp Flutuante na Tela
      const panel = document.createElement('div');
      panel.id = 'sketchup-studio-panel';
      panel.style.cssText = `
        position: absolute; top: 56px; right: 14px; width: 345px; max-height: 86%;
        overflow-y: auto; background: rgba(9, 14, 28, 0.94); backdrop-filter: blur(10px);
        border: 1px solid #38bdf8; border-left: 4px solid #38bdf8; border-radius: 12px;
        padding: 12px 14px; color: #f8fafc; z-index: 40; font-size: 12px;
        box-shadow: 0 14px 36px rgba(0,0,0,0.75);
      `;
      panel.innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
          <b style="color:#38bdf8; font-size:13.5px;">📐 Inspetor 3D (Modo SketchUp)</b>
          <button id="sk-focus-btn" class="hud-btn" style="padding:3px 8px;" title="Centralizar câmera no objeto">🎯 Focar</button>
        </div>

        <div style="background:#0f172a; border:1px solid #334155; padding:7px 9px; border-radius:8px; margin-bottom:8px;">
          <div style="color:#94a3b8; font-size:11px;">Objeto Selecionado (Clique na cena):</div>
          <div id="sk-sel-name" style="color:#fde047; font-weight:700; margin-top:2px;">Nenhum (clique em um objeto 3D)</div>
        </div>

        <div style="display:grid; grid-template-columns:repeat(4,1fr); gap:4px; margin-bottom:8px;">
          <button id="sk-add-cube" class="hud-btn" style="padding:5px 2px;">+ Cubo</button>
          <button id="sk-add-sphere" class="hud-btn" style="padding:5px 2px;">+ Esfera</button>
          <button id="sk-add-cone" class="hud-btn" style="padding:5px 2px;">+ Cone</button>
          <button id="sk-add-torus" class="hud-btn" style="padding:5px 2px;">+ Toro</button>
        </div>

        <!-- PONTO ARBITRÁRIO P0 -->
        <div style="background:#1e293b; padding:8px; border-radius:8px; margin-bottom:8px; border-left:3px solid #f43f5e;">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <b style="color:#fb7185;">📍 Ponto Arbitrário P₀ (x₀, y₀, z₀)</b>
            <span style="font-size:10px; color:#cbd5e1;">Shift+Clique = Mover P₀</span>
          </div>
          <div style="display:grid; grid-template-columns:1fr 1fr 1fr; gap:4px; margin-top:5px;">
            <input id="sk-x0" type="number" step="0.5" value="15.0" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
            <input id="sk-y0" type="number" step="0.5" value="0.2" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
            <input id="sk-z0" type="number" step="0.5" value="24.5" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
          </div>
        </div>

        <!-- TRANSLAÇÃO -->
        <div style="background:#1e293b; padding:8px; border-radius:8px; margin-bottom:8px;">
          <b style="color:#38bdf8;">🧭 Translação (ΔX, ΔY, ΔZ):</b>
          <div style="display:grid; grid-template-columns:1fr 1fr 1fr; gap:4px; margin-top:4px;">
            <input id="sk-tx" type="number" step="0.5" value="1.0" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
            <input id="sk-ty" type="number" step="0.5" value="0.0" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
            <input id="sk-tz" type="number" step="0.5" value="0.0" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
          </div>
          <button id="sk-btn-trans" class="hud-btn" style="width:100%; margin-top:5px;">Aplicar Translação</button>
        </div>

        <!-- ROTAÇÃO -->
        <div style="background:#1e293b; padding:8px; border-radius:8px; margin-bottom:8px;">
          <b style="color:#facc15;">🔄 Rotação (Rx°, Ry°, Rz°):</b>
          <div style="display:grid; grid-template-columns:1fr 1fr 1fr; gap:4px; margin-top:4px;">
            <input id="sk-rx" type="number" step="15" value="0" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
            <input id="sk-ry" type="number" step="15" value="45" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
            <input id="sk-rz" type="number" step="15" value="0" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
          </div>
          <div style="display:flex; gap:5px; margin-top:5px;">
            <button id="sk-btn-rot-eixo" class="hud-btn" style="flex:1;">Nos Próprios Eixos</button>
            <button id="sk-btn-rot-p0" class="hud-btn" style="flex:1; border-color:#f43f5e; color:#fecdd3;">Em Torno de P₀</button>
          </div>
        </div>

        <!-- ESCALA & ESPELHAMENTO -->
        <div style="background:#1e293b; padding:8px; border-radius:8px; margin-bottom:8px;">
          <b style="color:#4ade80;">📐 Escala (Sx, Sy, Sz) & 🪞 Espelhamento:</b>
          <div style="display:grid; grid-template-columns:1fr 1fr 1fr; gap:4px; margin-top:4px;">
            <input id="sk-sx" type="number" step="0.1" value="1.2" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
            <input id="sk-sy" type="number" step="0.1" value="1.2" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
            <input id="sk-sz" type="number" step="0.1" value="1.2" style="width:100%; background:#0f172a; color:#fff; border:1px solid #475569; border-radius:6px; padding:4px;">
          </div>
          <div style="display:flex; gap:5px; margin-top:5px;">
            <button id="sk-btn-scale" class="hud-btn" style="flex:1;">Escala Local</button>
            <button id="sk-btn-scale-p0" class="hud-btn" style="flex:1; border-color:#f43f5e;">Escala ref. P₀</button>
          </div>
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:4px; margin-top:6px;">
            <button id="sk-esp-yz" class="hud-btn">🪞 Plano YZ (-X em P₀)</button>
            <button id="sk-esp-xz" class="hud-btn">🪞 Plano XZ (-Y em P₀)</button>
            <button id="sk-esp-xy" class="hud-btn">🪞 Plano XY (-Z em P₀)</button>
            <button id="sk-esp-p0" class="hud-btn" style="border-color:#f43f5e; color:#fecdd3;">🪞 Central em P₀</button>
          </div>
        </div>

        <!-- MATRIZ HOMOGÊNEA 4x4 -->
        <div style="background:#020617; border:1px solid #334155; padding:7px; border-radius:8px; font-family:monospace; font-size:10.5px; color:#7dd3fc;">
          <div style="color:#94a3b8; margin-bottom:2px;">Matriz Homogênea 4×4 do Objeto:</div>
          <pre id="sk-matrix" style="margin:0; line-height:1.3;">Selecione um objeto para ver M (4×4)</pre>
        </div>
      `;
      document.body.appendChild(panel);

      // Legenda rápida de controles no canto inferior esquerdo
      const helpBadge = document.createElement('div');
      helpBadge.style.cssText = `
        position:absolute; bottom:14px; left:14px; background:rgba(9,14,28,0.86);
        border:1px solid #334155; border-radius:10px; padding:8px 12px; color:#e2e8f0;
        font-size:11.5px; z-index:40; pointer-events:none;
      `;
      helpBadge.innerHTML = `
        <b>🖱️ Controles Estúdio 3D:</b>
        Clique Esq: <b>Selecionar Objeto</b> •
        Arrastar Esq: <b>Orbitar</b> •
        Arrastar Dir: <b>Mover Câmera (Pan)</b> •
        Scroll: <b>Zoom</b> •
        Shift + Clique: <b>Definir Ponto P₀</b>
      `;
      document.body.appendChild(helpBadge);

      function atualizarMatrizHUD() {
        const pre = document.getElementById('sk-matrix');
        if (!selectedObj || !pre) return;
        selectedObj.updateMatrix();
        const e = selectedObj.matrix.elements;
        const f = (n) => (Math.abs(n) < 1e-4 ? 0 : n).toFixed(2).padStart(6, ' ');
        pre.textContent =
          `[${f(e[0])} ${f(e[4])} ${f(e[8])} ${f(e[12])}]\n` +
          `[${f(e[1])} ${f(e[5])} ${f(e[9])} ${f(e[13])}]\n` +
          `[${f(e[2])} ${f(e[6])} ${f(e[10])} ${f(e[14])}]\n` +
          `[${f(e[3])} ${f(e[7])} ${f(e[11])} ${f(e[15])}]`;
      }

      function getP0() {
        return new THREE.Vector3(
          parseFloat(document.getElementById('sk-x0').value) || 0,
          parseFloat(document.getElementById('sk-y0').value) || 0,
          parseFloat(document.getElementById('sk-z0').value) || 0
        );
      }

      ['sk-x0', 'sk-y0', 'sk-z0'].forEach(id => {
        document.getElementById(id).addEventListener('input', () => {
          p0Marker.position.copy(getP0());
        });
      });

      function criarPrimitivo(tipo, cor) {
        const p0 = getP0();
        let geom, nome;
        if (tipo === 'esfera') {
          geom = new THREE.SphereGeometry(1.1, 24, 24);
          nome = 'Esfera Criada';
        } else if (tipo === 'cone') {
          geom = new THREE.ConeGeometry(1.1, 2.2, 20);
          nome = 'Cone Criado';
        } else if (tipo === 'torus') {
          geom = new THREE.TorusGeometry(1.0, 0.35, 16, 32);
          nome = 'Toro Criado';
        } else {
          geom = new THREE.BoxGeometry(1.8, 1.8, 1.8);
          nome = 'Cubo Criado';
        }
        const mesh = new THREE.Mesh(
          geom,
          new THREE.MeshStandardMaterial({ color: cor, roughness: 0.35, metalness: 0.25 })
        );
        mesh.position.set(p0.x, p0.y + 1.1, p0.z);
        mesh.castShadow = true;
        mesh.receiveShadow = true;
        mesh.userData.nome = nome;
        scene.add(mesh);
        selecionarObjeto(mesh);
      }

      document.getElementById('sk-add-cube').addEventListener('click', () => criarPrimitivo('cubo', 0x38bdf8));
      document.getElementById('sk-add-sphere').addEventListener('click', () => criarPrimitivo('esfera', 0xf43f5e));
      document.getElementById('sk-add-cone').addEventListener('click', () => criarPrimitivo('cone', 0xfacc15));
      document.getElementById('sk-add-torus').addEventListener('click', () => criarPrimitivo('torus', 0xa855f7));

      document.getElementById('sk-focus-btn').addEventListener('click', () => {
        if (!selectedObj) return;
        const box = new THREE.Box3().setFromObject(selectedObj);
        box.getCenter(camTarget);
        spherical.radius = 12.0;
        atualizarCameraOrbital();
      });

      document.getElementById('sk-btn-trans').addEventListener('click', () => {
        if (!selectedObj) return;
        const mT = new THREE.Matrix4().makeTranslation(
          parseFloat(document.getElementById('sk-tx').value) || 0,
          parseFloat(document.getElementById('sk-ty').value) || 0,
          parseFloat(document.getElementById('sk-tz').value) || 0
        );
        aplicarMatrizHomogenea(selectedObj, new THREE.Vector3(0, 0, 0), mT);
      });

      document.getElementById('sk-btn-rot-eixo').addEventListener('click', () => {
        if (!selectedObj) return;
        const box = new THREE.Box3().setFromObject(selectedObj);
        const centro = new THREE.Vector3();
        box.getCenter(centro);
        const euler = new THREE.Euler(
          THREE.MathUtils.degToRad(parseFloat(document.getElementById('sk-rx').value) || 0),
          THREE.MathUtils.degToRad(parseFloat(document.getElementById('sk-ry').value) || 0),
          THREE.MathUtils.degToRad(parseFloat(document.getElementById('sk-rz').value) || 0),
          'XYZ'
        );
        aplicarMatrizHomogenea(selectedObj, centro, new THREE.Matrix4().makeRotationFromEuler(euler));
      });

      document.getElementById('sk-btn-rot-p0').addEventListener('click', () => {
        if (!selectedObj) return;
        const euler = new THREE.Euler(
          THREE.MathUtils.degToRad(parseFloat(document.getElementById('sk-rx').value) || 0),
          THREE.MathUtils.degToRad(parseFloat(document.getElementById('sk-ry').value) || 0),
          THREE.MathUtils.degToRad(parseFloat(document.getElementById('sk-rz').value) || 0),
          'XYZ'
        );
        aplicarMatrizHomogenea(selectedObj, getP0(), new THREE.Matrix4().makeRotationFromEuler(euler));
      });

      document.getElementById('sk-btn-scale').addEventListener('click', () => {
        if (!selectedObj) return;
        const box = new THREE.Box3().setFromObject(selectedObj);
        const centro = new THREE.Vector3();
        box.getCenter(centro);
        const mS = new THREE.Matrix4().makeScale(
          parseFloat(document.getElementById('sk-sx').value) || 1,
          parseFloat(document.getElementById('sk-sy').value) || 1,
          parseFloat(document.getElementById('sk-sz').value) || 1
        );
        aplicarMatrizHomogenea(selectedObj, centro, mS);
      });

      document.getElementById('sk-btn-scale-p0').addEventListener('click', () => {
        if (!selectedObj) return;
        const mS = new THREE.Matrix4().makeScale(
          parseFloat(document.getElementById('sk-sx').value) || 1,
          parseFloat(document.getElementById('sk-sy').value) || 1,
          parseFloat(document.getElementById('sk-sz').value) || 1
        );
        aplicarMatrizHomogenea(selectedObj, getP0(), mS);
      });

      [
        ['sk-esp-yz', -1, 1, 1],
        ['sk-esp-xz', 1, -1, 1],
        ['sk-esp-xy', 1, 1, -1],
        ['sk-esp-p0', -1, -1, -1]
      ].forEach(([id, sx, sy, sz]) => {
        document.getElementById(id).addEventListener('click', () => {
          if (!selectedObj) return;
          aplicarMatrizHomogenea(selectedObj, getP0(), new THREE.Matrix4().makeScale(sx, sy, sz));
        });
      });

      // Seleciona inicialmente a Escultura Cinética (perto de 15, 0.2, 24.5) para já demonstrar
      scene.traverse((c) => {
        if (!selectedObj && c.isGroup && Math.hypot(c.position.x - 15.0, c.position.z - 24.5) < 1.0) {
          c.userData.nome = 'Escultura Cinética (Bloco 734)';
          selecionarObjeto(c);
        }
      });
    })();
    """


def render_aba_modo_criativo(modo_noite=False, ativar_sol=True, ativar_spots=True):
    """
    Renderiza a aba '🎨 Modo Criativo (Estilo SketchUp)' carregando diretamente o
    cenário completo do Bloco 734 com seleção por clique, câmera orbital livre e
    transformações matriciais 4x4 ao vivo.
    """
    st.caption(
        "🎨 **Estúdio 3D Interativo (Estilo SketchUp):** Clique em qualquer objeto do Bloco 734 para selecioná-lo, "
        "use **Shift + Clique** para posicionar o **Ponto Arbitrário $P_0(x_0, y_0, z_0)$** na cena e aplique "
        "Translação, Rotação, Escala ou Espelhamento em tempo real."
    )

    html_estudio = get_html_cena_base(
        modo_noite=modo_noite,
        ativar_sol=ativar_sol,
        ativar_spots=ativar_spots,
    )
    html_estudio = html_estudio.replace("__CSS_EXTRA__", "")

    scripts_estudio = "\n".join([
        f"<script>\n{get_js_praca()}\n</script>",
        f"<script>\n{get_js_biofilia()}\n</script>",
        f"<script>\n{get_js_estadio()}\n</script>",
        f"<script>\n{get_js_estudio_sketchup()}\n</script>",
    ])
    html_estudio = html_estudio.replace("__SCRIPTS_MODULOS__", scripts_estudio)

    components.html(html_estudio, height=700, scrolling=False)
