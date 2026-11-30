# mod_camera_mobile.py
# Módulo de Câmera Mobile & Desktop Unificada:
# 1. Multitoque independente: dedo esquerdo no stick-walk + dedo direito girando a câmera ao mesmo tempo
# 2. Pinch-to-zoom inteligente (ativa apenas quando os 2 dedos estão na área livre, fora da alavanca)
# 3. Sincronização direta com pState.camYaw (WASD e analógico sempre alinhados com a câmera)
# 4. Spring-Arm Collision (aproxima a câmera se houver teto ou parede no caminho)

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
        console.log("[MOD] Câmera Unificada (Multitoque Independente + Sync WASD + Spring-Arm) ativa.");

        const stickWalkEl = document.getElementById('stick-walk');

        // Estado da câmera orbital sincronizado com o ângulo inicial do jogo (atrás do personagem)
        const camState = {
            yaw: (pState && typeof pState.camYaw === 'number') ? pState.camYaw : Math.PI,
            pitch: (pState && typeof pState.camPitch === 'number') ? pState.camPitch : 0.34,
            desiredDist: 6.6,
            currentDist: 6.6,
            minDist: 1.6,
            maxDist: 14.5,
            sensitivityTouch: 0.0062,
            sensitivityMouse: 0.0058
        };

        // Rastreamento independente de toques:
        // - Toques na alavanca esquerda (#stick-walk) são ignorados pela câmera
        // - Toques na área direita/livre controlam rotação ou pinça (zoom)
        let lookTouchId = null;
        let lastLookX = 0;
        let lastLookY = 0;
        let initialPinchDist = null;
        let initialDesiredDist = camState.desiredDist;

        function isWalkStickTouch(touch) {
            if (!stickWalkEl) return false;
            const target = touch.target;
            if (target && (target === stickWalkEl || stickWalkEl.contains(target))) return true;
            // Fallback por região do analógico esquerdo (canto inferior esquerdo)
            const r = stickWalkEl.getBoundingClientRect();
            if (r.width > 0) {
                const pad = 18;
                if (
                    touch.clientX >= r.left - pad && touch.clientX <= r.right + pad &&
                    touch.clientY >= r.top - pad && touch.clientY <= r.bottom + pad
                ) {
                    return true;
                }
            }
            return false;
        }

        function isHudElement(target) {
            if (!target || !target.closest) return false;
            return Boolean(target.closest('button, input, a, #hud-top-right, #hud-bottom-right, #hud-bottom-left, #pause-modal, #creto-modal, #summary-modal, #arcade-start-overlay, #character-select-overlay'));
        }

        function getFreeCameraTouches(touchList) {
            const free = [];
            for (let i = 0; i < touchList.length; i++) {
                const t = touchList[i];
                if (!isWalkStickTouch(t) && !isHudElement(t.target)) {
                    free.push(t);
                }
            }
            return free;
        }

        function getTouchDistance(t1, t2) {
            return Math.hypot(t1.clientX - t2.clientX, t1.clientY - t2.clientY);
        }

        window.addEventListener('touchstart', (e) => {
            const freeTouches = getFreeCameraTouches(e.touches);

            // Pinça (Zoom) só dispara se houver 2 dedos LIVRES na tela (não conta o dedo do analógico esquerdo!)
            if (freeTouches.length >= 2) {
                initialPinchDist = getTouchDistance(freeTouches[0], freeTouches[1]);
                initialDesiredDist = camState.desiredDist;
                lookTouchId = null;
                return;
            }

            // Se ainda não há dedo girando a câmera, captura o toque livre (região direita ou livre)
            if (lookTouchId === null && freeTouches.length === 1) {
                const t = freeTouches[0];
                // Evita capturar toques acidentais na borda extrema esquerda destinados à movimentação
                if (t.clientX >= window.innerWidth * 0.35 || !isWalkStickTouch(t)) {
                    lookTouchId = t.identifier;
                    lastLookX = t.clientX;
                    lastLookY = t.clientY;
                }
            }
        }, { passive: true });

        window.addEventListener('touchmove', (e) => {
            const freeTouches = getFreeCameraTouches(e.touches);

            // 1) Gesto de Pinça com 2 dedos livres -> Zoom
            if (freeTouches.length >= 2 && initialPinchDist !== null) {
                const currentPinch = getTouchDistance(freeTouches[0], freeTouches[1]);
                const delta = (initialPinchDist - currentPinch) * 0.022;
                camState.desiredDist = Math.max(
                    camState.minDist,
                    Math.min(camState.maxDist, initialDesiredDist + delta)
                );
                return;
            }

            // 2) Rotação da câmera pelo dedo livre (mesmo enquanto o outro dedo segura a alavanca esquerda!)
            if (lookTouchId !== null) {
                for (let i = 0; i < e.changedTouches.length; i++) {
                    const t = e.changedTouches[i];
                    if (t.identifier === lookTouchId) {
                        const dx = t.clientX - lastLookX;
                        const dy = t.clientY - lastLookY;
                        lastLookX = t.clientX;
                        lastLookY = t.clientY;

                        camState.yaw -= dx * camState.sensitivityTouch;
                        camState.pitch = Math.max(0.06, Math.min(1.25, camState.pitch + dy * camState.sensitivityTouch));
                        break;
                    }
                }
            }
        }, { passive: true });

        window.addEventListener('touchend', (e) => {
            const freeTouches = getFreeCameraTouches(e.touches);
            if (freeTouches.length < 2) {
                initialPinchDist = null;
            }
            for (let i = 0; i < e.changedTouches.length; i++) {
                if (e.changedTouches[i].identifier === lookTouchId) {
                    lookTouchId = null;
                }
            }
            // Se sobrou 1 dedo livre após terminar uma pinça, reassume suavemente a rotação
            if (lookTouchId === null && freeTouches.length === 1) {
                lookTouchId = freeTouches[0].identifier;
                lastLookX = freeTouches[0].clientX;
                lastLookY = freeTouches[0].clientY;
            }
        }, { passive: true });

        window.addEventListener('touchcancel', () => {
            lookTouchId = null;
            initialPinchDist = null;
        }, { passive: true });

        // ==========================================
        // CONTROLE NO DESKTOP (Arrastar em qualquer ponto do canvas + Scroll)
        // ==========================================
        let mouseDragging = false;
        window.addEventListener('mousedown', (e) => {
            if (isHudElement(e.target)) return;
            if (e.target && e.target.tagName === 'CANVAS') {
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
            camState.yaw -= dx * camState.sensitivityMouse;
            camState.pitch = Math.max(0.06, Math.min(1.25, camState.pitch + dy * camState.sensitivityMouse));
        });
        window.addEventListener('mouseup', () => { mouseDragging = false; });

        window.addEventListener('wheel', (e) => {
            if (isHudElement(e.target)) return;
            camState.desiredDist = Math.max(
                camState.minDist,
                Math.min(camState.maxDist, camState.desiredDist + e.deltaY * 0.005)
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

        function refreshColliders() {
            const list = [];
            scene.traverse((obj) => {
                if (!obj.isMesh || !obj.visible) return;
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

            // Se o jogo mudou o ângulo via atalhos (ex.: Pontos de Fuga / Isométrica), acompanha
            if (pState && Math.abs(pState.camYaw - camState.yaw) > 0.0001 && !mouseDragging && lookTouchId === null) {
                camState.yaw = pState.camYaw;
            }

            const pPos = (pState && pState.pos) ? pState.pos : player.position;
            const isOrtho = window.CAMPUS?.cameraOrtho && (
                (typeof projMode !== 'undefined' && projMode === 'isometrica') ||
                camera.isOrthographicCamera
            );

            // Plano de corte horizontal na vista Isométrica para ver abaixo dos tetos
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

            pivotPos.set(pPos.x, pPos.y + 1.45, pPos.z);

            const horizDist = Math.cos(camState.pitch) * camState.desiredDist;
            const vertOffset = Math.sin(camState.pitch) * camState.desiredDist;

            idealCamPos.set(
                pivotPos.x + Math.sin(camState.yaw) * horizDist,
                pivotPos.y + vertOffset,
                pivotPos.z + Math.cos(camState.yaw) * horizDist
            );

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
                    safeDist = Math.max(0.95, hits[0].distance - 0.35);
                }
            }

            const minCamY = 0.45;
            if (pivotPos.y + Math.sin(camState.pitch) * safeDist < minCamY) {
                safeDist = Math.max(0.95, (minCamY - pivotPos.y) / Math.max(0.15, Math.sin(camState.pitch)));
            }

            const lerpSpeed = safeDist < camState.currentDist ? 22.0 : 9.0;
            camState.currentDist += (safeDist - camState.currentDist) * Math.min(1, lerpSpeed * dt);

            const finalHoriz = Math.cos(camState.pitch) * camState.currentDist;
            const finalVert = Math.sin(camState.pitch) * camState.currentDist;

            camera.position.set(
                pivotPos.x + Math.sin(camState.yaw) * finalHoriz,
                pivotPos.y + finalVert,
                pivotPos.z + Math.cos(camState.yaw) * finalHoriz
            );
            camera.lookAt(pivotPos);

            // SINCRONIZAÇÃO CRÍTICA: alimenta pState.camYaw para que W/A/S/D e o Analógico Esquerdo
            // movam o personagem exatamente na direção em que a câmera está apontando!
            if (pState) {
                pState.camYaw = camState.yaw;
                pState.camPitch = camState.pitch;
            }
            if (window.CAMPUS) {
                window.CAMPUS.cameraYaw = camState.yaw;
            }
        }

        requestAnimationFrame(updateModernCamera);
    }
})();
    """
