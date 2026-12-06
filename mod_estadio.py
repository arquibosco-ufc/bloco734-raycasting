# mod_estadio.py
# Módulo incremental: Arena Esportiva CT/UFC
# - Arquibancada sólida, escalável e sentável ([E])
# - 4 Torres de Refletores com SpotLight ([E])
# - Dupla de Rivais em Equipe (Tabelando e tocando bola entre si)
# - Ciclo de Partida com Início/Fim e Pausa automática ao sair do campo (sem teleporte forçado)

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
        console.log("[MOD] Arena Campus CT: Dupla de Rivais em Equipe + Ciclo de Partida ativo.");

        const FLOOR_Y = 0.2;
        const CAMPO_X = 38.0;
        const CAMPO_Z = 63.0;
        const CAMPO_W = 24.0;
        const CAMPO_D = 11.0;

        function setPlayerCoords(x, y, z) {
            if (pState && pState.pos) pState.pos.set(x, y, z);
            player.position.set(x, y, z);
        }

        // Localiza a bola e eventual bot estilo Roblox já criado pelo app.py na área do campo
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
            if (child.isGroup && child !== player) {
                if (Math.abs(child.position.x - CAMPO_X) < 15 && Math.abs(child.position.z - CAMPO_Z) < 9) {
                    legacyBotGroup = child;
                }
            }
        });

        // ==========================================
        // 1. ARQUIBANCADA SÓLIDA, ESCALÁVEL E SENTÁVEL (LADO SUL: Z = 70.3)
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

        function updateBleachers(dt, pPos) {
            const R = 0.34;
            let targetStep = null;

            for (const st of standSteps) {
                const insideX = pPos.x > st.minX - R && pPos.x < st.maxX + R;
                const insideZ = pPos.z > st.minZ - R && pPos.z < st.maxZ + R;
                if (!insideX || !insideZ) continue;

                // Só sobrescrever Y se o jogador estiver DENTRO da área da arquibancada
                const inStandArea = pPos.x > STAND_X - STEP_WIDTH * 0.5 - 2 &&
                                    pPos.x < STAND_X + STEP_WIDTH * 0.5 + 2 &&
                                    pPos.z > STAND_Z - 1 &&
                                    pPos.z < STAND_Z + 4;
                if (!inStandArea) {
                    activeStep = null;
                    currentStandY = FLOOR_Y;
                    return;   // não mexe no Y do player
                }
                const heightDiff = st.topY - currentStandY;
                if (heightDiff <= 0.55) {
                    if (!targetStep || st.topY > targetStep.topY) targetStep = st;
                } else {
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

            const railZ = STAND_Z + 3 * 0.65 + 0.25;
            if (pPos.x > STAND_X - STEP_WIDTH * 0.5 && pPos.x < STAND_X + STEP_WIDTH * 0.5 &&
                currentStandY > FLOOR_Y + STEP_RISE * 3 && pPos.z > railZ - R && pPos.z < railZ + 0.4) {
                pPos.z = railZ - R;
            }

            activeStep = targetStep;
            const desiredY = targetStep ? targetStep.topY : FLOOR_Y;
            currentStandY += (desiredY - currentStandY) * Math.min(1, 18 * dt);

            if (isSittingOnStand && activeStep) {
                pPos.z = activeStep.seatZ;
                pPos.y = activeStep.topY - 0.34;
                if (pState) pState.yaw = Math.PI;
                player.position.set(pPos.x, pPos.y, pPos.z);
                player.rotation.y = Math.PI;

                standPrompt.textContent = '🪑 Assistindo ao jogo • [E] ou [WASD] Levantar';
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
        // 2. 4 TORRES DE REFLETORES
        // ==========================================
        const floodLights = [];
        const floodBulbs = [];
        let floodOn = false;
        let floodManualOverrideUntil = 0; // <<< toggle manual expira em 60s
        function isSceneDark() {
            const bg = scene.background;
            return Boolean(bg && bg.isColor && (bg.r + bg.g + bg.b) < 0.5);
        }
        
        function applyFloodState() {
            floodLights.forEach(s => { s.visible = floodOn; });
            floodBulbs.forEach(b => b.color.setHex(floodOn ? 0xfef9c3 : 0x334155));
        }


        [
            [CAMPO_X - 11.8, CAMPO_Z - 5.6],
            [CAMPO_X + 11.8, CAMPO_Z - 5.6],
            [CAMPO_X - 11.8, CAMPO_Z + 5.6],
            [CAMPO_X + 11.8, CAMPO_Z + 5.6]
        ].forEach(([tx, tz]) => {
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
        applyFloodState();   // aplica estado inicial (apagado)

        const switchPost = new THREE.Mesh(
            new THREE.BoxGeometry(0.55, 1.25, 0.55),
            new THREE.MeshStandardMaterial({ color: 0xf59e0b, metalness: 0.4, roughness: 0.35 })
        );
        switchPost.position.set(24.5, FLOOR_Y + 0.625, 60.5);
        switchPost.castShadow = true;
        scene.add(switchPost);

        // ==========================================
        // 3. DUPLA DE RIVAIS EM EQUIPE (ROBLOX-STYLE) + CICLO DE PARTIDA
        // ==========================================
        function createRobloxStylePlayer(shirtHex, shortsHex) {
            const grp = new THREE.Group();
            const skinMat = new THREE.MeshStandardMaterial({ color: 0xf1c27d });
            const shirtMat = new THREE.MeshStandardMaterial({ color: shirtHex });
            const shortsMat = new THREE.MeshStandardMaterial({ color: shortsHex });

            // Pernas articuladas
            const legL = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.52, 0.18), shortsMat);
            legL.position.set(-0.11, 0.26, 0);
            const legR = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.52, 0.18), shortsMat);
            legR.position.set(0.11, 0.26, 0);

            // Tronco estilo bloco
            const torso = new THREE.Mesh(new THREE.BoxGeometry(0.44, 0.56, 0.24), shirtMat);
            torso.position.y = 0.80;
            torso.castShadow = true;

            // Braços
            const armL = new THREE.Mesh(new THREE.BoxGeometry(0.15, 0.50, 0.16), skinMat);
            armL.position.set(-0.31, 0.80, 0);
            const armR = new THREE.Mesh(new THREE.BoxGeometry(0.15, 0.50, 0.16), skinMat);
            armR.position.set(0.31, 0.80, 0);

            // Cabeça cilíndrica arredondada estilo Roblox
            const head = new THREE.Mesh(new THREE.CylinderGeometry(0.19, 0.19, 0.34, 14), skinMat);
            head.position.y = 1.28;
            head.castShadow = true;

            grp.add(legL, legR, torso, armL, armR, head);
            grp.userData = { legL, legR, armL, armR };
            return grp;
        }

        // Remove o pino antigo (cilindro + esfera) e usa o bot estilo Roblox existente como Rival 1 + cria o Rival 2 parceiro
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
// 2.A BOTÃO CONTEXTUAL DE GRAB [G] PARA TOQUE
// =====================================================================
const grabBtnMobile = document.createElement('button');
grabBtnMobile.type = 'button';
grabBtnMobile.id = 'btn-grab-mobile';
grabBtnMobile.textContent = '⚽ G';
grabBtnMobile.style.cssText = `
  position: fixed; right: 18px; bottom: 152px;
  width: 66px; height: 66px; border-radius: 50%;
  background: rgba(15, 23, 42, 0.88); color: #fde047;
  border: 2px solid #facc15; font-size: 20px; font-weight: 900;
  display: none; z-index: 9996; cursor: pointer;
  box-shadow: 0 6px 18px rgba(0,0,0,0.5);
`;
document.body.appendChild(grabBtnMobile);
grabBtnMobile.addEventListener('click', (e) => {
  e.preventDefault();
  window.dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyG', key: 'g', bubbles: true }));
});

const isTouch = () => window.matchMedia('(pointer: coarse)').matches || 'ontouchstart' in window;

// =====================================================================
// 2.B BEBEDOURO AO LADO DO CAMPO (margem oeste)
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
  const pPos = (pState && pState.pos) ? pState.pos : player.position;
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

        // HUDs da Partida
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

        // Estado do Ciclo de Partida: 'idle' (fora do campo) | 'playing' | 'paused' (saiu do campo) | 'ended'
        const match = {
            state: 'idle',
            playerGoals: 0,
            rivalGoals: 0,
            timeLeft: 90.0,
            maxGoals: 3,
            banner: ''
        };

        // Posse: 'none' | 'player' | 'rival1' | 'rival2'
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

        function startNewMatch(pPos) {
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
            // Só valida gol se a partida estiver ativa e o jogador estiver dentro do campo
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

            // Reposiciona apenas quem está dentro do campo para o kickoff central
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

        window.addEventListener('keydown', (e) => {
            const pPos = (pState && pState.pos) ? pState.pos : player.position;

            if (e.code === 'KeyE' && pPos.distanceTo(switchPost.position) < 2.4) {
                floodOn = !floodOn;
                floodManualOverrideUntil = performance.now() + 60000; // respeita escolha por 1min
                floodLights.forEach(s => { s.visible = floodOn; });
                floodBulbs.forEach(b => b.color.setHex(floodOn ? 0xfef9c3 : 0x334155));
                arenaHud.textContent = floodOn ? '💡 Refletores LIGADOS!' : '🌑 Refletores DESLIGADOS.';
                arenaHud.style.display = 'block';
                setTimeout(() => { arenaHud.style.display = 'none'; }, 2000);
                return;
            }

            // [E] Reinicia partida quando ela terminou
            if (e.code === 'KeyE' && isPlayerInsideField(pPos) && match.state === 'ended') {
                startNewMatch(pPos);
                return;
            }

            if (match.state !== 'playing' || goalPauseTimer > 0) return;

            // [G] Alterna Grab / Soltar ou dá o bote no rival com a bola
            if (e.code === 'KeyG' && ballMesh) {
                if (ballOwner === 'player') {
                    ballOwner = 'none';
                    kickLockTimer = 0.6;
                } else if ((ballOwner === 'rival1' || ballOwner === 'rival2')) {
                    const carrier = ballOwner === 'rival1' ? rival1 : rival2;
                    if (pPos.distanceTo(carrier.position) < 2.3) {
                        ballOwner = 'player';
                        stealCooldown = 1.1;
                    }
                } else if (ballOwner === 'none' && pPos.distanceTo(ballMesh.position) < 2.2) {
                    ballOwner = 'player';
                    customBallVel.set(0, 0, 0);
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
            const elapsed = now * 0.001;
            lastT = now;

            if (performance.now() > floodManualOverrideUntil) {
            const shouldBeOn = isSceneDark();
            if (shouldBeOn !== floodOn) {
                floodOn = shouldBeOn;
                applyFloodState();
            }
        }

            const pPos = (pState && pState.pos) ? pState.pos : player.position;
            const yaw = pState ? pState.yaw : player.rotation.y;

          //  updateBleachers(dt, pPos);
          // --- Botões contextuais no mobile ---
if (isTouch()) {
    const showGrab =
        ballOwner === 'player' ||
        ((ballOwner === 'rival1' || ballOwner === 'rival2') &&
         pPos.distanceTo(ballOwner === 'rival1' ? rival1.position : rival2.position) < 2.5) ||
        (ballOwner === 'none' && pPos.distanceTo(ballMesh.position) < 2.2);
    grabBtnMobile.style.display = showGrab ? 'block' : 'none';
}

// --- Prompt do bebedouro ---
if (pPos.distanceTo(drinkingFountain.position) < 2.4) {
    fountainPrompt.textContent = '[E] Beber água (recupera vida + biofilia)';
    fountainPrompt.style.display = 'block';
} else if (fountainPrompt.textContent.startsWith('[E] Beber')) {
    fountainPrompt.style.display = 'none';
}
          

            if (!ballMesh) return;

            const inField = isPlayerInsideField(pPos);

            // ==========================================
            // GERENCIAMENTO DO CICLO DE PARTIDA (INÍCIO / PAUSA / FIM)
            // ==========================================
            if (inField) {
                if (match.state === 'idle') {
                    // Inicia a partida SOMENTE quando o jogador entra no campo (nunca puxa do nada no spawn)
                    startNewMatch(pPos);
                } else if (match.state === 'paused') {
                    match.state = 'playing';
                    match.banner = '▶️ PARTIDA RETOMADA!';
                    updateScoreUI();
                    setTimeout(() => { match.banner = ''; updateScoreUI(); }, 1500);
                }
            } else {
                // Jogador saiu do campo: pausa a partida e solta a bola caso estivesse com ela
                if (match.state === 'playing') {
                    match.state = 'paused';
                    match.banner = '';
                    if (ballOwner === 'player') ballOwner = 'none';
                    isChargingKick = false;
                    kickCharge = 0;
                    updateScoreUI();
                }
                arenaHud.style.display = 'none';

                // Fora do campo, os 2 bots ficam apenas tocando bola entre si no centro sem contar gol nem teleportar você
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

            // Cronômetro regressivo da partida ativa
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

            // Pausa rápida pós-gol antes do próximo kickoff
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

            // 1) POSSE AUTOMÁTICA AO ENCOSTAR NA BOLA LIVRE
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

            // 2) DISPUTA DE BOLA ENTRE VOCÊ E O RIVAL PORTADOR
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

            // 3) MOVIMENTO DA BOLA E JOGO EM EQUIPE DOS 2 RIVAIS (PASSE + TABELA)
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

                // Portador avança rumo ao gol esquerdo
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

                // Parceiro corre aberto na outra ala para receber passe (ultrapassagem)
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

                // Se você pressionar o portador (< 2.5m) e o parceiro estiver livre, ele TOCA A BOLA para o companheiro!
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
                    // Finalização no gol esquerdo
                    ballOwner = 'none';
                    kickLockTimer = 0.5;
                    customBallVel.set(-13.0, 0.85, (Math.random() - 0.5) * 2.5);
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

            // 4) MARCAÇÃO COORDENADA QUANDO OS RIVAIS ESTÃO SEM A BOLA
            if (ballOwner !== 'rival1' && ballOwner !== 'rival2') {
                // Rival mais perto dá o bote em você/bola; o segundo fecha a linha de chute do gol leste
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

                // Segundo rival protege a entrada da área direita
                const coverTarget = new THREE.Vector3(GOAL_EAST_X - 3.2, FLOOR_Y, (pPos.z + CAMPO_Z) * 0.5);
                const dirCover = coverTarget.sub(cover.position);
                dirCover.y = 0;
                if (dirCover.length() > 0.5) {
                    dirCover.normalize();
                    cover.position.addScaledVector(dirCover, 3.8 * dt);
                    cover.lookAt(pPos.x, FLOOR_Y, pPos.z);
                }
            }

            // 5) DETECÇÃO DE GOL (APENAS COM PARTIDA ATIVA E JOGADOR NO CAMPO)
            const inGoalMouthZ = Math.abs(ballMesh.position.z - CAMPO_Z) <= GOAL_HALF_W;
            if (ballMesh.position.x >= GOAL_EAST_X && inGoalMouthZ) {
                triggerGoal('player', pPos);
                return;
            }
            if (ballMesh.position.x <= GOAL_WEST_X && inGoalMouthZ) {
                triggerGoal('rival', pPos);
                return;
            }

            // 6) REBATE NAS LINHAS LATERAIS E DE FUNDO
            const minX = CAMPO_X - CAMPO_W * 0.5 + 0.35;
            const maxX = CAMPO_X + CAMPO_W * 0.5 - 0.35;
            const minZ = CAMPO_Z - CAMPO_D * 0.5 + 0.35;
            const maxZ = CAMPO_Z + CAMPO_D * 0.5 - 0.35;
            if (ballMesh.position.x < minX) { ballMesh.position.x = minX; customBallVel.x *= -0.65; }
            if (ballMesh.position.x > maxX) { ballMesh.position.x = maxX; customBallVel.x *= -0.65; }
            if (ballMesh.position.z < minZ) { ballMesh.position.z = minZ; customBallVel.z *= -0.65; }
            if (ballMesh.position.z > maxZ) { ballMesh.position.z = maxZ; customBallVel.z *= -0.65; }

            // 7) HUD CONTEXTUAL
            arenaHud.style.display = 'block';
            if (ballOwner === 'player') {
                const pct = Math.round(kickCharge * 100);
                arenaHud.textContent = isChargingKick
                    ? `🔥 Força do Chute: ${pct}% — Solte [F] para finalizar!`
                    : `⚽ Drible a dupla rival! [F] Chutar • [G] Soltar`;
            } else if (ballOwner === 'rival1' || ballOwner === 'rival2') {
                arenaHud.textContent = `🏃 Dupla rival tocando bola! Encoste no portador ou aperte [G] para roubar`;
            } else {
                arenaHud.textContent = `⚽ Corra até a bola para dominar!`;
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
        - **Arquibancada Interativa:** Suba degrau por degrau e aperte **`[E]`** para sentar e assistir ao jogo.
        """
    )
