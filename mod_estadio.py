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
        // 1. ARQUIBANCADA SÓLIDA, ESCALÁVEL E SENTÁVEL (LADO SUL: Z = 70.3)
        // ==========================================
        const STAND_X = CAMPO_X;
        const STAND_Z = CAMPO_Z + CAMPO_D * 0.5 + 1.8; // 70.3
        const standGroup = new THREE.Group();
        standGroup.position.set(STAND_X, FLOOR_Y, STAND_Z);
        scene.add(standGroup);

        const concreteMat = new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.8 });
        const seatMat = new THREE.MeshStandardMaterial({ color: 0x1d4ed8, roughness: 0.45 });
        const steelMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, metalness: 0.65, roughness: 0.35 });

        // Lista de caixas físicas de cada degrau e parede traseira
        const standSteps = [];
        const STEP_WIDTH = 18.0;
        const STEP_DEPTH = 0.68;
        const STEP_RISE = 0.42;

        for (let step = 0; step < 4; step++) {
            const h = STEP_RISE * (step + 1);
            const zOff = step * 0.65;

            const degrau = new THREE.Mesh(new THREE.BoxGeometry(STEP_WIDTH, h, STEP_DEPTH), concreteMat);
            degrau.position.set(0, h * 0.5, zOff);
            degrau.castShadow = true;
            degrau.receiveShadow = true;
            standGroup.add(degrau);

            const assento = new THREE.Mesh(new THREE.BoxGeometry(STEP_WIDTH - 0.4, 0.08, 0.42), seatMat);
            assento.position.set(0, h + 0.04, zOff - 0.05);
            standGroup.add(assento);

            // Registra limites mundiais do degrau para colisão e subida
            standSteps.push({
                index: step,
                minX: STAND_X - STEP_WIDTH * 0.5,
                maxX: STAND_X + STEP_WIDTH * 0.5,
                minZ: STAND_Z + zOff - STEP_DEPTH * 0.5,
                maxZ: STAND_Z + zOff + STEP_DEPTH * 0.5,
                topY: FLOOR_Y + h + 0.08,
                seatZ: STAND_Z + zOff - 0.05
            });
        }

        // Guarda-corpo traseiro para impedir queda por trás do 4º degrau
        const backRail = new THREE.Mesh(new THREE.BoxGeometry(STEP_WIDTH, 1.0, 0.14), steelMat);
        backRail.position.set(0, STEP_RISE * 4 + 0.5, 3 * 0.65 + 0.32);
        standGroup.add(backRail);

        // Pilares traseiros e cobertura metálica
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

        // Estado de subida e assento na arquibancada
        let currentStandY = FLOOR_Y;
        let isSittingOnStand = false;
        let activeStep = null;

        const standPrompt = document.createElement('div');
        standPrompt.style.cssText = `
            position: fixed; bottom: 138px; left: 50%; transform: translateX(-50%);
            background: rgba(30, 58, 138, 0.94); color: #bfdbfe; border: 1px solid #60a5fa;
            padding: 7px 16px; border-radius: 999px; font-family: sans-serif;
            font-size: 12.5px; font-weight: 700; display: none; z-index: 9998;
            pointer-events: none; box-shadow: 0 4px 12px rgba(0,0,0,0.4);
        `;
        document.body.appendChild(standPrompt);

        window.addEventListener('keydown', (e) => {
            // [E] Sentar ou levantar quando estiver em cima de um degrau
            if (e.code === 'KeyE' && activeStep) {
                isSittingOnStand = !isSittingOnStand;
                if (isSittingOnStand) {
                    if (pState) pState.yaw = Math.PI; // Vira de frente para o campo (Norte: -Z)
                }
            }
            // Levanta automaticamente se apertar movimento ou pulo
            if (isSittingOnStand && ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space'].includes(e.code)) {
                isSittingOnStand = false;
            }
        });

        function updateBleachers(dt, pPos) {
            const R = 0.34; // Raio de colisão do avatar
            let targetStep = null;

            for (const st of standSteps) {
                const insideX = pPos.x > st.minX - R && pPos.x < st.maxX + R;
                const insideZ = pPos.z > st.minZ - R && pPos.z < st.maxZ + R;
                if (!insideX || !insideZ) continue;

                const heightDiff = st.topY - currentStandY;

                if (heightDiff <= 0.55) {
                    // Degrau alcançável (auto-step de 1 degrau por vez): escolhe o mais alto onde pisou
                    if (!targetStep || st.topY > targetStep.topY) {
                        targetStep = st;
                    }
                } else {
                    // Parede alta (tentando entrar por trás ou pela lateral alta): empurra para fora (colisão sólida)
                    const penLeft = (pPos.x + R) - st.minX;
                    const penRight = st.maxX - (pPos.x - R);
                    const penFront = (pPos.z + R) - st.minZ;
                    const penBack = st.maxZ - (pPos.z - R);
                    const minPen = Math.min(penLeft, penRight, penFront, penBack);

                    if (minPen === penLeft) pPos.x = st.minX - R;
                    else if (minPen === penRight) pPos.x = st.maxX + R;
                    else if (minPen === penFront) pPos.z = st.minZ - R;
                    else pPos.z = st.maxZ + R;
                }
            }

            // Bloqueia passagem pelo guarda-corpo traseiro do topo
            const railZ = STAND_Z + 3 * 0.65 + 0.25;
            if (pPos.x > STAND_X - STEP_WIDTH * 0.5 && pPos.x < STAND_X + STEP_WIDTH * 0.5 &&
                currentStandY > FLOOR_Y + STEP_RISE * 3 && pPos.z > railZ - R && pPos.z < railZ + 0.4) {
                pPos.z = railZ - R;
            }

            activeStep = targetStep;
            const desiredY = targetStep ? targetStep.topY : FLOOR_Y;

            // Interpola subida/descida dos degraus de forma suave
            currentStandY += (desiredY - currentStandY) * Math.min(1, 18 * dt);

            if (isSittingOnStand && activeStep) {
                // Posiciona sentado sobre o assento azul olhando para o campo
                pPos.z = activeStep.seatZ;
                pPos.y = activeStep.topY - 0.34;
                if (pState) pState.yaw = Math.PI;
                player.position.set(pPos.x, pPos.y, pPos.z);
                player.rotation.y = Math.PI;

                standPrompt.textContent = '🪑 Assistindo ao jogo na arquibancada • [E] ou [WASD] Levantar';
                standPrompt.style.display = 'block';
            } else {
                isSittingOnStand = false;
                if (targetStep || currentStandY > FLOOR_Y + 0.02) {
                    pPos.y = currentStandY;
                    player.position.y = currentStandY;
                }
                if (activeStep) {
                    standPrompt.textContent = `🏟️ Degrau ${activeStep.index + 1}/4 • Pressione [E] para sentar`;
                    standPrompt.style.display = 'block';
                } else {
                    standPrompt.style.display = 'none';
                }
            }
        }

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
        // 3. JOGABILIDADE DE FUTEBOL: DRIBLE, BOTE DO RIVAL E RESET REAL DE GOL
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

        const scoreBoard = document.createElement('div');
        scoreBoard.style.cssText = `
            position: fixed; top: 44px; left: 50%; transform: translateX(-50%);
            background: rgba(15, 23, 42, 0.92); color: #fff; border: 1px solid #38bdf8;
            padding: 6px 18px; border-radius: 999px; font-family: sans-serif;
            font-size: 13px; font-weight: 800; display: none; z-index: 9997;
            pointer-events: none; letter-spacing: 0.5px;
        `;
        document.body.appendChild(scoreBoard);

        let playerGoals = 0;
        let rivalGoals = 0;
        function updateScoreUI(banner = '') {
            scoreBoard.textContent = banner
                ? `🎉 ${banner} | VOCÊ ${playerGoals} × ${rivalGoals} RIVAL`
                : `⚽ ARENA UFC: VOCÊ ${playerGoals} × ${rivalGoals} RIVAL`;
        }
        updateScoreUI();

        // Rival marcador
        const rival = new THREE.Group();
        const rBody = new THREE.Mesh(
            new THREE.CylinderGeometry(0.26, 0.28, 1.1, 12),
            new THREE.MeshStandardMaterial({ color: 0xdc2626 })
        );
        rBody.position.y = 0.78;
        rBody.castShadow = true;
        const rHead = new THREE.Mesh(
            new THREE.SphereGeometry(0.22, 12, 12),
            new THREE.MeshStandardMaterial({ color: 0xf1c27d })
        );
        rHead.position.y = 1.55;
        rival.add(rBody, rHead);
        rival.position.set(CAMPO_X + 5.0, FLOOR_Y, CAMPO_Z);
        scene.add(rival);

        // Estados da partida
        let ballOwner = 'none';      // 'none' | 'player' | 'rival'
        let stealCooldown = 0;       // Evita troca instantânea no mesmo frame
        let kickLockTimer = 0;       // Tempo livre após chute
        let goalPauseTimer = 0;      // Trava pós-gol (bola desaparece e só reaparece no centro)
        let kickCharge = 0;
        let isChargingKick = false;
        const customBallVel = new THREE.Vector3(0, 0, 0);

        const GOAL_EAST_X = CAMPO_X + CAMPO_W * 0.5 - 0.35; // Gol da direita (alvo do jogador)
        const GOAL_WEST_X = CAMPO_X - CAMPO_W * 0.5 + 0.35; // Gol da esquerda (alvo do rival)
        const GOAL_HALF_W = 2.1;

        function setPlayerCoords(x, y, z) {
            if (pState && pState.pos) pState.pos.set(x, y, z);
            player.position.set(x, y, z);
        }

        // Dispara o gol UMA ÚNICA VEZ, some com a bola e reseta as posições
        function triggerGoal(scorer) {
            if (goalPauseTimer > 0) return; // Bloqueia qualquer contagem duplicada

            goalPauseTimer = 2.2; // 2.2s de comemoração com a bola oculta
            ballOwner = 'none';
            isChargingKick = false;
            kickCharge = 0;
            customBallVel.set(0, 0, 0);

            if (scorer === 'player') {
                playerGoals += 1;
                updateScoreUI('GOOOOL SEU!');
            } else {
                rivalGoals += 1;
                updateScoreUI('GOL DO RIVAL!');
            }

            // Some com a bola imediatamente e tira ela da linha do gol
            if (ballMesh) {
                ballMesh.visible = false;
                ballMesh.position.set(CAMPO_X, FLOOR_Y + 0.30, CAMPO_Z);
            }

            // Recua jogador e rival para o kickoff no meio-campo
            setPlayerCoords(CAMPO_X - 4.0, FLOOR_Y, CAMPO_Z);
            rival.position.set(CAMPO_X + 4.5, FLOOR_Y, CAMPO_Z);
        }

        function getAssistedShotDir(pPos, yaw) {
            const rawDir = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw)).normalize();
            const targetZ = rival.position.z > CAMPO_Z ? CAMPO_Z - 1.15 : CAMPO_Z + 1.15;
            const goalTarget = new THREE.Vector3(GOAL_EAST_X, 0, targetZ);
            const toGoal = goalTarget.sub(new THREE.Vector3(pPos.x, 0, pPos.z)).normalize();
            if (rawDir.dot(toGoal) > 0.62) {
                return rawDir.lerp(toGoal, 0.75).normalize();
            }
            return rawDir;
        }

        window.addEventListener('keydown', (e) => {
            const pPos = (pState && pState.pos) ? pState.pos : player.position;

            if (e.code === 'KeyE' && pPos.distanceTo(switchPost.position) < 2.4) {
                floodOn = !floodOn;
                floodLights.forEach(s => { s.visible = floodOn; });
                floodBulbs.forEach(b => b.color.setHex(floodOn ? 0xfef9c3 : 0x334155));
                arenaHud.textContent = floodOn ? '💡 Refletores LIGADOS!' : '🌑 Refletores DESLIGADOS.';
                arenaHud.style.display = 'block';
                setTimeout(() => { arenaHud.style.display = 'none'; }, 2000);
            }

            if (goalPauseTimer > 0) return;

            // [G] Alterna Grab / Soltar ou dá o bote no rival
            if (e.code === 'KeyG' && ballMesh) {
                if (ballOwner === 'player') {
                    ballOwner = 'none';
                    kickLockTimer = 0.6;
                } else if (ballOwner === 'rival' && pPos.distanceTo(rival.position) < 2.2) {
                    ballOwner = 'player';
                    stealCooldown = 1.1;
                } else if (ballOwner === 'none' && pPos.distanceTo(ballMesh.position) < 2.2) {
                    ballOwner = 'player';
                    customBallVel.set(0, 0, 0);
                }
            }

            // [F] Carrega o chute
            if (e.code === 'KeyF' && ballOwner === 'player') {
                isChargingKick = true;
            }
        });

        window.addEventListener('keyup', (e) => {
            if (e.code === 'KeyF' && isChargingKick && ballMesh) {
                isChargingKick = false;
                if (ballOwner === 'player' && goalPauseTimer <= 0) {
                    const pPos = (pState && pState.pos) ? pState.pos : player.position;
                    const yaw = pState ? pState.yaw : player.rotation.y;
                    const shotDir = getAssistedShotDir(pPos, yaw);

                    const power = 14.0 + kickCharge * 10.0;
                    const lift = 0.7 + kickCharge * 1.3;
                    customBallVel.set(shotDir.x * power, lift, shotDir.z * power);

                    ballOwner = 'none';
                    kickLockTimer = 0.45;
                    stealCooldown = 0.7;
                }
                kickCharge = 0;
            }
        });

        let lastT = performance.now();
        function updateArena(now) {
            requestAnimationFrame(updateArena);
            const dt = Math.min((now - lastT) / 1000, 0.05);
            lastT = now;

            const pPos = (pState && pState.pos) ? pState.pos : player.position;
            updateBleachers(dt, pPos);
            const yaw = pState ? pState.yaw : player.rotation.y;

            if (stealCooldown > 0) stealCooldown -= dt;
            if (kickLockTimer > 0) kickLockTimer -= dt;
            if (isChargingKick && ballOwner === 'player') {
                kickCharge = Math.min(1.0, kickCharge + dt * 1.6);
            }

            const inField = Math.abs(pPos.x - CAMPO_X) < 14 && Math.abs(pPos.z - CAMPO_Z) < 8;
            scoreBoard.style.display = inField ? 'block' : 'none';

            if (!ballMesh) return;

            // Durante a pausa pós-gol: bola fica invisível no centro até o tempo acabar
            if (goalPauseTimer > 0) {
                goalPauseTimer -= dt;
                ballMesh.visible = false;
                ballMesh.position.set(CAMPO_X, FLOOR_Y + 0.30, CAMPO_Z);
                if (goalPauseTimer <= 0) {
                    ballMesh.visible = true;
                    updateScoreUI();
                }
                return;
            }

            // 1) POSSE AUTOMÁTICA AO ENCOSTAR NA BOLA LIVRE
            if (ballOwner === 'none' && kickLockTimer <= 0) {
                const dPlayer = pPos.distanceTo(ballMesh.position);
                const dRival = rival.position.distanceTo(ballMesh.position);
                if (dPlayer < 1.35 && dPlayer <= dRival) {
                    ballOwner = 'player';
                    customBallVel.set(0, 0, 0);
                } else if (dRival < 1.35) {
                    ballOwner = 'rival';
                    customBallVel.set(0, 0, 0);
                }
            }

            // 2) DISPUTA DE BOLA REAL (RIVAL TOMA A BOLA SE ENCOSTAR EM VOCÊ!)
            if (stealCooldown <= 0) {
                const distPlayers = pPos.distanceTo(rival.position);
                if (ballOwner === 'player' && distPlayers < 1.25) {
                    // Rival deu o bote e tomou a bola!
                    ballOwner = 'rival';
                    isChargingKick = false;
                    kickCharge = 0;
                    stealCooldown = 1.1;
                } else if (ballOwner === 'rival' && distPlayers < 1.25) {
                    // Você deu o bote e recuperou a bola!
                    ballOwner = 'player';
                    stealCooldown = 1.1;
                }
            }

            // 3) ATUALIZA POSIÇÃO DA BOLA CONFORME O DONO
            if (ballOwner === 'player') {
                ballMesh.position.set(
                    pPos.x + Math.sin(yaw) * 0.72,
                    FLOOR_Y + 0.30,
                    pPos.z + Math.cos(yaw) * 0.72
                );
                ballMesh.rotation.x += 5.0 * dt;
            } else if (ballOwner === 'rival') {
                // Rival ataca o gol esquerdo
                const toWestGoal = new THREE.Vector3(GOAL_WEST_X, FLOOR_Y, CAMPO_Z).sub(rival.position);
                toWestGoal.y = 0;
                const distToGoal = toWestGoal.length();
                toWestGoal.normalize();

                rival.position.addScaledVector(toWestGoal, 4.1 * dt);
                rival.lookAt(rival.position.x + toWestGoal.x, FLOOR_Y, rival.position.z + toWestGoal.z);

                ballMesh.position.set(
                    rival.position.x + toWestGoal.x * 0.72,
                    FLOOR_Y + 0.30,
                    rival.position.z + toWestGoal.z * 0.72
                );

                // Rival chuta ao chegar perto da área
                if (distToGoal < 5.2) {
                    ballOwner = 'none';
                    kickLockTimer = 0.5;
                    customBallVel.set(-13.5, 0.9, (Math.random() - 0.5) * 2.6);
                }
            } else {
                // Bola livre
                ballMesh.position.addScaledVector(customBallVel, dt);
                if (ballMesh.position.y > FLOOR_Y + 0.30 || customBallVel.y > 0) {
                    customBallVel.y -= 15.0 * dt;
                }
                if (ballMesh.position.y <= FLOOR_Y + 0.30) {
                    ballMesh.position.y = FLOOR_Y + 0.30;
                    customBallVel.y = Math.abs(customBallVel.y) > 1.2 ? -customBallVel.y * 0.4 : 0;
                }
                customBallVel.x *= Math.max(0, 1 - 1.3 * dt);
                customBallVel.z *= Math.max(0, 1 - 1.3 * dt);
            }

            // 4) IA DO RIVAL QUANDO NÃO TEM A BOLA: PERSEGUE VOCÊ ATIVAMENTE PARA DAR O BOTE
            if (ballOwner !== 'rival') {
                const target = ballOwner === 'player'
                    ? pPos.clone() // Vai direto em você para tomar a bola!
                    : ballMesh.position.clone();
                const dir = target.sub(rival.position);
                dir.y = 0;
                if (dir.length() > 0.5) {
                    dir.normalize();
                    const chaseSpeed = ballOwner === 'player' ? 4.5 : 4.2;
                    rival.position.addScaledVector(dir, chaseSpeed * dt);
                    rival.lookAt(rival.position.x + dir.x, FLOOR_Y, rival.position.z + dir.z);
                }
            }

            // 5) DETECÇÃO DE GOL UNIFICADA (FUNCIONA PARA CHUTE E PARA ENTRAR COM GRAB)
            const inGoalMouthZ = Math.abs(ballMesh.position.z - CAMPO_Z) <= GOAL_HALF_W;
            if (ballMesh.position.x >= GOAL_EAST_X && inGoalMouthZ) {
                triggerGoal('player');
                return;
            }
            if (ballMesh.position.x <= GOAL_WEST_X && inGoalMouthZ) {
                triggerGoal('rival');
                return;
            }

            // 6) REBATE NAS LINHAS LATERAIS E DE FUNDO (FORA DAS TRAVES)
            const minX = CAMPO_X - CAMPO_W * 0.5 + 0.35;
            const maxX = CAMPO_X + CAMPO_W * 0.5 - 0.35;
            const minZ = CAMPO_Z - CAMPO_D * 0.5 + 0.35;
            const maxZ = CAMPO_Z + CAMPO_D * 0.5 - 0.35;
            if (ballMesh.position.x < minX) { ballMesh.position.x = minX; customBallVel.x *= -0.65; }
            if (ballMesh.position.x > maxX) { ballMesh.position.x = maxX; customBallVel.x *= -0.65; }
            if (ballMesh.position.z < minZ) { ballMesh.position.z = minZ; customBallVel.z *= -0.65; }
            if (ballMesh.position.z > maxZ) { ballMesh.position.z = maxZ; customBallVel.z *= -0.65; }

            // 7) HUD CONTEXTUAL
            if (inField) {
                arenaHud.style.display = 'block';
                if (ballOwner === 'player') {
                    const pct = Math.round(kickCharge * 100);
                    arenaHud.textContent = isChargingKick
                        ? `🔥 Força do Chute: ${pct}% — Solte [F] para finalizar!`
                        : `⚽ Drible o rival! [F] Chutar • [G] Soltar bola`;
                } else if (ballOwner === 'rival') {
                    arenaHud.textContent = `🏃 Rival com a bola! Encoste nele ou aperte [G] para tomar`;
                } else {
                    arenaHud.textContent = `⚽ Corra até a bola para dominar!`;
                }
            } else {
                arenaHud.style.display = 'none';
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
