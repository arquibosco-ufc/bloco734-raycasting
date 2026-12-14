# mod_praca.py
# Módulo incremental: Praça de Alimentação + Rotinas de NPCs e Carros por Waypoints
# Alinhado ao sistema de coordenadas do Bloco 734 (Primeiro Octante, piso Y = 0.2)

def get_js_praca() -> str:
    return r"""
(() => {
    const bootInterval = setInterval(() => {
        const _scene = window.CAMPUS?.scene || (typeof scene !== 'undefined' ? scene : null);
        const _player = window.CAMPUS?.player || (typeof player !== 'undefined' ? player : null);
        const _pState = window.CAMPUS?.playerState || null;

        if (!_scene || !_player) return;
        clearInterval(bootInterval);
        initPracaAndRoutines(_scene, _player, _pState);
    }, 200);

    function initPracaAndRoutines(scene, player, pState) {
        console.log("[MOD] Praça de Alimentação: Colunas escaláveis, Telhado sólido e Contexto RU ativos.");

        const FLOOR_Y = 0.2;
        // Posicionada na ala leste do Bloco 734 (área livre da calçada: X ∈ [59.5, 74.5], Z ∈ [29, 43])
        const BASE_X = 67.0;
        const BASE_Z = 36.0;

        // ==========================================
        // 1. HUD DE INTERAÇÃO (TECLA E) E STATUS
        // ==========================================
        const promptEl = document.createElement('div');
        promptEl.style.cssText = `
            position: fixed; bottom: 130px; left: 50%; transform: translateX(-50%);
            background: rgba(15, 23, 42, 0.92); color: #fde047; border: 1px solid #facc15;
            padding: 8px 18px; border-radius: 20px; font-family: sans-serif;
            font-size: 13px; font-weight: bold; display: none; z-index: 9999;
            box-shadow: 0 4px 15px rgba(0,0,0,0.4); pointer-events: none;
        `;
        document.body.appendChild(promptEl);

        const toastEl = document.createElement('div');
        toastEl.style.cssText = `
            position: fixed; top: 115px; left: 50%; transform: translateX(-50%);
            background: rgba(22, 101, 52, 0.94); color: #fff;
            padding: 8px 20px; border-radius: 16px; font-family: sans-serif;
            font-size: 13px; font-weight: 600; opacity: 0; transition: opacity 0.3s;
            z-index: 9999; pointer-events: none;
        `;
        document.body.appendChild(toastEl);

        function notify(msg) {
            toastEl.textContent = msg;
            toastEl.style.opacity = '1';
            clearTimeout(toastEl._timer);
            toastEl._timer = setTimeout(() => toastEl.style.opacity = '0', 2600);
        }

        function setPlayerPos(x, y, z) {
            if (pState && pState.pos) {
                pState.pos.set(x, y, z);
            }
            if (player.position) {
                player.position.set(x, y, z);
            } else if (player.grp && player.grp.position) {
                player.grp.position.set(x, y, z);
            }
        }

        // ==========================================
        // 2. ESTRUTURA DA PRAÇA DE ALIMENTAÇÃO (RU)
        // ==========================================
        const pracaGroup = new THREE.Group();
        pracaGroup.position.set(BASE_X, FLOOR_Y, BASE_Z);
        scene.add(pracaGroup);

        // Piso elevado da praça (13m x 12m)
        const floor = new THREE.Mesh(
            new THREE.BoxGeometry(13.0, 0.14, 12.0),
            new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.7 })
        );
        floor.position.y = 0.07;
        floor.receiveShadow = true;
        pracaGroup.add(floor);

        // Cobertura (Y local = 4.2, espessura = 0.32 -> topo local = 4.36 -> topo mundo = 4.56)
        const ROOF_W = 13.6;
        const ROOF_D = 12.6;
        const ROOF_TOP_Y = FLOOR_Y + 4.2 + 0.16; // 4.56m
        const roof = new THREE.Mesh(
            new THREE.BoxGeometry(ROOF_W, 0.32, ROOF_D),
            new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.6 })
        );
        roof.position.y = 4.2;
        roof.castShadow = true;
        roof.receiveShadow = true;
        pracaGroup.add(roof);

        // 6 Colunas (registradas em window.CAMPUS.climbables para escalada)
        window.CAMPUS.climbables = window.CAMPUS.climbables || [];
        const colGeo = new THREE.CylinderGeometry(0.16, 0.18, 4.1);
        const colMat = new THREE.MeshStandardMaterial({ color: 0x94a3b8, metalness: 0.4 });
        const colOffsets = [[-6.0, -5.5], [0, -5.5], [6.0, -5.5], [-6.0, 5.5], [0, 5.5], [6.0, 5.5]];
        colOffsets.forEach(([cx, cz]) => {
            const col = new THREE.Mesh(colGeo, colMat);
            col.position.set(cx, 2.05, cz);
            col.castShadow = true;
            pracaGroup.add(col);

            window.CAMPUS.climbables.push({
                x: BASE_X + cx,
                z: BASE_Z + cz,
                r: 0.35,
                maxY: ROOF_TOP_Y + 0.15,
                tipo: 'coluna_refeitorio'
            });
        });

        // 3 Ventiladores Giratórios
        const ceilingFans = [];
        [-3.8, 0, 3.8].forEach(fx => {
            const fanPivot = new THREE.Group();
            fanPivot.position.set(fx, 3.85, 0);
            const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.25), colMat);
            fanPivot.add(hub);
            for (let b = 0; b < 4; b++) {
                const blade = new THREE.Mesh(
                    new THREE.BoxGeometry(1.3, 0.04, 0.20),
                    new THREE.MeshStandardMaterial({ color: 0xf8fafc })
                );
                blade.rotation.y = (Math.PI / 2) * b;
                fanPivot.add(blade);
            }
            pracaGroup.add(fanPivot);
            ceilingFans.push(fanPivot);
        });

        // Estação de Pias (Esquerda: X = -4.8, Z = -3.8)
        const sinkStation = new THREE.Mesh(
            new THREE.BoxGeometry(2.2, 0.95, 0.85),
            new THREE.MeshStandardMaterial({ color: 0xcbd5e1, metalness: 0.5, roughness: 0.3 })
        );
        sinkStation.position.set(-4.8, 0.55, -3.8);
        sinkStation.castShadow = true;
        pracaGroup.add(sinkStation);

        // Balcão de Autoatendimento (Centro-Fundo: X = 0, Z = -4.2)
        const buffetCounter = new THREE.Mesh(
            new THREE.BoxGeometry(4.4, 1.05, 1.1),
            new THREE.MeshStandardMaterial({ color: 0xb45309, roughness: 0.5 })
        );
        buffetCounter.position.set(0, 0.6, -4.2);
        buffetCounter.castShadow = true;
        pracaGroup.add(buffetCounter);

        const glassGuard = new THREE.Mesh(
            new THREE.BoxGeometry(4.2, 0.55, 0.08),
            new THREE.MeshStandardMaterial({ color: 0xbae6fd, transparent: true, opacity: 0.45 })
        );
        glassGuard.position.set(0, 1.38, -3.8);
        pracaGroup.add(glassGuard);

        // Estação de Devolução de Bandejas (Direita: X = 4.8, Z = -3.8)
        const returnRack = new THREE.Mesh(
            new THREE.BoxGeometry(1.6, 1.35, 0.85),
            new THREE.MeshStandardMaterial({ color: 0x475569 })
        );
        returnRack.position.set(4.8, 0.75, -3.8);
        returnRack.castShadow = true;
        pracaGroup.add(returnRack);

        // ==========================================
        // 2.B MÁQUINA DE CAFÉ DO RU
        // ==========================================
        const coffeeMachine = new THREE.Mesh(
            new THREE.BoxGeometry(0.66, 1.15, 0.55),
            new THREE.MeshStandardMaterial({ color: 0x1e293b, metalness: 0.7, roughness: 0.3 })
        );
        coffeeMachine.position.set(3.4, 0.75, -4.2);
        coffeeMachine.castShadow = true;
        pracaGroup.add(coffeeMachine);

        const coffeeScreen = new THREE.Mesh(
            new THREE.BoxGeometry(0.5, 0.24, 0.02),
            new THREE.MeshBasicMaterial({ color: 0xfbbf24 })
        );
        coffeeScreen.position.set(0, 0.28, 0.29);
        coffeeMachine.add(coffeeScreen);

        const coffeeSpout = new THREE.Mesh(
            new THREE.CylinderGeometry(0.04, 0.04, 0.18, 6),
            new THREE.MeshStandardMaterial({ color: 0xd4d4d8, metalness: 0.9 })
        );
        coffeeSpout.position.set(0, -0.18, 0.30);
        coffeeMachine.add(coffeeSpout);

        // Mesas com Bancos (2 fileiras de 3 mesas)
        const tablePositions = [
            [-3.8, 0.2], [0, 0.2], [3.8, 0.2],
            [-3.8, 3.3], [0, 3.3], [3.8, 3.3]
        ];
        const tableMat = new THREE.MeshStandardMaterial({ color: 0xf97316, roughness: 0.4 });
        const benchMat = new THREE.MeshStandardMaterial({ color: 0x1e293b });

        tablePositions.forEach(([tx, tz]) => {
            const tbl = new THREE.Mesh(new THREE.BoxGeometry(2.0, 0.1, 1.05), tableMat);
            tbl.position.set(tx, 0.85, tz);
            tbl.castShadow = true;
            tbl.receiveShadow = true;
            pracaGroup.add(tbl);

            const leg = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.75, 0.28), benchMat);
            leg.position.set(tx, 0.45, tz);
            pracaGroup.add(leg);

            [-0.82, 0.82].forEach(bz => {
                const bench = new THREE.Mesh(new THREE.BoxGeometry(1.9, 0.08, 0.34), benchMat);
                bench.position.set(tx, 0.5, tz + bz);
                bench.castShadow = true;
                pracaGroup.add(bench);
            });
        });

        // ==========================================
        // 2.C COLISÃO COM MESAS E TELHADO DO REFEITÓRIO
        // ==========================================
        const MESA_MEIA_X = 1.1;
        const MESA_MEIA_Z = 1.1;
        const RAIO_JOGADOR = 0.34;

        // Bounding box do telhado do refeitório
        const ROOF_MIN_X = BASE_X - ROOF_W * 0.5;
        const ROOF_MAX_X = BASE_X + ROOF_W * 0.5;
        const ROOF_MIN_Z = BASE_Z - ROOF_D * 0.5;
        const ROOF_MAX_Z = BASE_Z + ROOF_D * 0.5;
        let onRefeitorioRoof = false;

        function colidirTelhadoRefeitorio(pp) {
            const dentroX = pp.x >= ROOF_MIN_X && pp.x <= ROOF_MAX_X;
            const dentroZ = pp.z >= ROOF_MIN_Z && pp.z <= ROOF_MAX_Z;

            if (dentroX && dentroZ) {
                // Se o jogador estiver acima ou caindo sobre a laje do refeitório (margem de 0.75m)
                if (pp.y >= ROOF_TOP_Y - 0.55 && pp.y <= ROOF_TOP_Y + 0.85) {
                    if (!pState || !pState.vel || pState.vel.y <= 0.1) {
                        pp.y = ROOF_TOP_Y;
                        if (pState && pState.vel) pState.vel.y = 0;
                        if (pState) pState.grounded = true;
                        onRefeitorioRoof = true;
                        return true;
                    }
                }
            } else if (onRefeitorioRoof) {
                onRefeitorioRoof = false;
                if (pState) pState.grounded = false;
            }
            return false;
        }

        function colidirMesasRefeitorio(pp) {
            // Não colidir se estiver em cima do telhado ou sentado comendo
            if (mealState.eatingTimer > 0 || pp.y > FLOOR_Y + 2.2) return false;

            let colidiu = false;
            for (const [tx, tz] of tablePositions) {
                const cx = BASE_X + tx;
                const cz = BASE_Z + tz;

                const dentroX = pp.x > cx - MESA_MEIA_X - RAIO_JOGADOR &&
                                pp.x < cx + MESA_MEIA_X + RAIO_JOGADOR;
                const dentroZ = pp.z > cz - MESA_MEIA_Z - RAIO_JOGADOR &&
                                pp.z < cz + MESA_MEIA_Z + RAIO_JOGADOR;
                if (!dentroX || !dentroZ) continue;

                const penEsq = (pp.x + RAIO_JOGADOR) - (cx - MESA_MEIA_X);
                const penDir = (cx + MESA_MEIA_X) - (pp.x - RAIO_JOGADOR);
                const penFrente = (pp.z + RAIO_JOGADOR) - (cz - MESA_MEIA_Z);
                const penTras = (cz + MESA_MEIA_Z) - (pp.z - RAIO_JOGADOR);
                const menor = Math.min(penEsq, penDir, penFrente, penTras);

                if (menor === penEsq)        pp.x = cx - MESA_MEIA_X - RAIO_JOGADOR;
                else if (menor === penDir)   pp.x = cx + MESA_MEIA_X + RAIO_JOGADOR;
                else if (menor === penFrente) pp.z = cz - MESA_MEIA_Z - RAIO_JOGADOR;
                else                          pp.z = cz + MESA_MEIA_Z + RAIO_JOGADOR;

                colidiu = true;
            }
            return colidiu;
        }

        // Bandeja na mão do jogador
        const playerTray = new THREE.Group();
        const trayBase = new THREE.Mesh(
            new THREE.BoxGeometry(0.55, 0.04, 0.38),
            new THREE.MeshStandardMaterial({ color: 0xef4444 })
        );
        const foodPlate = new THREE.Mesh(
            new THREE.CylinderGeometry(0.14, 0.12, 0.04, 14),
            new THREE.MeshStandardMaterial({ color: 0xffffff })
        );
        foodPlate.position.set(-0.1, 0.04, 0);
        const juiceCup = new THREE.Mesh(
            new THREE.CylinderGeometry(0.05, 0.04, 0.12, 10),
            new THREE.MeshStandardMaterial({ color: 0xfacc15 })
        );
        juiceCup.position.set(0.16, 0.08, -0.05);
        playerTray.add(trayBase, foodPlate, juiceCup);
        playerTray.position.set(0, 1.05, 0.45);
        playerTray.visible = false;
        const playerRoot = player.grp || player;
        playerRoot.add(playerTray);

        // ==========================================
        // 3. FLUXO DE INTERAÇÃO (TECLA E + BOTÃO CONTEXTUAL)
        // ==========================================
        const mealState = {
            washedHands: false,
            trayStatus: 'none',
            eatingTimer: 0
        };

        function pegarComidaBuffet() {
            if (mealState.trayStatus !== 'none') {
                notify('⚠️ Você já está segurando uma bandeja!');
                return;
            }
            mealState.trayStatus = 'full';
            foodPlate.material.color.setHex(0xffffff);
            juiceCup.visible = true;
            playerTray.visible = true;
            notify(mealState.washedHands
                ? '🍛 Bandeja servida! Leve para uma mesa ou para o cão guarda!'
                : '🍛 Bandeja servida! Procure uma mesa livre ou alimente o cão.');
        }

        function sentarMesaMaisProxima(pPos) {
            if (mealState.trayStatus !== 'full') {
                notify('🍽️ Pegue uma bandeja com comida no balcão primeiro!');
                return;
            }
            let melhor = null;
            let bestD = Infinity;
            tablePositions.forEach(([tx, tz]) => {
                const d = Math.hypot(pPos.x - (BASE_X + tx), pPos.z - (BASE_Z + tz));
                if (d < bestD) { bestD = d; melhor = [tx, tz]; }
            });
            if (melhor && bestD < 2.3) {
                mealState.eatingTimer = 2.6;
                setPlayerPos(BASE_X + melhor[0], FLOOR_Y + 0.14, BASE_Z + melhor[1] + 0.82);
                if (pState) pState.yaw = Math.PI;
                notify('😋 Almoçando no Restaurante Universitário...');
            }
        }

        // Expõe função para o módulo de biofilia/animais consumir a comida ao alimentar o cachorro
        window.CAMPUS.consumirComidaParaCachorro = () => {
            if (mealState.trayStatus === 'full') {
                mealState.trayStatus = 'none';
                playerTray.visible = false;
                if (window.CAMPUS.contexto) window.CAMPUS.contexto.comComida = false;
                return true;
            }
            return false;
        };

        const interactables = [
            {
                id: 'sink',
                worldPos: new THREE.Vector3(BASE_X - 4.8, FLOOR_Y + 0.4, BASE_Z - 3.1),
                radius: 2.2,
                label: '[E] Lavar as mãos na pia do RU',
                action: () => {
                    mealState.washedHands = true;
                    notify('🧼 Mãos limpas! Bônus de higiene ativado.');
                }
            },
            {
                id: 'buffet',
                worldPos: new THREE.Vector3(BASE_X, FLOOR_Y + 0.4, BASE_Z - 3.1),
                radius: 2.6,
                label: '[E] Servir bandeja no balcão do RU',
                action: pegarComidaBuffet
            },
            {
                id: 'return',
                worldPos: new THREE.Vector3(BASE_X + 4.8, FLOOR_Y + 0.4, BASE_Z - 3.1),
                radius: 2.2,
                label: '[E] Devolver bandeja na estação',
                action: () => {
                    if (mealState.trayStatus === 'none') {
                        notify('ℹ️ Você não tem nenhuma bandeja para devolver.');
                        return;
                    }
                    mealState.trayStatus = 'none';
                    playerTray.visible = false;
                    notify('♻️ Bandeja devolvida! Obrigado por manter o campus limpo.');
                }
            }
        ];

        tablePositions.forEach(([tx, tz], idx) => {
            interactables.push({
                id: 'table_' + idx,
                worldPos: new THREE.Vector3(BASE_X + tx, FLOOR_Y + 0.4, BASE_Z + tz),
                radius: 1.9,
                label: '[E] Sentar e almoçar na mesa',
                action: () => sentarMesaMaisProxima((pState && pState.pos) ? pState.pos : playerRoot.position)
            });
        });

        interactables.push({
            id: 'coffee_ru',
            worldPos: new THREE.Vector3(BASE_X + 3.4, FLOOR_Y + 0.4, BASE_Z - 3.0),
            radius: 1.8,
            label: '[E] Pegar cafezinho do RU ☕',
            action: () => {
                if (window.CAMPUS && typeof window.CAMPUS.takeCoffee === 'function') {
                    window.CAMPUS.takeCoffee();
                    notify('☕ Café do RU! +Energia e +Biofilia');
                } else {
                    window.dispatchEvent(new CustomEvent('campus:takeCoffee'));
                    notify('☕ Café do RU!');
                }
            }
        });

        let activeInteractable = null;
        window.addEventListener('keydown', (e) => {
            if (e.code === 'KeyE' && activeInteractable && mealState.eatingTimer <= 0) {
                activeInteractable.action();
            }
        });

        // ==========================================
        // 4. ROTINAS DE NPCs NAS CALÇADAS DO BLOCO 734
        // ==========================================
        function buildStudentNPC(shirtHex, hasLaptop = false) {
            const g = new THREE.Group();
            const body = new THREE.Mesh(
                new THREE.CylinderGeometry(0.24, 0.26, 1.05),
                new THREE.MeshStandardMaterial({ color: shirtHex })
            );
            body.position.y = 0.78;
            body.castShadow = true;
            const head = new THREE.Mesh(
                new THREE.SphereGeometry(0.21, 10, 10),
                new THREE.MeshStandardMaterial({ color: 0xe0ac69 })
            );
            head.position.y = 1.52;
            g.add(body, head);

            if (hasLaptop) {
                const laptop = new THREE.Mesh(
                    new THREE.BoxGeometry(0.36, 0.03, 0.26),
                    new THREE.MeshStandardMaterial({ color: 0x94a3b8 })
                );
                laptop.position.set(0, 0.65, 0.35);
                g.add(laptop);
            }
            return g;
        }

        const campusNPCs = [];
        const colors = [0x3b82f6, 0x10b981, 0xf59e0b, 0x8b5cf6, 0xec4899, 0x06b6d4];

        const groupRoute = [
            new THREE.Vector3(16.0, FLOOR_Y, 16.0),
            new THREE.Vector3(36.0, FLOOR_Y, 15.5),
            new THREE.Vector3(60.5, FLOOR_Y, 18.0),
            new THREE.Vector3(60.5, FLOOR_Y, 36.0)
        ];
        for (let gIdx = 0; gIdx < 2; gIdx++) {
            for (let member = 0; member < 3; member++) {
                const npc = buildStudentNPC(colors[(gIdx * 3 + member) % colors.length]);
                const startWp = (gIdx * 2) % groupRoute.length;
                npc.position.copy(groupRoute[startWp]).add(new THREE.Vector3(member * 0.75, 0, 0));
                scene.add(npc);
                campusNPCs.push({
                    mesh: npc,
                    waypoints: groupRoute,
                    wpIndex: (startWp + 1) % groupRoute.length,
                    offset: new THREE.Vector3((member - 1) * 0.75, 0, (member % 2) * 0.45),
                    speed: 2.2
                });
            }
        }

        const lateRoute = [
            new THREE.Vector3(62.0, FLOOR_Y, 44.0),
            new THREE.Vector3(60.5, FLOOR_Y, 16.5),
            new THREE.Vector3(24.0, FLOOR_Y, 16.5)
        ];
        for (let i = 0; i < 3; i++) {
            const runner = buildStudentNPC(0xef4444);
            runner.position.copy(lateRoute[0]).add(new THREE.Vector3(i * 1.4, 0, i * 1.4));
            scene.add(runner);
            campusNPCs.push({
                mesh: runner,
                waypoints: lateRoute,
                wpIndex: 1,
                offset: new THREE.Vector3(0, 0, 0),
                speed: 5.4
            });
        }

        const chillSpots = [
            { x: 9.8, z: 26.8 }, { x: 11.2, z: 26.2 }, { x: 61.8, z: 16.8 }
        ];
        chillSpots.forEach((spot, i) => {
            const chiller = buildStudentNPC(colors[i + 1], true);
            chiller.position.set(spot.x, FLOOR_Y - 0.35, spot.z);
            chiller.rotation.y = i * 1.1;
            scene.add(chiller);
        });

        // ==========================================
        // 5. CARRO CHEGANDO PELA RUA (Z=4.2) E DESEMBARCANDO
        // ==========================================
        const carGroup = new THREE.Group();
        const carChassis = new THREE.Mesh(
            new THREE.BoxGeometry(2.1, 0.75, 4.2),
            new THREE.MeshStandardMaterial({ color: 0x1d4ed8, metalness: 0.6, roughness: 0.3 })
        );
        carChassis.position.y = 0.65;
        carChassis.castShadow = true;
        const carCabin = new THREE.Mesh(
            new THREE.BoxGeometry(1.75, 0.6, 2.2),
            new THREE.MeshStandardMaterial({ color: 0x93c5fd, roughness: 0.2 })
        );
        carCabin.position.set(0, 1.25, -0.2);
        carGroup.add(carChassis, carCabin);

        carGroup.rotation.y = Math.PI / 2;
        carGroup.position.set(6.0, 0.1, 4.2);
        scene.add(carGroup);

        const passengerNPC = buildStudentNPC(0xfacc15);
        passengerNPC.visible = false;
        scene.add(passengerNPC);

        const carState = {
            phase: 'arriving',
            timer: 0,
            parkX: 46.0
        };

        // ==========================================
        // 6. LOOP DE ATUALIZAÇÃO DO MÓDULO
        // ==========================================
        let lastTime = performance.now();

        function updatePracaModule(now) {
            requestAnimationFrame(updatePracaModule);
            const dt = Math.min((now - lastTime) / 1000, 0.05);
            lastTime = now;

            ceilingFans.forEach(fan => fan.rotation.y += 6.5 * dt);

            if (mealState.eatingTimer > 0) {
                mealState.eatingTimer -= dt;
                if (mealState.eatingTimer <= 0) {
                    mealState.trayStatus = 'dirty';
                    foodPlate.material.color.setHex(0x9ca3af);
                    juiceCup.visible = false;
                    notify('✅ Refeição concluída! Leve a bandeja até a devolução.');
                }
            }

            const pPos = (pState && pState.pos) ? pState.pos : playerRoot.position;

            // Colisão com o telhado sólido e mesas do refeitório
            colidirTelhadoRefeitorio(pPos);
            if (colidirMesasRefeitorio(pPos)) {
                if (playerRoot.position !== pPos) {
                    playerRoot.position.x = pPos.x;
                    playerRoot.position.z = pPos.z;
                }
            }

            activeInteractable = null;
            let bestDist = Infinity;
            for (const item of interactables) {
                const d = pPos.distanceTo(item.worldPos);
                if (d < item.radius && d < bestDist) {
                    bestDist = d;
                    activeInteractable = item;
                }
            }

            // Sincroniza estado com o botão contextual unificado (mod_hud_contextual.py)
            if (window.CAMPUS && window.CAMPUS.contexto) {
                const ctx = window.CAMPUS.contexto;
                ctx.comComida = (mealState.trayStatus === 'full');
                ctx.pertoRefeitorio = Boolean(activeInteractable && activeInteractable.id === 'buffet');
                ctx.pertoBancoRefeitorio = Boolean(activeInteractable && activeInteractable.id.startsWith('table_'));
                ctx.onPegarComida = pegarComidaBuffet;
                ctx.onSentarBanco = () => sentarMesaMaisProxima(pPos);
            }

            if (activeInteractable && mealState.eatingTimer <= 0) {
                promptEl.textContent = activeInteractable.label;
                promptEl.style.display = 'block';
            } else {
                promptEl.style.display = 'none';
            }

            // Atualiza NPCs
            campusNPCs.forEach(npc => {
                const target = npc.waypoints[npc.wpIndex].clone().add(npc.offset);
                const toTarget = target.sub(npc.mesh.position);
                toTarget.y = 0;
                if (toTarget.length() < 0.8) {
                    npc.wpIndex = (npc.wpIndex + 1) % npc.waypoints.length;
                } else {
                    toTarget.normalize();
                    npc.mesh.position.addScaledVector(toTarget, npc.speed * dt);
                    npc.mesh.lookAt(
                        npc.mesh.position.x + toTarget.x,
                        npc.mesh.position.y,
                        npc.mesh.position.z + toTarget.z
                    );
                }
            });

            // Carro circula na pista Z=4.2
            if (carState.phase === 'arriving') {
                carGroup.position.x += 9.5 * dt;
                if (carGroup.position.x >= carState.parkX) {
                    carGroup.position.x = carState.parkX;
                    carState.phase = 'parked';
                    carState.timer = 4.0;
                    passengerNPC.position.set(carGroup.position.x, FLOOR_Y, carGroup.position.z + 1.6);
                    passengerNPC.visible = true;
                }
            } else if (carState.phase === 'parked') {
                carState.timer -= dt;
                passengerNPC.position.z += 2.2 * dt;
                passengerNPC.lookAt(passengerNPC.position.x, FLOOR_Y, passengerNPC.position.z + 1);
                if (carState.timer <= 0) {
                    passengerNPC.visible = false;
                    carState.phase = 'leaving';
                }
            } else if (carState.phase === 'leaving') {
                carGroup.position.x += 11.0 * dt;
                if (carGroup.position.x > 74.0) {
                    carGroup.position.x = 6.0;
                    carState.phase = 'arriving';
                }
            }
        }
        requestAnimationFrame(updatePracaModule);
    }
})();
    """
