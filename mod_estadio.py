# mod_estadio.py
# Módulo incremental: Arquibancada, 4 Torres de Refletores, Física de Grab/Drible e Chute Carregado no Campo (X=38, Z=63)

def get_js_estadio() -> str:
    return r"""
(() => {
    const bootInterval = setInterval(() => {
        const _scene = window.CAMPUS?.scene || (typeof scene !== 'undefined' ? scene : null);
        const _player = window.CAMPUS?.player || (typeof player !== 'undefined' ? player : null);
        const _pState = window.CAMPUS?.playerState || null;

        if (!_scene || !_player) return;
        clearInterval(bootInterval);
        initArenaModule(_scene, _player, _pState);
    }, 220);

    function initArenaModule(scene, player, pState) {
        console.log("[MOD] Arena Campus CT carregada: Arquibancada, Refletores e Grab/Chute.");

        const FLOOR_Y = 0.2;
        const CAMPO_X = 38.0;
        const CAMPO_Z = 63.0;
        const CAMPO_W = 24.0;
        const CAMPO_D = 11.0;

        // Localiza a bola já existente no campo do app.py (SphereGeometry r=0.28 perto de X=38, Z=63)
        let ballMesh = null;
        scene.traverse((obj) => {
            if (obj.isMesh && obj.geometry && obj.geometry.type === 'SphereGeometry') {
                if (Math.abs(obj.position.x - CAMPO_X) < 15 && Math.abs(obj.position.z - CAMPO_Z) < 10 && obj.position.y < 1.5) {
                    ballMesh = obj;
                }
            }
        });

        // ==========================================
        // 1. ARQUIBANCADA COBERTA (LADO SUL DO CAMPO: Z = 70.2)
        // ==========================================
        const standGroup = new THREE.Group();
        standGroup.position.set(CAMPO_X, FLOOR_Y, CAMPO_Z + CAMPO_D * 0.5 + 1.8); // Z = 70.3
        scene.add(standGroup);

        const concreteMat = new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.8 });
        const seatMat = new THREE.MeshStandardMaterial({ color: 0x1d4ed8, roughness: 0.45 });
        const steelMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, metalness: 0.65, roughness: 0.35 });

        // 4 Degraus de Arquibancada com assentos azuis UFC
        for (let step = 0; step < 4; step++) {
            const h = 0.42 * (step + 1);
            const zOff = step * 0.65;
            const degrau = new THREE.Mesh(new THREE.BoxGeometry(18.0, h, 0.68), concreteMat);
            degrau.position.set(0, h * 0.5, zOff);
            degrau.castShadow = true;
            degrau.receiveShadow = true;
            standGroup.add(degrau);

            const assento = new THREE.Mesh(new THREE.BoxGeometry(17.6, 0.08, 0.42), seatMat);
            assento.position.set(0, h + 0.04, zOff - 0.05);
            standGroup.add(assento);
        }

        // Pilares traseiros e cobertura metálica inclinada da arquibancada
        [-8.6, -2.9, 2.9, 8.6].forEach((px) => {
            const pilar = new THREE.Mesh(new THREE.BoxGeometry(0.22, 3.6, 0.22), steelMat);
            pilar.position.set(px, 1.8, 2.2);
            pilar.castShadow = true;
            standGroup.add(pilar);
        });
        const cobertura = new THREE.Mesh(
            new THREE.BoxGeometry(18.6, 0.16, 3.2),
            new THREE.MeshStandardMaterial({ color: 0x0f172a, metalness: 0.5, roughness: 0.4 })
        );
        cobertura.position.set(0, 3.65, 1.1);
        cobertura.rotation.x = 0.14;
        cobertura.castShadow = true;
        standGroup.add(cobertura);

        // ==========================================
        // 2. 4 TORRES DE REFLETORES ILUMINANDO O GRAMADO
        // ==========================================
        const floodLights = [];
        const floodBulbs = [];
        let floodOn = true;

        const towerCoords = [
            [CAMPO_X - 11.8, CAMPO_Z - 5.6],
            [CAMPO_X + 11.8, CAMPO_Z - 5.6],
            [CAMPO_X - 11.8, CAMPO_Z + 5.6],
            [CAMPO_X + 11.8, CAMPO_Z + 5.6]
        ];

        towerCoords.forEach(([tx, tz]) => {
            const tower = new THREE.Group();
            tower.position.set(tx, FLOOR_Y, tz);

            const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.20, 7.6, 10), steelMat);
            pole.position.y = 3.8;
            pole.castShadow = true;
            tower.add(pole);

            const rack = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.45, 0.35), steelMat);
            rack.position.y = 7.6;
            rack.lookAt(CAMPO_X, 1.0, CAMPO_Z);
            tower.add(rack);

            const bulbMat = new THREE.MeshBasicMaterial({ color: 0xfef9c3 });
            const bulbPanel = new THREE.Mesh(new THREE.BoxGeometry(1.25, 0.34, 0.08), bulbMat);
            bulbPanel.position.set(0, 0, 0.18);
            rack.add(bulbPanel);
            floodBulbs.push(bulbMat);

            scene.add(tower);

            const spot = new THREE.SpotLight(0xfffbeb, 2.2, 36, Math.PI / 4, 0.45, 1.1);
            spot.position.set(tx, FLOOR_Y + 7.5, tz);
            spot.target.position.set(CAMPO_X, FLOOR_Y, CAMPO_Z);
            scene.add(spot, spot.target);
            floodLights.push(spot);
        });

        // Botão físico dos Refletores na lateral oeste do campo (X=24.5, Z=60.5)
        const switchPost = new THREE.Mesh(
            new THREE.BoxGeometry(0.55, 1.25, 0.55),
            new THREE.MeshStandardMaterial({ color: 0xf59e0b, metalness: 0.4, roughness: 0.35 })
        );
        switchPost.position.set(24.5, FLOOR_Y + 0.625, 60.5);
        switchPost.castShadow = true;
        scene.add(switchPost);

        // ==========================================
        // 3. MECÂNICA DE GRAB / DRIBLE [G] E CHUTE CARREGADO [F]
        // ==========================================
        const arenaHud = document.createElement('div');
        arenaHud.style.cssText = `
            position: fixed; bottom: 102px; left: 50%; transform: translateX(-50%);
            background: rgba(15, 23, 42, 0.92); color: #fef08a; border: 1px solid #facc15;
            padding: 7px 16px; border-radius: 999px; font-family: sans-serif;
            font-size: 12.5px; font-weight: 700; display: none; z-index: 9997;
            pointer-events: none; box-shadow: 0 4px 14px rgba(0,0,0,0.45);
        `;
        document.body.appendChild(arenaHud);

        let hasBallGrabbed = false;
        let kickCharge = 0;
        let isChargingKick = false;
        const customBallVel = new THREE.Vector3(0, 0, 0);

        window.addEventListener('keydown', (e) => {
            const pPos = (pState && pState.pos) ? pState.pos : player.position;

            // [E] perto do painel de refletores
            if (e.code === 'KeyE' && pPos.distanceTo(switchPost.position) < 2.4) {
                floodOn = !floodOn;
                floodLights.forEach(s => { s.visible = floodOn; });
                floodBulbs.forEach(b => b.color.setHex(floodOn ? 0xfef9c3 : 0x334155));
                arenaHud.textContent = floodOn ? '💡 Refletores do Estádio LIGADOS!' : '🌑 Refletores do Estádio DESLIGADOS.';
                arenaHud.style.display = 'block';
                setTimeout(() => { arenaHud.style.display = 'none'; }, 2000);
            }

            // [G] Grab / Conduzir ou Soltar a bola no pé
            if (e.code === 'KeyG' && ballMesh) {
                if (hasBallGrabbed) {
                    hasBallGrabbed = false;
                } else if (pPos.distanceTo(ballMesh.position) < 2.4) {
                    hasBallGrabbed = true;
                    customBallVel.set(0, 0, 0);
                }
            }

            // Segurar [F] carrega força do chute quando estiver com a bola
            if (e.code === 'KeyF' && hasBallGrabbed) {
                isChargingKick = true;
            }
        });

        window.addEventListener('keyup', (e) => {
            if (e.code === 'KeyF' && isChargingKick && ballMesh) {
                isChargingKick = false;
                hasBallGrabbed = false;
                const yaw = pState ? pState.yaw : player.rotation.y;
                const power = 10.0 + kickCharge * 14.0;
                customBallVel.set(Math.sin(yaw) * power, 2.2 + kickCharge * 3.5, Math.cos(yaw) * power);
                kickCharge = 0;
            }
        });

        let lastT = performance.now();
        function updateArena(now) {
            requestAnimationFrame(updateArena);
            const dt = Math.min((now - lastT) / 1000, 0.05);
            lastT = now;

            const pPos = (pState && pState.pos) ? pState.pos : player.position;
            const yaw = pState ? pState.yaw : player.rotation.y;

            if (isChargingKick && hasBallGrabbed) {
                kickCharge = Math.min(1.0, kickCharge + dt * 1.4);
            }

            if (ballMesh) {
                if (hasBallGrabbed) {
                    // Mantém a bola colada nos pés enquanto dribla
                    ballMesh.position.set(
                        pPos.x + Math.sin(yaw) * 0.72,
                        FLOOR_Y + 0.30,
                        pPos.z + Math.cos(yaw) * 0.72
                    );
                    ballMesh.rotation.x += 6.0 * dt;
                } else if (customBallVel.lengthSq() > 0.02) {
                    ballMesh.position.addScaledVector(customBallVel, dt);
                    customBallVel.y -= 14.0 * dt;
                    if (ballMesh.position.y <= FLOOR_Y + 0.30) {
                        ballMesh.position.y = FLOOR_Y + 0.30;
                        customBallVel.y = Math.abs(customBallVel.y) > 1.2 ? -customBallVel.y * 0.45 : 0;
                    }
                    customBallVel.x *= Math.max(0, 1 - 1.6 * dt);
                    customBallVel.z *= Math.max(0, 1 - 1.6 * dt);

                    // Rebate nos limites do campo
                    if (ballMesh.position.x < CAMPO_X - CAMPO_W * 0.5 + 0.4) { ballMesh.position.x = CAMPO_X - CAMPO_W * 0.5 + 0.4; customBallVel.x *= -0.7; }
                    if (ballMesh.position.x > CAMPO_X + CAMPO_W * 0.5 - 0.4) { ballMesh.position.x = CAMPO_X + CAMPO_W * 0.5 - 0.4; customBallVel.x *= -0.7; }
                    if (ballMesh.position.z < CAMPO_Z - CAMPO_D * 0.5 + 0.4) { ballMesh.position.z = CAMPO_Z - CAMPO_D * 0.5 + 0.4; customBallVel.z *= -0.7; }
                    if (ballMesh.position.z > CAMPO_Z + CAMPO_D * 0.5 - 0.4) { ballMesh.position.z = CAMPO_Z + CAMPO_D * 0.5 - 0.4; customBallVel.z *= -0.7; }
                }

                // HUD contextual da Arena
                const inField = Math.abs(pPos.x - CAMPO_X) < 14 && Math.abs(pPos.z - CAMPO_Z) < 8;
                if (inField) {
                    arenaHud.style.display = 'block';
                    if (hasBallGrabbed) {
                        const pct = Math.round(kickCharge * 100);
                        arenaHud.textContent = isChargingKick
                            ? `⚡ Força do Chute: ${pct}% (Solte [F] para chutar!)`
                            : `⚽ Conduzindo bola • Segure [F] para chutar forte • [G] Soltar`;
                    } else if (pPos.distanceTo(ballMesh.position) < 2.4) {
                        arenaHud.textContent = `⚽ Pressione [G] para dominar/conduzir a bola (Grab)`;
                    } else {
                        arenaHud.style.display = 'none';
                    }
                }
            }
        }
        requestAnimationFrame(updateArena);
    }
})();
    """


def render_arena_campus():
    import streamlit as st
    st.subheader("🏟️ Arena Esportiva — Campus CT/UFC")
    st.markdown(
        """
        - **Estrutura 3D integrada ao campo (`X=38, Z=63`):** Arquibancada coberta com 4 degraus de assentos, 4 torres de refletores com iluminação `SpotLight` e painel de acionamento (`[E]` em `X=24.5, Z=60.5`).
        - **Controles de Bola na Arena:**
          - **`[G]` (Grab / Domínio):** Puxa a bola para o pé do avatar para driblar e conduzir pelo gramado.
          - **`[F]` (Segurar e Soltar):** Carrega a barra de força (`0% → 100%`) e dispara o chute com trajetória parabólica.
        """
    )
