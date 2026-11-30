# mod_camera_mobile.py
# Módulo de Câmera Mobile Moderna:
# 1. Touch-look livre na metade direita da tela (ponto de toque como âncora de referência)
# 2. Pinch-to-zoom com dois dedos (e scroll do mouse no desktop)
# 3. Spring-Arm Collision (Raycaster aproxima a câmera se houver teto ou parede no caminho)

def get_js_camera_mobile() -> str:
    return r"""
(() => {
    const bootInterval = setInterval(() => {
        const _scene = window.CAMPUS?.scene || (typeof scene !== 'undefined' ? scene : null);
        const _camera = window.CAMPUS?.camera || (typeof camera !== 'undefined' ? camera : null);
        const _player = window.CAMPUS?.player || (typeof player !== 'undefined' ? player : null);
        const _pState = window.CAMPUS?.playerState || null;

        if (!_scene || !_camera || !_player) return;
        clearInterval(bootInterval);
        initModernMobileCamera(_scene, _camera, _player, _pState);
    }, 200);

    function initModernMobileCamera(scene, camera, player, pState) {
        console.log("[MOD] Câmera Mobile (Touch-Look Direito + Pinça + Colisão de Parede/Teto) ativa.");

        // Oculta eventual manivela/joystick direito antigo, se existir
        document.querySelectorAll('[id*="cam"], [class*="cam-stick"], [id*="right-stick"]').forEach(el => {
            if (el.tagName !== 'CANVAS') el.style.display = 'none';
        });

        // Estado da câmera orbital moderna
        const camState = {
            yaw: pState ? pState.yaw : 0,       // Ângulo horizontal
            pitch: 0.34,                         // Inclinação vertical (radianos)
            desiredDist: 6.2,                    // Distância escolhida pelo jogador (pinça/scroll)
            currentDist: 6.2,                    // Distância atual suavizada após colisão
            minDist: 1.6,                        // Zoom máximo de aproximação
            maxDist: 13.5,                       // Zoom máximo de afastamento
            sensitivity: 0.0055
        };

        // Controle de multitoque (Half-Screen Touch Look + Pinch-to-Zoom)
        let lookTouchId = null;
        let lastLookX = 0;
        let lastLookY = 0;
        let initialPinchDist = null;
        let initialDesiredDist = camState.desiredDist;

        function getTouchDistance(t1, t2) {
            const dx = t1.clientX - t2.clientX;
            const dy = t1.clientY - t2.clientY;
            return Math.hypot(dx, dy);
        }

        window.addEventListener('touchstart', (e) => {
            // Se houver 2 dedos na tela -> inicia ajuste de pinça (zoom)
            if (e.touches.length === 2) {
                initialPinchDist = getTouchDistance(e.touches[0], e.touches[1]);
                initialDesiredDist = camState.desiredDist;
                return;
            }

            // Se 1 dedo tocar na metade direita da tela (X > 48% da largura) -> define como centro de referência
            for (let i = 0; i < e.changedTouches.length; i++) {
                const t = e.changedTouches[i];
                if (t.clientX > window.innerWidth * 0.48 && lookTouchId === null) {
                    lookTouchId = t.identifier;
                    lastLookX = t.clientX;
                    lastLookY = t.clientY;
                    break;
                }
            }
        }, { passive: true });

        window.addEventListener('touchmove', (e) => {
            // 1) Gesto de Pinça (2 dedos) -> ajusta distância focal da câmera
            if (e.touches.length === 2 && initialPinchDist !== null) {
                const currentPinch = getTouchDistance(e.touches[0], e.touches[1]);
                const delta = (initialPinchDist - currentPinch) * 0.022; // Afastar dedos aproxima; fechar afasta
                camState.desiredDist = Math.max(
                    camState.minDist,
                    Math.min(camState.maxDist, initialDesiredDist + delta)
                );
                return;
            }

            // 2) Deslize do polegar direito a partir do ponto inicial de toque
            if (lookTouchId !== null) {
                for (let i = 0; i < e.changedTouches.length; i++) {
                    const t = e.changedTouches[i];
                    if (t.identifier === lookTouchId) {
                        const dx = t.clientX - lastLookX;
                        const dy = t.clientY - lastLookY;
                        lastLookX = t.clientX;
                        lastLookY = t.clientY;

                        camState.yaw -= dx * camState.sensitivity;
                        camState.pitch = Math.max(0.08, Math.min(1.22, camState.pitch + dy * camState.sensitivity));
                        break;
                    }
                }
            }
        }, { passive: true });

        window.addEventListener('touchend', (e) => {
            if (e.touches.length < 2) {
                initialPinchDist = null;
            }
            for (let i = 0; i < e.changedTouches.length; i++) {
                if (e.changedTouches[i].identifier === lookTouchId) {
                    lookTouchId = null;
                }
            }
        }, { passive: true });

        // Suporte equivalente no Desktop (Arrastar com botão direito/esquerdo na metade direita + Scroll)
        let mouseDragging = false;
        window.addEventListener('mousedown', (e) => {
            if (e.clientX > window.innerWidth * 0.48) {
                mouseDragging = true;
                lastLookX = e.clientX;
                lastLookY = e.clientY;
            }
        });
        window.addEventListener('mousemove', (e) => {
            if (!mouseDragging) return;
            const dx = e.clientX - lastLookX;
            const dy = e.clientY - lastLookY;
            lastLookX = e.clientX;
            lastLookY = e.clientY;
            camState.yaw -= dx * camState.sensitivity;
            camState.pitch = Math.max(0.08, Math.min(1.22, camState.pitch + dy * camState.sensitivity));
        });
        window.addEventListener('mouseup', () => { mouseDragging = false; });

        window.addEventListener('wheel', (e) => {
            camState.desiredDist = Math.max(
                camState.minDist,
                Math.min(camState.maxDist, camState.desiredDist + e.deltaY * 0.004)
            );
        }, { passive: true });

        // ==========================================
        // SPRING ARM (RAYCASTER PARA TETO E PAREDES)
        // ==========================================
        const raycaster = new THREE.Raycaster();
        const pivotPos = new THREE.Vector3();
        const idealCamPos = new THREE.Vector3();
        const rayDir = new THREE.Vector3();
        let collidableMeshes = [];

        // Coleta malhas sólidas do cenário (paredes, teto do RU, arquibancada, colunas) ignorando o jogador e partículas
        function refreshColliders() {
            const list = [];
            scene.traverse((obj) => {
                if (!obj.isMesh || !obj.visible) return;
                // Ignora o próprio avatar, filhos do avatar e esferas pequenas (partículas/bola)
                let isPlayerPart = false;
                obj.traverseAncestors((anc) => { if (anc === player) isPlayerPart = true; });
                if (isPlayerPart || obj === player) return;
                if (obj.geometry && obj.geometry.type === 'SphereGeometry') return;
                list.push(obj);
            });
            collidableMeshes = list;
        }
        setTimeout(refreshColliders, 1200);
        setInterval(refreshColliders, 5000);

        let lastTime = performance.now();

        function updateModernCamera(now) {
            requestAnimationFrame(updateModernCamera);
            const dt = Math.min((now - lastTime) / 1000, 0.05);
            lastTime = now;

            const pPos = (pState && pState.pos) ? pState.pos : player.position;
            // Detecta se a câmera ortográfica/isométrica está ativa
            const isOrtho = window.CAMPUS?.cameraOrtho && (
                (typeof projMode !== 'undefined' && projMode === 'isometrica') ||
                camera.isOrthographicCamera
            );

            // Garante o plano de corte horizontal em toda a cena (inclusive módulos externos como o Refeitório)
            if (window.CAMPUS?.renderer) {
                window.CAMPUS.renderer.localClippingEnabled = true;
                if (isOrtho) {
                    const pY = (pState && pState.pos) ? pState.pos.y : player.position.y;
                    window.CAMPUS.renderer.clippingPlanes = [
                        new THREE.Plane(new THREE.Vector3(0, -1, 0), pY + 2.35)
                    ];
                } else if (window.CAMPUS.renderer.clippingPlanes.length > 0) {
                    window.CAMPUS.renderer.clippingPlanes = [];
                }
            }

            // Ponto de pivô na altura dos ombros/cabeça do personagem
            pivotPos.set(pPos.x, pPos.y + 1.45, pPos.z);

            // Posição ideal da câmera sem obstáculos
            const horizDist = Math.cos(camState.pitch) * camState.desiredDist;
            const vertOffset = Math.sin(camState.pitch) * camState.desiredDist;

            idealCamPos.set(
                pivotPos.x - Math.sin(camState.yaw) * horizDist,
                pivotPos.y + vertOffset,
                pivotPos.z - Math.cos(camState.yaw) * horizDist
            );

            // Dispara raio do ombro do jogador até a câmera ideal para detectar parede ou teto
            rayDir.subVectors(idealCamPos, pivotPos);
            const maxRayDist = rayDir.length();
            let safeDist = camState.desiredDist;

            if (maxRayDist > 0.01 && collidableMeshes.length > 0) {
                rayDir.normalize();
                raycaster.set(pivotPos, rayDir);
                raycaster.near = 0.25;
                raycaster.far = maxRayDist;

                const hits = raycaster.intersectObjects(collidableMeshes, false);
                if (hits.length > 0) {
                    // Aproxima a câmera 0.35m antes da parede/teto para não atravessar a geometria
                    safeDist = Math.max(0.95, hits[0].distance - 0.35);
                }
            }

            // Evita também que a câmera afunde abaixo do piso (Y = 0.45)
            const minCamY = 0.45;
            if (pivotPos.y + Math.sin(camState.pitch) * safeDist < minCamY) {
                safeDist = Math.max(0.95, (minCamY - pivotPos.y) / Math.max(0.15, Math.sin(camState.pitch)));
            }

            // Suavização rápida ao aproximar (evita clipping) e suave ao afastar
            const lerpSpeed = safeDist < camState.currentDist ? 22.0 : 9.0;
            camState.currentDist += (safeDist - camState.currentDist) * Math.min(1, lerpSpeed * dt);

            const finalHoriz = Math.cos(camState.pitch) * camState.currentDist;
            const finalVert = Math.sin(camState.pitch) * camState.currentDist;

            camera.position.set(
                pivotPos.x - Math.sin(camState.yaw) * finalHoriz,
                pivotPos.y + finalVert,
                pivotPos.z - Math.cos(camState.yaw) * finalHoriz
            );
            camera.lookAt(pivotPos);

            // Sincroniza ângulo da câmera caso o controle de movimento esquerdo use o yaw da câmera
            if (window.CAMPUS) {
                window.CAMPUS.cameraYaw = camState.yaw;
            }
        }

        requestAnimationFrame(updateModernCamera);
    }
})();
    """
