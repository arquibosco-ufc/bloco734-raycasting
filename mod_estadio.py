# mod_estadio.py
# Módulo incremental: Arena Esportiva CT/UFC
# - Arquibancada sólida, escalável e sentável ([E])
# - 4 Torres de Refletores escaláveis com SpotLight ([E])
# - Dupla de Rivais em Equipe (Tabelando e tocando bola entre si)
# - Integração completa com o botão contextual unificado (Grab + Chute no mesmo botão)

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
        console.log("[MOD] Arena Campus CT: Torres escaláveis + Grab/Chute unificados ativos.");

        const FLOOR_Y = 0.2;
        const CAMPO_X = 38.0;
        const CAMPO_Z = 63.0;
        const CAMPO_W = 24.0;
        const CAMPO_D = 11.0;
        const playerRoot = player.grp || player;

        function setPlayerCoords(x, y, z) {
            if (pState && pState.pos) pState.pos.set(x, y, z);
            if (playerRoot.position) playerRoot.position.set(x, y, z);
        }

        let ballMesh = null;
        let legacyBotGroup = null;

        scene.traverse((obj) => {
            if (obj.isMesh && obj.geometry && obj.geometry.type === 'SphereGeometry') {
                if (Math.abs(obj.position.x - CAMPO_X) < 15 && Math.abs(obj.position.z - CAMPO_Z) < 10 && obj.position.y < 1.5) {
                    ballMesh = obj;
                }
            }
        });

        scene.children.forEach((child) => {
            if (child.isGroup && child !== playerRoot) {
                if (Math.abs(child.position.x - CAMPO_X) < 15 && Math.abs(child.position.z - CAMPO_Z) < 9) {
                    legacyBotGroup = child;
                }
            }
        });

        window.CAMPUS.climbables = window.CAMPUS.climbables || [];

        // ==========================================
        // 1. ARQUIBANCADA SÓLIDA, ESCALÁVEL E SENTÁVEL
        // ==========================================
        const STAND_X = CAMPO_X;
        const STAND_Z = CAMPO_Z + CAMPO_D * 0.5 + 1.8;
        const standGroup = new THREE.Group();
        standGroup.position.set(STAND_X, FLOOR_Y, STAND_Z);
        scene.add(standGroup);

        const concreteMat = new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.8 });
        const seatMat = new THREE.MeshStandardMaterial({ color: 0x1d4ed8, roughness: 0.45 });
        const steelMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, metalness: 0.65, roughness: 0.35 });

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

        const backRail = new THREE.Mesh(new THREE.BoxGeometry(STEP_WIDTH, 1.0, 0.14), steelMat);
        backRail.position.set(0, STEP_RISE * 4 + 0.5, 3 * 0.65 + 0.32);
        standGroup.add(backRail);

        // Pilares da arquibancada (também escaláveis até o teto)
        const STAND_ROOF_TOP_Y = FLOOR_Y + 3.73;
        [-8.6, -2.9, 2.9, 8.6].forEach((px) => {
            const pilar = new THREE.Mesh(new THREE.BoxGeometry(0.22, 3.6, 0.22), steelMat);
            pilar.position.set(px, 1.8, 2.2);
            pilar.castShadow = true;
            standGroup.add(pilar);

            window.CAMPUS.climbables.push({
                x: STAND_X + px,
                z: STAND_Z + 2.2,
                r: 0.35,
                maxY: STAND_ROOF_TOP_Y + 0.15,
                tipo: 'pilar_arquibancada'
            });
        });

        const cobertura = new THREE.Mesh(
            new THREE.BoxGeometry(18.6, 0.16, 3.2),
            new THREE.MeshStandardMaterial({ color: 0x0f172a, metalness: 0.5, roughness: 0.4 })
        );
        cobertura.position.set(0, 3.65, 1.1);
        cobertura.rotation.x = 0.14;
        cobertura.castShadow = true;
        standGroup.add(cobertura);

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
            if (e.code === 'KeyE' && activeStep) {
                isSittingOnStand = !isSittingOnStand;
                if (isSittingOnStand && pState) pState.yaw = Math.PI;
            }
            if (isSittingOnStand && ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space'].includes(e.code)) {
                isSittingOnStand = false;
            }
        });

        function updateStandRoofCollision(pPos) {
            const dentroX = pPos.x >= STAND_X - 9.3 && pPos.x <= STAND_X + 9.3;
            const dentroZ = pPos.z >= STAND_Z - 0.5 && pPos.z <= STAND_Z + 2.7;
            if (dentroX && dentroZ && pPos.y >= STAND_ROOF_TOP_Y - 0.5 && pPos.y <= STAND_ROOF_TOP_Y + 0.8) {
                if (!pState || !pState.vel || pState.vel.y <= 0.1) {
                    pPos.y = STAND_ROOF_TOP_Y;
                    if (pState && pState.vel) pState.vel.y = 0;
                    if (pState) pState.grounded = true;
                }
            }
        }

        // ==========================================
        // 2. 4 TORRES DE REFLETORES ESCALÁVEIS
        // ==========================================
        const floodLights = [];
        const floodBulbs = [];
        let floodOn = false;
        let floodManualOverrideUntil = 0;

        function isSceneDark() {
            const bg = scene.background;
            return Boolean(bg && bg.isColor && (bg.r + bg.g + bg.b) < 0.5);
        }

        function applyFloodState() {
            floodLights.forEach(s => { s.visible = floodOn; });
            floodBulbs.forEach(b => b.color.setHex(floodOn ? 0xfef9c3 : 0x334155));
        }

        const reflectorCoords = [
            [CAMPO_X - 11.8, CAMPO_Z - 5.6],
            [CAMPO_X + 11.8, CAMPO_Z - 5.6],
            [CAMPO_X - 11.8, CAMPO_Z + 5.6],
            [CAMPO_X + 11.8, CAMPO_Z + 5.6]
        ];

        reflectorCoords.forEach(([tx, tz]) => {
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

            // Registra cada poste refletor no array global de escaláveis
            window.CAMPUS.climbables.push({
                x: tx,
                z: tz,
                r: 0.35,
                maxY: FLOOR_Y + 7.6,
                tipo: 'poste_refletor'
            });

            const spot = new THREE.SpotLight(0xfffbeb, 2.2, 36, Math.PI / 4, 0.45, 1.1);
            spot.position.set(tx, FLOOR_Y + 7.5, tz);
            spot.target.position.set(CAMPO_X, FLOOR_Y, CAMPO_Z);
            scene.add(spot, spot.target);
            floodLights.push(spot);
        });
        applyFloodState();

        const switchPost = new THREE.Mesh(
            new THREE.BoxGeometry(0.55, 1.25, 0.55),
            new THREE.MeshStandardMaterial({ color: 0xf59e0b, metalness: 0.4, roughness: 0.35 })
        );
        switchPost.position.set(24.5, FLOOR_Y + 0.625, 60.5);
        switchPost.castShadow = true;
        scene.add(switchPost);

        // ==========================================
        // 3. DUPLA DE RIVAIS + CICLO DE PARTIDA + AÇÃO UNIFICADA
        // ==========================================
        function createRobloxStylePlayer(shirtHex, shortsHex) {
            const grp = new THREE.Group();
            const skinMat = new THREE.MeshStandardMaterial({ color: 0xf1c27d });
            const shirtMat = new THREE.MeshStandardMaterial({ color: shirtHex });
            const shortsMat = new THREE.MeshStandardMaterial({ color: shortsHex });

            const legL = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.52, 0.18), shortsMat);
            legL.position.set(-0.11, 0.26, 0);
            const legR = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.52, 0.18), shortsMat);
            legR.position.set(0.11, 0.26, 0);

            const torso = new THREE.Mesh(new THREE.BoxGeometry(0.44, 0.56, 0.24), shirtMat);
            torso.position.y = 0.80;
            torso.castShadow = true;

            const armL = new THREE.Mesh(new THREE.BoxGeometry(0.15, 0.50, 0.16), skinMat);
            armL.position.set(-0.31, 0.80, 0);
            const armR = new THREE.Mesh(new THREE.BoxGeometry(0.15, 0.50, 0.16), skinMat);
            armR.position.set(0.31, 0.80, 0);

            const head = new THREE.Mesh(new THREE.CylinderGeometry(0.19, 0.19, 0.34, 14), skinMat);
            head.position.y = 1.28;
            head.castShadow = true;

            grp.add(legL, legR, torso, armL, armR, head);
            grp.userData = { legL, legR, armL, armR };
            return grp;
        }

        const rival1 = legacyBotGroup || createRobloxStylePlayer(0xdc2626, 0x1e293b);
        if (!legacyBotGroup) scene.add(rival1);
        rival1.position.set(CAMPO_X + 4.5, FLOOR_Y, CAMPO_Z - 1.8);

        const rival2 = createRobloxStylePlayer(0xb91c1c, 0x0f172a);
        rival2.position.set(CAMPO_X + 6.5, FLOOR_Y, CAMPO_Z + 2.2);
        scene.add(rival2);

        const rivals = [
            { id: 'rival1', mesh: rival1, homeOffsetZ: -2.0, passCooldown: 0 },
            { id: 'rival2', mesh: rival2, homeOffsetZ: 2.0, passCooldown: 0 }
        ];

        // =====================================================================
        // BEBEDOURO AO LADO DO CAMPO (margem oeste)
        // =====================================================================
        const drinkingFountain = new THREE.Group();
        drinkingFountain.position.set(CAMPO_X - 13.6, FLOOR_Y, CAMPO_Z + 0.5);
        scene.add(drinkingFountain);

        const fBase = new THREE.Mesh(
            new THREE.CylinderGeometry(0.34, 0.46, 1.02, 12),
            new THREE.MeshStandardMaterial({ color: 0x1e40af, metalness: 0.55, roughness: 0.35 })
        );
        fBase.position.y = 0.51; fBase.castShadow = true;
        drinkingFountain.add(fBase);

        const fBasin = new THREE.Mesh(
            new THREE.CylinderGeometry(0.36, 0.26, 0.22, 14),
            new THREE.MeshStandardMaterial({ color: 0x94a3b8, metalness: 0.65, roughness: 0.28 })
        );
        fBasin.position.y = 0.92;
        drinkingFountain.add(fBasin);

        const fNozzle = new THREE.Mesh(
            new THREE.CylinderGeometry(0.07, 0.09, 0.32, 8),
            new THREE.MeshStandardMaterial({ color: 0xe0f2fe, metalness: 0.7 })
        );
        fNozzle.position.set(0, 1.14, 0.06);
        fNozzle.rotation.x = Math.PI / 7;
        drinkingFountain.add(fNozzle);

        const fountainPrompt = document.createElement('div');
        fountainPrompt.style.cssText = `
            position: fixed; bottom: 158px; left: 50%; transform: translateX(-50%);
            background: rgba(8, 47, 73, 0.94); color: #7dd3fc; border: 1px solid #38bdf8;
            padding: 7px 16px; border-radius: 999px; font-family: sans-serif;
            font-size: 12.5px; font-weight: 700; display: none; z-index: 9995;
            pointer-events: none; box-shadow: 0 4px 12px rgba(0,0,0,0.4);
        `;
        document.body.appendChild(fountainPrompt);

        window.addEventListener('keydown', (e) => {
            if (e.code !== 'KeyE') return;
            const pPos = (pState && pState.pos) ? pState.pos : playerRoot.position;
            if (pPos.distanceTo(drinkingFountain.position) < 2.2) {
                if (window.CAMPUS && typeof window.CAMPUS.restoreEnergy === 'function') {
                    window.CAMPUS.restoreEnergy(20);
                }
                if (window.CAMPUS && typeof window.CAMPUS.addBiophilia === 'function') {
                    window.CAMPUS.addBiophilia(5);
                }
                fountainPrompt.textContent = '💧 +20 vida, +5 biofilia';
                setTimeout(() => { fountainPrompt.style.display = 'none'; }, 1400);
            }
        });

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
            pointer-events: none; letter-spacing: 0.4px;
        `;
        document.body.appendChild(scoreBoard);

        const match = {
            state: 'idle',
            playerGoals: 0,
            rivalGoals: 0,
            timeLeft: 90.0,
            maxGoals: 3,
            banner: ''
        };

        let ballOwner = 'none';
        let stealCooldown = 0;
        let kickLockTimer = 0;
        let goalPauseTimer = 0;
        let kickCharge = 0;
        let isChargingKick = false;
        const customBallVel = new THREE.Vector3(0, 0, 0);

        const GOAL_EAST_X = CAMPO_X + CAMPO_W * 0.5 - 0.35;
        const GOAL_WEST_X = CAMPO_X - CAMPO_W * 0.5 + 0.35;
        const GOAL_HALF_W = 2.1;

        function isPlayerInsideField(pPos) {
            return Math.abs(pPos.x - CAMPO_X) <= (CAMPO_W * 0.5 + 0.6) &&
                   Math.abs(pPos.z - CAMPO_Z) <= (CAMPO_D * 0.5 + 0.6);
        }

        function formatTime(sec) {
            const s = Math.max(0, Math.ceil(sec));
            const m = Math.floor(s / 60);
            const r = s % 60;
            return `${m}:${r < 10 ? '0' : ''}${r}`;
        }

        function updateScoreUI() {
            if (match.state === 'idle') {
                scoreBoard.style.display = 'none';
                return;
            }
            scoreBoard.style.display = 'block';
            if (match.banner) {
                scoreBoard.textContent = `${match.banner} | VOCÊ ${match.playerGoals} × ${match.rivalGoals} DUPLA RIVAL`;
                return;
            }
            if (match.state === 'paused') {
                scoreBoard.textContent = `⏸️ PARTIDA PAUSADA (Volte ao campo) | VOCÊ ${match.playerGoals} × ${match.rivalGoals} DUPLA RIVAL`;
            } else if (match.state === 'ended') {
                const res = match.playerGoals > match.rivalGoals ? '🏆 VITÓRIA!' : (match.playerGoals < match.rivalGoals ? '❌ DERROTA' : '🤝 EMPATE');
                scoreBoard.textContent = `FIM DE JOGO • ${res} (${match.playerGoals} × ${match.rivalGoals}) • [E] Nova Partida`;
            } else {
                scoreBoard.textContent = `⏱️ ${formatTime(match.timeLeft)} | VOCÊ ${match.playerGoals} × ${match.rivalGoals} DUPLA RIVAL`;
            }
        }

        function startNewMatch() {
            match.state = 'playing';
            match.playerGoals = 0;
            match.rivalGoals = 0;
            match.timeLeft = 90.0;
            match.banner = '📣 INÍCIO DE PARTIDA! (Até 3 gols ou 1:30)';
            ballOwner = 'none';
            customBallVel.set(0, 0, 0);
            if (ballMesh) {
                ballMesh.visible = true;
                ballMesh.position.set(CAMPO_X, FLOOR_Y + 0.30, CAMPO_Z);
            }
            rival1.position.set(CAMPO_X + 4.5, FLOOR_Y, CAMPO_Z - 1.8);
            rival2.position.set(CAMPO_X + 6.5, FLOOR_Y, CAMPO_Z + 2.2);
            updateScoreUI();
            setTimeout(() => { match.banner = ''; updateScoreUI(); }, 2200);
        }

        function endMatch() {
            match.state = 'ended';
            match.banner = '';
            ballOwner = 'none';
            isChargingKick = false;
            kickCharge = 0;
            customBallVel.set(0, 0, 0);
            if (ballMesh) {
                ballMesh.visible = true;
                ballMesh.position.set(CAMPO_X, FLOOR_Y + 0.30, CAMPO_Z);
            }
            updateScoreUI();
        }

        function triggerGoal(scorer, pPos) {
            if (match.state !== 'playing' || !isPlayerInsideField(pPos) || goalPauseTimer > 0) return;

            goalPauseTimer = 2.0;
            ballOwner = 'none';
            isChargingKick = false;
            kickCharge = 0;
            customBallVel.set(0, 0, 0);

            if (scorer === 'player') {
                match.playerGoals += 1;
                match.banner = '🎉 GOOOOL SEU!';
            } else {
                match.rivalGoals += 1;
                match.banner = '⚽ GOL DA DUPLA RIVAL!';
            }

            if (ballMesh) {
                ballMesh.visible = false;
                ballMesh.position.set(CAMPO_X, FLOOR_Y + 0.30, CAMPO_Z);
            }

            setPlayerCoords(CAMPO_X - 4.0, FLOOR_Y, CAMPO_Z);
            rival1.position.set(CAMPO_X + 4.5, FLOOR_Y, CAMPO_Z - 1.8);
            rival2.position.set(CAMPO_X + 6.5, FLOOR_Y, CAMPO_Z + 2.2);
            updateScoreUI();
        }

        function getAssistedShotDir(pPos, yaw) {
            const rawDir = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw)).normalize();
            const avgRivalZ = (rival1.position.z + rival2.position.z) * 0.5;
            const targetZ = avgRivalZ > CAMPO_Z ? CAMPO_Z - 1.15 : CAMPO_Z + 1.15;
            const goalTarget = new THREE.Vector3(GOAL_EAST_X, 0, targetZ);
            const toGoal = goalTarget.sub(new THREE.Vector3(pPos.x, 0, pPos.z)).normalize();
            if (rawDir.dot(toGoal) > 0.62) {
                return rawDir.lerp(toGoal, 0.75).normalize();
            }
            return rawDir;
        }

        // Funções unificadas de Grab e Chute para o botão contextual [E] (PC & Mobile)
        function executarGrabOuBote() {
            if (!ballMesh || goalPauseTimer > 0) return;
            const pPos = (pState && pState.pos) ? pState.pos : playerRoot.position;

            if (ballOwner === 'rival1' || ballOwner === 'rival2') {
                const carrier = ballOwner === 'rival1' ? rival1 : rival2;
                if (pPos.distanceTo(carrier.position) < 2.5) {
                    ballOwner = 'player';
                    stealCooldown = 1.1;
                }
            } else if (ballOwner === 'none' && pPos.distanceTo(ballMesh.position) < 2.3) {
                ballOwner = 'player';
                customBallVel.set(0, 0, 0);
            }
        }

        function executarChuteRapido(forcaExtra = 0.45) {
            if (!ballMesh || goalPauseTimer > 0) return;
            const pPos = (pState && pState.pos) ? pState.pos : playerRoot.position;
            const yaw = pState ? pState.yaw : playerRoot.rotation.y;

            // Se a bola estiver livre bem perto, chuta de primeira; se estiver dominada, finaliza
            if (ballOwner === 'player' || (ballOwner === 'none' && pPos.distanceTo(ballMesh.position) < 2.3)) {
                const shotDir = getAssistedShotDir(pPos, yaw);
                const power = 14.5 + forcaExtra * 9.5;
                const lift = 0.75 + forcaExtra * 1.1;
                customBallVel.set(shotDir.x * power, lift, shotDir.z * power);
                ballOwner = 'none';
                kickLockTimer = 0.45;
                stealCooldown = 0.7;
                isChargingKick = false;
                kickCharge = 0;
            }
        }

        window.addEventListener('keydown', (e) => {
            const pPos = (pState && pState.pos) ? pState.pos : playerRoot.position;

            if (e.code === 'KeyE' && pPos.distanceTo(switchPost.position) < 2.4) {
                floodOn = !floodOn;
                floodManualOverrideUntil = performance.now() + 60000;
                applyFloodState();
                arenaHud.textContent = floodOn ? '💡 Refletores LIGADOS!' : '🌑 Refletores DESLIGADOS.';
                arenaHud.style.display = 'block';
                setTimeout(() => { arenaHud.style.display = 'none'; }, 2000);
                return;
            }

            if (e.code === 'KeyE' && isPlayerInsideField(pPos) && match.state === 'ended') {
                startNewMatch();
                return;
            }

            if (match.state !== 'playing' || goalPauseTimer > 0) return;

            if (e.code === 'KeyG' && ballMesh) {
                if (ballOwner === 'player') {
                    ballOwner = 'none';
                    kickLockTimer = 0.6;
                } else {
                    executarGrabOuBote();
                }
            }

            if (e.code === 'KeyF' && ballOwner === 'player') {
                isChargingKick = true;
            }
        });

        window.addEventListener('keyup', (e) => {
            if (e.code === 'KeyF' && isChargingKick && ballMesh) {
                isChargingKick = false;
                if (ballOwner === 'player' && match.state === 'playing' && goalPauseTimer <= 0) {
                    executarChuteRapido(kickCharge);
                }
                kickCharge = 0;
            }
        });

        let lastT = performance.now();
        function updateArena(now) {
            requestAnimationFrame(updateArena);
            const dt = Math.min((now - lastT) / 1000, 0.05);
            const elapsed = now * 0.001;
            lastT = now;

            if (performance.now() > floodManualOverrideUntil) {
                const shouldBeOn = isSceneDark();
                if (shouldBeOn !== floodOn) {
                    floodOn = shouldBeOn;
                    applyFloodState();
                }
            }

            const pPos = (pState && pState.pos) ? pState.pos : playerRoot.position;
            const yaw = pState ? pState.yaw : playerRoot.rotation.y;

            // Colisão com a cobertura da arquibancada caso escale os pilares
            updateStandRoofCollision(pPos);

            // Prompt do bebedouro
            if (pPos.distanceTo(drinkingFountain.position) < 2.4) {
                fountainPrompt.textContent = '[E] Beber água (recupera vida + biofilia)';
                fountainPrompt.style.display = 'block';
            } else if (fountainPrompt.textContent.startsWith('[E] Beber')) {
                fountainPrompt.style.display = 'none';
            }

            if (!ballMesh) return;

            // Sincroniza estado da bola com o botão contextual unificado (mod_hud_contextual.py)
            if (window.CAMPUS && window.CAMPUS.contexto) {
                const ctx = window.CAMPUS.contexto;
                const pertoBolaLivre = ballOwner === 'none' && pPos.distanceTo(ballMesh.position) < 2.3;
                const pertoRivalComBola = (ballOwner === 'rival1' || ballOwner === 'rival2') &&
                    pPos.distanceTo(ballOwner === 'rival1' ? rival1.position : rival2.position) < 2.5;

                ctx.comBola = (ballOwner === 'player');
                ctx.pertoBola = (pertoBolaLivre || pertoRivalComBola);
                ctx.onGrabBola = executarGrabOuBote;
                ctx.onChutarBola = () => executarChuteRapido(0.5);
            }

            const inField = isPlayerInsideField(pPos);

            if (inField) {
                if (match.state === 'idle') {
                    startNewMatch();
                } else if (match.state === 'paused') {
                    match.state = 'playing';
                    match.banner = '▶️ PARTIDA RETOMADA!';
                    updateScoreUI();
                    setTimeout(() => { match.banner = ''; updateScoreUI(); }, 1500);
                }
            } else {
                if (match.state === 'playing') {
                    match.state = 'paused';
                    match.banner = '';
                    if (ballOwner === 'player') ballOwner = 'none';
                    isChargingKick = false;
                    kickCharge = 0;
                    updateScoreUI();
                }
                arenaHud.style.display = 'none';

                const bobinhoTarget = Math.sin(elapsed * 1.4) > 0 ? rival1.position : rival2.position;
                ballMesh.visible = true;
                ballMesh.position.lerp(new THREE.Vector3(bobinhoTarget.x, FLOOR_Y + 0.30, bobinhoTarget.z), 3.0 * dt);
                rival1.position.lerp(new THREE.Vector3(CAMPO_X - 2.2, FLOOR_Y, CAMPO_Z - 1.5), 2.5 * dt);
                rival2.position.lerp(new THREE.Vector3(CAMPO_X + 2.2, FLOOR_Y, CAMPO_Z + 1.5), 2.5 * dt);
                rival1.lookAt(ballMesh.position.x, FLOOR_Y, ballMesh.position.z);
                rival2.lookAt(ballMesh.position.x, FLOOR_Y, ballMesh.position.z);
                return;
            }

            if (match.state === 'ended') {
                arenaHud.style.display = 'block';
                arenaHud.textContent = '🏁 Fim da partida! Pressione [E] para jogar novamente';
                return;
            }

            if (goalPauseTimer <= 0) {
                match.timeLeft -= dt;
                if (match.timeLeft <= 0) {
                    match.timeLeft = 0;
                    endMatch();
                    return;
                }
                updateScoreUI();
            }

            if (stealCooldown > 0) stealCooldown -= dt;
            if (kickLockTimer > 0) kickLockTimer -= dt;
            rivals.forEach(r => { if (r.passCooldown > 0) r.passCooldown -= dt; });
            if (isChargingKick && ballOwner === 'player') {
                kickCharge = Math.min(1.0, kickCharge + dt * 1.6);
            }

            if (goalPauseTimer > 0) {
                goalPauseTimer -= dt;
                ballMesh.visible = false;
                ballMesh.position.set(CAMPO_X, FLOOR_Y + 0.30, CAMPO_Z);
                if (goalPauseTimer <= 0) {
                    match.banner = '';
                    if (match.playerGoals >= match.maxGoals || match.rivalGoals >= match.maxGoals) {
                        endMatch();
                    } else {
                        ballMesh.visible = true;
                        updateScoreUI();
                    }
                }
                return;
            }

            // Posse automática ao encostar na bola livre
            if (ballOwner === 'none' && kickLockTimer <= 0) {
                const dPlayer = pPos.distanceTo(ballMesh.position);
                const dR1 = rival1.position.distanceTo(ballMesh.position);
                const dR2 = rival2.position.distanceTo(ballMesh.position);

                if (dPlayer < 1.35 && dPlayer <= dR1 && dPlayer <= dR2) {
                    ballOwner = 'player';
                    customBallVel.set(0, 0, 0);
                } else if (dR1 < 1.35 && dR1 <= dR2) {
                    ballOwner = 'rival1';
                    customBallVel.set(0, 0, 0);
                } else if (dR2 < 1.35) {
                    ballOwner = 'rival2';
                    customBallVel.set(0, 0, 0);
                }
            }

            // Disputa de bola
            if (stealCooldown <= 0) {
                if (ballOwner === 'player') {
                    const d1 = pPos.distanceTo(rival1.position);
                    const d2 = pPos.distanceTo(rival2.position);
                    if (d1 < 1.25) {
                        ballOwner = 'rival1';
                        isChargingKick = false;
                        kickCharge = 0;
                        stealCooldown = 1.1;
                    } else if (d2 < 1.25) {
                        ballOwner = 'rival2';
                        isChargingKick = false;
                        kickCharge = 0;
                        stealCooldown = 1.1;
                    }
                } else if (ballOwner === 'rival1' && pPos.distanceTo(rival1.position) < 1.25) {
                    ballOwner = 'player';
                    stealCooldown = 1.1;
                } else if (ballOwner === 'rival2' && pPos.distanceTo(rival2.position) < 1.25) {
                    ballOwner = 'player';
                    stealCooldown = 1.1;
                }
            }

            // Movimento da bola e dos rivais
            if (ballOwner === 'player') {
                ballMesh.position.set(
                    pPos.x + Math.sin(yaw) * 0.72,
                    FLOOR_Y + 0.30,
                    pPos.z + Math.cos(yaw) * 0.72
                );
                ballMesh.rotation.x += 5.0 * dt;
            } else if (ballOwner === 'rival1' || ballOwner === 'rival2') {
                const carrierObj = ballOwner === 'rival1' ? rivals[0] : rivals[1];
                const partnerObj = ballOwner === 'rival1' ? rivals[1] : rivals[0];
                const carrier = carrierObj.mesh;
                const partner = partnerObj.mesh;

                const toWestGoal = new THREE.Vector3(GOAL_WEST_X, FLOOR_Y, CAMPO_Z + carrierObj.homeOffsetZ * 0.5).sub(carrier.position);
                toWestGoal.y = 0;
                const distToGoal = toWestGoal.length();
                toWestGoal.normalize();

                carrier.position.addScaledVector(toWestGoal, 3.9 * dt);
                carrier.lookAt(carrier.position.x + toWestGoal.x, FLOOR_Y, carrier.position.z + toWestGoal.z);

                ballMesh.position.set(
                    carrier.position.x + toWestGoal.x * 0.72,
                    FLOOR_Y + 0.30,
                    carrier.position.z + toWestGoal.z * 0.72
                );

                const openWingZ = carrier.position.z > CAMPO_Z ? CAMPO_Z - 2.6 : CAMPO_Z + 2.6;
                const supportTarget = new THREE.Vector3(
                    Math.max(GOAL_WEST_X + 3.0, carrier.position.x - 3.2),
                    FLOOR_Y,
                    openWingZ
                );
                const toSupport = supportTarget.sub(partner.position);
                toSupport.y = 0;
                if (toSupport.length() > 0.4) {
                    toSupport.normalize();
                    partner.position.addScaledVector(toSupport, 4.3 * dt);
                    partner.lookAt(ballMesh.position.x, FLOOR_Y, ballMesh.position.z);
                }

                const playerPressing = pPos.distanceTo(carrier.position) < 2.6;
                const partnerFree = pPos.distanceTo(partner.position) > 2.8;
                if (playerPressing && partnerFree && carrierObj.passCooldown <= 0 && distToGoal > 5.0) {
                    const passDir = new THREE.Vector3().subVectors(partner.position, carrier.position);
                    passDir.y = 0;
                    const passDist = passDir.length();
                    passDir.normalize();

                    ballOwner = 'none';
                    kickLockTimer = 0.25;
                    partnerObj.passCooldown = 2.4;
                    customBallVel.set(passDir.x * Math.min(12.5, passDist * 2.1), 0.3, passDir.z * Math.min(12.5, passDist * 2.1));
                } else if (distToGoal < 5.2) {
                    ballOwner = 'none';
                    kickLockTimer = 0.5;
                    customBallVel.set(-13.0, 0.85, (Math.random() - 0.5) * 2.5);
                }
            } else {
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

            // Marcação coordenada
            if (ballOwner !== 'rival1' && ballOwner !== 'rival2') {
                const d1 = rival1.position.distanceTo(ballMesh.position);
                const d2 = rival2.position.distanceTo(ballMesh.position);
                const presser = d1 <= d2 ? rival1 : rival2;
                const cover = d1 <= d2 ? rival2 : rival1;

                const chaseTarget = ballOwner === 'player' ? pPos.clone() : ballMesh.position.clone();
                const dirPress = chaseTarget.sub(presser.position);
                dirPress.y = 0;
                if (dirPress.length() > 0.5) {
                    dirPress.normalize();
                    presser.position.addScaledVector(dirPress, 4.3 * dt);
                    presser.lookAt(presser.position.x + dirPress.x, FLOOR_Y, presser.position.z + dirPress.z);
                }

                const coverTarget = new THREE.Vector3(GOAL_EAST_X - 3.2, FLOOR_Y, (pPos.z + CAMPO_Z) * 0.5);
                const dirCover = coverTarget.sub(cover.position);
                dirCover.y = 0;
                if (dirCover.length() > 0.5) {
                    dirCover.normalize();
                    cover.position.addScaledVector(dirCover, 3.8 * dt);
                    cover.lookAt(pPos.x, FLOOR_Y, pPos.z);
                }
            }

            // Detecção de gol
            const inGoalMouthZ = Math.abs(ballMesh.position.z - CAMPO_Z) <= GOAL_HALF_W;
            if (ballMesh.position.x >= GOAL_EAST_X && inGoalMouthZ) {
                triggerGoal('player', pPos);
                return;
            }
            if (ballMesh.position.x <= GOAL_WEST_X && inGoalMouthZ) {
                triggerGoal('rival', pPos);
                return;
            }

            // Rebate nas linhas
            const minX = CAMPO_X - CAMPO_W * 0.5 + 0.35;
            const maxX = CAMPO_X + CAMPO_W * 0.5 - 0.35;
            const minZ = CAMPO_Z - CAMPO_D * 0.5 + 0.35;
            const maxZ = CAMPO_Z + CAMPO_D * 0.5 - 0.35;
            if (ballMesh.position.x < minX) { ballMesh.position.x = minX; customBallVel.x *= -0.65; }
            if (ballMesh.position.x > maxX) { ballMesh.position.x = maxX; customBallVel.x *= -0.65; }
            if (ballMesh.position.z < minZ) { ballMesh.position.z = minZ; customBallVel.z *= -0.65; }
            if (ballMesh.position.z > maxZ) { ballMesh.position.z = maxZ; customBallVel.z *= -0.65; }

            // HUD contextual
            arenaHud.style.display = 'block';
            if (ballOwner === 'player') {
                const pct = Math.round(kickCharge * 100);
                arenaHud.textContent = isChargingKick
                    ? `🔥 Força do Chute: ${pct}% — Solte [F] para finalizar!`
                    : `⚽ Drible a dupla rival! [E] ou [F] Chutar`;
            } else if (ballOwner === 'rival1' || ballOwner === 'rival2') {
                arenaHud.textContent = `🏃 Dupla rival tocando bola! Encoste no portador ou aperte [E] para roubar`;
            } else {
                arenaHud.textContent = `⚽ Corra até a bola ou aperte [E] para dominar!`;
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
        - **Ciclo de Partida (`1:30` ou `3 gols`):** Inicia automaticamente ao pisar no gramado (`X=38, Z=63`) e entra em pausa se você sair do campo (sem teleportar o jogador fora do campo).
        - **Dupla Rival Coordenada:** Os dois adversários jogam em equipe — um avança com a bola enquanto o parceiro abre na ala para receber passes quando você pressiona a marcação.
        - **Torres & Arquibancada Escaláveis:** Suba pelos postes dos refletores ou pilares e aperte **`[E]`** para dominar/chutar a bola.
        """
    )
