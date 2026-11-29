# mod_praca.py
# Módulo incremental: Praça de Alimentação + Rotinas de NPCs e Carros por Waypoints

def get_js_praca() -> str:
    return r"""
(() => {
    // Aguarda a cena principal do app.py estar inicializada
    const bootInterval = setInterval(() => {
        const _scene = window.CAMPUS?.scene || (typeof scene !== 'undefined' ? scene : null);
        const _player = window.CAMPUS?.player || (typeof player !== 'undefined' ? player : null);
        const _camera = window.CAMPUS?.camera || (typeof camera !== 'undefined' ? camera : null);

        if (!_scene || !_player) return;
        clearInterval(bootInterval);
        initPracaAndRoutines(_scene, _player, _camera);
    }, 200);

    function initPracaAndRoutines(scene, player, camera) {
        console.log("[MOD] Praça de Alimentação e Rotinas de NPCs carregados.");

        // Coordenada base em frente à escada dos fundos (ajustável conforme seu mapa)
        const BASE_X = -24;
        const BASE_Z = -18;

        // ==========================================
        // 1. HUD DE INTERAÇÃO (TECLA E) E STATUS
        // ==========================================
        const promptEl = document.createElement('div');
        promptEl.style.cssText = `
            position: fixed; bottom: 130px; left: 50%; transform: translateX(-50%);
            background: rgba(15, 23, 42, 0.9); color: #fde047; border: 1px solid #facc15;
            padding: 8px 18px; border-radius: 20px; font-family: sans-serif;
            font-size: 14px; font-weight: bold; display: none; z-index: 9999;
            box-shadow: 0 4px 15px rgba(0,0,0,0.4); pointer-events: none;
        `;
        document.body.appendChild(promptEl);

        const toastEl = document.createElement('div');
        toastEl.style.cssText = `
            position: fixed; top: 115px; left: 50%; transform: translateX(-50%);
            background: rgba(22, 101, 52, 0.92); color: #fff;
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

        // ==========================================
        // 2. ESTRUTURA DA PRAÇA DE ALIMENTAÇÃO
        // ==========================================
        const pracaGroup = new THREE.Group();
        pracaGroup.position.set(BASE_X, 0, BASE_Z);
        scene.add(pracaGroup);

        // Piso elevado da praça
        const floor = new THREE.Mesh(
            new THREE.BoxGeometry(16, 0.16, 12),
            new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.7 })
        );
        floor.position.y = 0.08;
        floor.receiveShadow = true;
        pracaGroup.add(floor);

        // Cobertura (Teto) e 6 Colunas de Sustentação
        const roof = new THREE.Mesh(
            new THREE.BoxGeometry(16.8, 0.35, 12.8),
            new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.6 })
        );
        roof.position.y = 4.2;
        roof.castShadow = true;
        pracaGroup.add(roof);

        const colGeo = new THREE.CylinderGeometry(0.18, 0.2, 4.1);
        const colMat = new THREE.MeshStandardMaterial({ color: 0x94a3b8, metalness: 0.4 });
        [[-7.5, -5.5], [0, -5.5], [7.5, -5.5], [-7.5, 5.5], [0, 5.5], [7.5, 5.5]].forEach(([cx, cz]) => {
            const col = new THREE.Mesh(colGeo, colMat);
            col.position.set(cx, 2.05, cz);
            col.castShadow = true;
            pracaGroup.add(col);
        });

        // 3 Ventiladores Giratórios no Alto
        const ceilingFans = [];
        [-4.5, 0, 4.5].forEach(fx => {
            const fanPivot = new THREE.Group();
            fanPivot.position.set(fx, 3.85, 0);
            const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.25), colMat);
            fanPivot.add(hub);
            for (let b = 0; b < 4; b++) {
                const blade = new THREE.Mesh(
                    new THREE.BoxGeometry(1.4, 0.04, 0.22),
                    new THREE.MeshStandardMaterial({ color: 0xf8fafc })
                );
                blade.rotation.y = (Math.PI / 2) * b;
                fanPivot.add(blade);
            }
            pracaGroup.add(fanPivot);
            ceilingFans.push(fanPivot);
        });

        // Estação de Pias para Lavar as Mãos (Esquerda: X = -6.2, Z = -3.8)
        const sinkStation = new THREE.Mesh(
            new THREE.BoxGeometry(2.6, 0.95, 0.9),
            new THREE.MeshStandardMaterial({ color: 0xcbd5e1, metalness: 0.5, roughness: 0.3 })
        );
        sinkStation.position.set(-6.2, 0.55, -3.8);
        sinkStation.castShadow = true;
        pracaGroup.add(sinkStation);

        // Balcão de Autoatendimento (Centro-Fundo: X = 0, Z = -4.2)
        const buffetCounter = new THREE.Mesh(
            new THREE.BoxGeometry(5.2, 1.05, 1.2),
            new THREE.MeshStandardMaterial({ color: 0xb45309, roughness: 0.5 })
        );
        buffetCounter.position.set(0, 0.6, -4.2);
        buffetCounter.castShadow = true;
        pracaGroup.add(buffetCounter);

        // Vidro protetor (Saliva guard)
        const glassGuard = new THREE.Mesh(
            new THREE.BoxGeometry(5.0, 0.55, 0.08),
            new THREE.MeshStandardMaterial({ color: 0xbae6fd, transparent: true, opacity: 0.45 })
        );
        glassGuard.position.set(0, 1.38, -3.8);
        pracaGroup.add(glassGuard);

        // Estação de Devolução de Bandejas (Direita: X = 6.2, Z = -3.8)
        const returnRack = new THREE.Mesh(
            new THREE.BoxGeometry(1.8, 1.35, 0.9),
            new THREE.MeshStandardMaterial({ color: 0x475569 })
        );
        returnRack.position.set(6.2, 0.75, -3.8);
        returnRack.castShadow = true;
        pracaGroup.add(returnRack);

        // Mesas com Bancos (2 fileiras de 3 mesas)
        const tablePositions = [
            [-4.5, 0.2], [0, 0.2], [4.5, 0.2],
            [-4.5, 3.4], [0, 3.4], [4.5, 3.4]
        ];
        const tableMat = new THREE.MeshStandardMaterial({ color: 0xf97316, roughness: 0.4 });
        const benchMat = new THREE.MeshStandardMaterial({ color: 0x1e293b });

        tablePositions.forEach(([tx, tz]) => {
            const tbl = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.1, 1.1), tableMat);
            tbl.position.set(tx, 0.85, tz);
            tbl.castShadow = true;
            tbl.receiveShadow = true;
            pracaGroup.add(tbl);

            const leg = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.75, 0.3), benchMat);
            leg.position.set(tx, 0.45, tz);
            pracaGroup.add(leg);

            [-0.85, 0.85].forEach(bz => {
                const bench = new THREE.Mesh(new THREE.BoxGeometry(2.1, 0.08, 0.35), benchMat);
                bench.position.set(tx, 0.5, tz + bz);
                bench.castShadow = true;
                pracaGroup.add(bench);
            });
        });

        // Bandeja visual na mão do jogador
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
        playerTray.position.set(0, 1.05, -0.45);
        playerTray.visible = false;
        player.add(playerTray);

        // ==========================================
        // 3. FLUXO DE INTERAÇÃO (TECLA E)
        // ==========================================
        const mealState = {
            washedHands: false,
            trayStatus: 'none', // 'none' | 'full' | 'dirty'
            eatingTimer: 0
        };

        const interactables = [
            {
                id: 'sink',
                worldPos: new THREE.Vector3(BASE_X - 6.2, 0.5, BASE_Z - 3.2),
                radius: 2.1,
                label: '[E] Lavar as mãos na pia',
                action: () => {
                    mealState.washedHands = true;
                    notify('🧼 Mãos limpas! Bônus de higiene ativado.');
                }
            },
            {
                id: 'buffet',
                worldPos: new THREE.Vector3(BASE_X, 0.5, BASE_Z - 3.2),
                radius: 2.6,
                label: '[E] Servir bandeja no balcão',
                action: () => {
                    if (mealState.trayStatus !== 'none') {
                        notify('⚠️ Você já está segurando uma bandeja!');
                        return;
                    }
                    mealState.trayStatus = 'full';
                    foodPlate.material.color.setHex(0xffffff);
                    juiceCup.visible = true;
                    playerTray.visible = true;
                    notify(mealState.washedHands
                        ? '🍛 Bandeja servida! (Mãos limpas: +Energia Extra)'
                        : '🍛 Bandeja servida! Procure uma mesa livre.');
                }
            },
            {
                id: 'return',
                worldPos: new THREE.Vector3(BASE_X + 6.2, 0.5, BASE_Z - 3.2),
                radius: 2.1,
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

        // Adiciona cada mesa como ponto de interação para sentar e comer
        tablePositions.forEach(([tx, tz], idx) => {
            interactables.push({
                id: 'table_' + idx,
                worldPos: new THREE.Vector3(BASE_X + tx, 0.5, BASE_Z + tz),
                radius: 1.9,
                label: '[E] Sentar e almoçar na mesa',
                action: () => {
                    if (mealState.trayStatus !== 'full') {
                        notify('🍽️ Pegue uma bandeja com comida no balcão primeiro!');
                        return;
                    }
                    mealState.eatingTimer = 2.6;
                    player.position.set(BASE_X + tx, 0.1, BASE_Z + tz + 0.85);
                    player.lookAt(BASE_X + tx, 0.8, BASE_Z + tz);
                    notify('😋 Almoçando no Restaurante Universitário...');
                }
            });
        });

        let activeInteractable = null;
        window.addEventListener('keydown', (e) => {
            if (e.code === 'KeyE' && activeInteractable && mealState.eatingTimer <= 0) {
                activeInteractable.action();
            }
        });

        // ==========================================
        // 4. SISTEMA DE ROTINAS DE NPCs (WAYPOINTS)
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

        // A) Grupos caminhando e conversando entre Blocos e Praça
        const groupRoute = [
            new THREE.Vector3(-12, 0.1, 12),
            new THREE.Vector3(-18, 0.1, -6),
            new THREE.Vector3(BASE_X, 0.1, BASE_Z + 7),
            new THREE.Vector3(10, 0.1, -12)
        ];
        for (let gIdx = 0; gIdx < 2; gIdx++) {
            for (let member = 0; member < 3; member++) {
                const npc = buildStudentNPC(colors[(gIdx * 3 + member) % colors.length]);
                const startWp = (gIdx * 2) % groupRoute.length;
                npc.position.copy(groupRoute[startWp]).add(new THREE.Vector3(member * 0.75, 0, 0));
                scene.add(npc);
                campusNPCs.push({
                    mesh: npc,
                    type: 'group',
                    waypoints: groupRoute,
                    wpIndex: (startWp + 1) % groupRoute.length,
                    offset: new THREE.Vector3((member - 1) * 0.85, 0, (member % 2) * 0.5),
                    speed: 2.3
                });
            }
        }

        // B) Estudantes Atrasados correndo para aula
        const lateRoute = [
            new THREE.Vector3(24, 0.1, 18),
            new THREE.Vector3(6, 0.1, 4),
            new THREE.Vector3(-8, 0.1, -20)
        ];
        for (let i = 0; i < 3; i++) {
            const runner = buildStudentNPC(0xef4444);
            runner.position.copy(lateRoute[0]).add(new THREE.Vector3(i * 3, 0, i * 2));
            scene.add(runner);
            campusNPCs.push({
                mesh: runner,
                type: 'late',
                waypoints: lateRoute,
                wpIndex: 1,
                offset: new THREE.Vector3(0, 0, 0),
                speed: 5.8
            });
        }

        // C) Estudantes Relaxando sob Árvores com Notebook / Livro
        const chillSpots = [
            { x: -12, z: -26 }, { x: -10.5, z: -25.2 }, { x: 16, z: -26 }
        ];
        chillSpots.forEach((spot, i) => {
            const chiller = buildStudentNPC(colors[i + 1], true);
            chiller.position.set(spot.x, -0.25, spot.z); // Sentado no gramado
            chiller.rotation.y = i * 1.1;
            scene.add(chiller);
        });

        // ==========================================
        // 5. TRÁFEGO DE CARROS CHEGANDO E SAINDO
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
        carGroup.position.set(32, 0.1, -35);
        scene.add(carGroup);

        const passengerNPC = buildStudentNPC(0xfacc15);
        passengerNPC.visible = false;
        scene.add(passengerNPC);

        const carState = {
            phase: 'arriving', // 'arriving' | 'parked' | 'leaving'
            timer: 0,
            parkPos: new THREE.Vector3(32, 0.1, -8)
        };

        // ==========================================
        // 6. LOOP DE ATUALIZAÇÃO DO MÓDULO
        // ==========================================
        let lastTime = performance.now();

        function updatePracaModule(now) {
            requestAnimationFrame(updatePracaModule);
            const dt = Math.min((now - lastTime) / 1000, 0.05);
            lastTime = now;

            // Gira ventiladores da praça
            ceilingFans.forEach(fan => fan.rotation.y += 6.5 * dt);

            // Cutscene comendo na mesa
            if (mealState.eatingTimer > 0) {
                mealState.eatingTimer -= dt;
                if (mealState.eatingTimer <= 0) {
                    mealState.trayStatus = 'dirty';
                    foodPlate.material.color.setHex(0x9ca3af); // Prato vazio
                    juiceCup.visible = false;
                    notify('✅ Refeição concluída! Leve a bandeja até a devolução.');
                }
            }

            // Verifica proximidade com pontos interativos da Praça
            activeInteractable = null;
            let bestDist = Infinity;
            for (const item of interactables) {
                const d = player.position.distanceTo(item.worldPos);
                if (d < item.radius && d < bestDist) {
                    bestDist = d;
                    activeInteractable = item;
                }
            }
            if (activeInteractable && mealState.eatingTimer <= 0) {
                promptEl.textContent = activeInteractable.label;
                promptEl.style.display = 'block';
            } else {
                promptEl.style.display = 'none';
            }

            // Atualiza Rotinas dos NPCs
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

            // Atualiza Carro chegando/estacionando/desembarcando
            if (carState.phase === 'arriving') {
                carGroup.position.z += 9.5 * dt;
                if (carGroup.position.z >= carState.parkPos.z) {
                    carGroup.position.z = carState.parkPos.z;
                    carState.phase = 'parked';
                    carState.timer = 4.0;
                    passengerNPC.position.set(carGroup.position.x - 1.5, 0.1, carGroup.position.z);
                    passengerNPC.visible = true;
                }
            } else if (carState.phase === 'parked') {
                carState.timer -= dt;
                passengerNPC.position.x -= 2.2 * dt; // Estudante caminhando para o campus
                passengerNPC.lookAt(passengerNPC.position.x - 1, 0.1, passengerNPC.position.z);
                if (carState.timer <= 0) {
                    passengerNPC.visible = false;
                    carState.phase = 'leaving';
                }
            } else if (carState.phase === 'leaving') {
                carGroup.position.z += 11.0 * dt;
                if (carGroup.position.z > 38) {
                    carGroup.position.z = -38;
                    carState.phase = 'arriving';
                }
            }
        }
        requestAnimationFrame(updatePracaModule);
    }
})();
    """
