# mod_biofilia.py
# Módulo incremental (Pacote 3): Biofilia, Gatos, Escultura Parkour, Fonte, Café/Bebedouros e Aspersores
# Alinhado ao sistema de coordenadas do Bloco 734 (Primeiro Octante, piso Y = 0.2)

def get_js_biofilia() -> str:
    return r"""
(() => {
    const bootInterval = setInterval(() => {
        const _scene = window.CAMPUS?.scene || (typeof scene !== 'undefined' ? scene : null);
        const _player = window.CAMPUS?.player || (typeof player !== 'undefined' ? player : null);
        const _pState = window.CAMPUS?.playerState || null;

        if (!_scene || !_player) return;
        clearInterval(bootInterval);
        initBiofiliaModule(_scene, _player, _pState);
    }, 220);

    function initBiofiliaModule(scene, player, pState) {
        console.log("[MOD] Biofilia, Cotidiano e Cutscenes carregados no Bloco 734.");

        const FLOOR_Y = 0.2;

        function setPlayerCoords(x, y, z) {
            if (pState && pState.pos) {
                pState.pos.set(x, y, z);
            }
            player.position.set(x, y, z);
        }

        // ==========================================
        // 1. ÁUDIO PROCEDURAL (RONRONAR, COAXAR, ASPERSOR)
        // ==========================================
        class BioAudio {
            constructor() {
                this.ctx = null;
                this.sprinklerNode = null;
                this.sprinklerGain = null;
            }
            ensure() {
                if (!this.ctx) {
                    this.ctx = new (window.AudioContext || window.webkitAudioContext)();
                }
                if (this.ctx.state === 'suspended') this.ctx.resume();
            }
            playPurr() {
                this.ensure();
                const now = this.ctx.currentTime;
                const osc = this.ctx.createOscillator();
                const lfo = this.ctx.createOscillator();
                const lfoGain = this.ctx.createGain();
                const gain = this.ctx.createGain();

                osc.type = 'triangle';
                osc.frequency.value = 54;
                lfo.frequency.value = 26;
                lfoGain.gain.value = 18;

                lfo.connect(lfoGain);
                lfoGain.connect(osc.frequency);
                gain.gain.setValueAtTime(0.001, now);
                gain.gain.linearRampToValueAtTime(0.16, now + 0.3);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 2.4);

                osc.connect(gain);
                gain.connect(this.ctx.destination);
                osc.start(now); lfo.start(now);
                osc.stop(now + 2.45); lfo.stop(now + 2.45);
            }
            playCroak() {
                this.ensure();
                const now = this.ctx.currentTime;
                const osc = this.ctx.createOscillator();
                const gain = this.ctx.createGain();
                osc.type = 'sawtooth';
                osc.frequency.setValueAtTime(115, now);
                osc.frequency.exponentialRampToValueAtTime(240, now + 0.14);
                osc.frequency.exponentialRampToValueAtTime(95, now + 0.28);
                gain.gain.setValueAtTime(0.05, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.3);
                osc.connect(gain); gain.connect(this.ctx.destination);
                osc.start(now); osc.stop(now + 0.31);
            }
            playSplash() {
                this.ensure();
                const buf = this.ctx.createBuffer(1, this.ctx.sampleRate * 0.45, this.ctx.sampleRate);
                const data = buf.getChannelData(0);
                for (let i = 0; i < data.length; i++) data[i] = (Math.random() * 2 - 1) * Math.exp(-i / 6000);
                const src = this.ctx.createBufferSource();
                src.buffer = buf;
                const filter = this.ctx.createBiquadFilter();
                filter.type = 'bandpass';
                filter.frequency.value = 950;
                const gain = this.ctx.createGain();
                gain.gain.value = 0.22;
                src.connect(filter); filter.connect(gain); gain.connect(this.ctx.destination);
                src.start();
            }
            toggleSprinklerSound(active) {
                this.ensure();
                if (active && !this.sprinklerNode) {
                    const buf = this.ctx.createBuffer(1, this.ctx.sampleRate * 2, this.ctx.sampleRate);
                    const data = buf.getChannelData(0);
                    for (let i = 0; i < data.length; i++) {
                        const pulse = Math.sin((i / this.ctx.sampleRate) * Math.PI * 10) > 0.2 ? 1 : 0.15;
                        data[i] = (Math.random() * 2 - 1) * pulse;
                    }
                    this.sprinklerNode = this.ctx.createBufferSource();
                    this.sprinklerNode.buffer = buf;
                    this.sprinklerNode.loop = true;
                    const filter = this.ctx.createBiquadFilter();
                    filter.type = 'highpass';
                    filter.frequency.value = 2400;
                    this.sprinklerGain = this.ctx.createGain();
                    this.sprinklerGain.gain.value = 0.08;
                    this.sprinklerNode.connect(filter);
                    filter.connect(this.sprinklerGain);
                    this.sprinklerGain.connect(this.ctx.destination);
                    this.sprinklerNode.start();
                } else if (!active && this.sprinklerNode) {
                    this.sprinklerNode.stop();
                    this.sprinklerNode = null;
                }
            }
        }
        const bioAudio = new BioAudio();

        // ==========================================
        // 2. HUD DE INTERAÇÃO E STATUS DE BIOFILIA
        // ==========================================
        const bioPrompt = document.createElement('div');
        bioPrompt.style.cssText = `
            position: fixed; bottom: 168px; left: 50%; transform: translateX(-50%);
            background: rgba(6, 78, 59, 0.92); color: #a7f3d0; border: 1px solid #34d399;
            padding: 8px 18px; border-radius: 20px; font-family: sans-serif;
            font-size: 13px; font-weight: 700; display: none; z-index: 9998;
            pointer-events: none; box-shadow: 0 4px 12px rgba(0,0,0,0.35);
        `;
        document.body.appendChild(bioPrompt);

        const bioStatusBadge = document.createElement('div');
        bioStatusBadge.style.cssText = `
            position: fixed; top: 82px; left: 12px;
            background: rgba(15, 23, 42, 0.84); color: #6ee7b7;
            border: 1px solid rgba(52, 211, 153, 0.45); border-radius: 999px;
            padding: 5px 12px; font-family: sans-serif; font-size: 11.5px;
            z-index: 12; pointer-events: none;
        `;
        bioStatusBadge.innerHTML = '🌿 Humor: Normal | 💧 Garrafa: 50%';
        document.body.appendChild(bioStatusBadge);

        let moodText = 'Normal';
        let bottleWater = 50;

        function updateStatusBadge(toastMsg = null) {
            bioStatusBadge.innerHTML = `🌿 Humor: <strong>${moodText}</strong> | 💧 Garrafa: <strong>${bottleWater}%</strong>`;
            if (toastMsg) {
                bioPrompt.textContent = toastMsg;
                bioPrompt.style.display = 'block';
                clearTimeout(bioPrompt._lock);
                bioPrompt._lock = setTimeout(() => { bioPrompt._lock = null; }, 2200);
            }
        }

        const particles = [];
        function spawnParticles(origin, colorHex, count = 18, upward = 2.5) {
            const geo = new THREE.SphereGeometry(0.06, 6, 6);
            const mat = new THREE.MeshBasicMaterial({ color: colorHex });
            for (let i = 0; i < count; i++) {
                const p = new THREE.Mesh(geo, mat);
                p.position.copy(origin).add(new THREE.Vector3(
                    (Math.random() - 0.5) * 1.1,
                    0.3 + Math.random() * 0.8,
                    (Math.random() - 0.5) * 1.1
                ));
                scene.add(p);
                particles.push({
                    mesh: p,
                    vel: new THREE.Vector3((Math.random() - 0.5) * 2.2, upward * (0.6 + Math.random() * 0.7), (Math.random() - 0.5) * 2.2),
                    life: 1.2 + Math.random() * 0.6
                });
            }
        }

        const bioInteractables = [];
        const solidColliders = [];

        // ==========================================
        // 3. GATOS PELO CAMPUS (DENTRO DA ÁREA DO BLOCO 734)
        // ==========================================
        const cats = [];
        const catConfigs = [
            { x: 13.5, z: 29.5, color: 0xf97316 },  // Gato Laranja (Bosque Oeste)
            { x: 61.5, z: 29.0, color: 0x1e293b },  // Gato Preto (Perto do RU)
            { x: 21.0, z: 58.0, color: 0xf8fafc }   // Gato Branco (Ao lado do Campo)
        ];

        catConfigs.forEach((cfg, idx) => {
            const cat = new THREE.Group();
            const mat = new THREE.MeshStandardMaterial({ color: cfg.color, roughness: 0.7 });
            const body = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.22, 0.46), mat);
            body.position.y = 0.22;
            body.castShadow = true;
            const head = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.2, 0.2), mat);
            head.position.set(0, 0.34, 0.26);
            const earL = new THREE.Mesh(new THREE.ConeGeometry(0.04, 0.08, 4), mat);
            earL.position.set(-0.07, 0.47, 0.26);
            const earR = earL.clone();
            earR.position.x = 0.07;
            const tail = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.03, 0.35), mat);
            tail.position.set(0, 0.36, -0.28);
            tail.rotation.x = -0.6;
            cat.add(body, head, earL, earR, tail);
            cat.position.set(cfg.x, FLOOR_Y, cfg.z);
            scene.add(cat);

            const catObj = {
                mesh: cat,
                tail,
                home: new THREE.Vector3(cfg.x, FLOOR_Y, cfg.z),
                angle: idx * 2.1,
                rubTimer: 0
            };
            cats.push(catObj);

            bioInteractables.push({
                getPos: () => cat.position,
                radius: 2.2,
                label: '[E] Acariciar gato',
                action: () => {
                    catObj.rubTimer = 2.6;
                    moodText = 'Biofilia / Relaxado 🐱';
                    bioAudio.playPurr();
                    spawnParticles(cat.position, 0xf472b6, 12, 1.5);
                    startCutscene('pet_cat', 2.2, cat.position);
                    updateStatusBadge('🐱 Ronronar! O gato se esfregou na sua perna.');
                }
            });
        });

        // ==========================================
        // 4. ÁRVORES ABRAÇÁVEIS & GRAMADO DO ANJINHO
        // ==========================================
        const treeCoords = [
            { x: 9.5, z: 42.0 }, { x: 63.0, z: 16.5 }, { x: 12.0, z: 56.0 }, { x: 62.0, z: 65.0 }
        ];
        treeCoords.forEach((tc) => {
            const tree = new THREE.Group();
            const trunk = new THREE.Mesh(
                new THREE.CylinderGeometry(0.32, 0.45, 3.2),
                new THREE.MeshStandardMaterial({ color: 0x78350f, roughness: 0.9 })
            );
            trunk.position.y = 1.6;
            trunk.castShadow = true;
            const crown = new THREE.Mesh(
                new THREE.DodecahedronGeometry(2.1, 1),
                new THREE.MeshStandardMaterial({ color: 0x15803d, roughness: 0.8 })
            );
            crown.position.y = 3.9;
            crown.castShadow = true;
            tree.add(trunk, crown);
            tree.position.set(tc.x, FLOOR_Y, tc.z);
            scene.add(tree);

            bioInteractables.push({
                getPos: () => tree.position,
                radius: 2.5,
                label: '[E] Abraçar árvore / Tocar folhas',
                action: () => {
                    moodText = 'Biofilia / Conectado 🌳';
                    spawnParticles(tree.position.clone().add(new THREE.Vector3(0, 1.5, 0)), 0x4ade80, 22, 2.2);
                    startCutscene('hug_tree', 1.8, tree.position);
                    updateStatusBadge('🌳 Energia renovada pela natureza! (+Biofilia)');
                }
            });

            const bush = new THREE.Mesh(
                new THREE.SphereGeometry(0.85, 10, 8),
                new THREE.MeshStandardMaterial({ color: 0x22c55e, roughness: 0.85 })
            );
            bush.scale.set(1.3, 0.8, 1.3);
            bush.position.set(tc.x + 2.2, FLOOR_Y + 0.5, tc.z + 1.1);
            bush.castShadow = true;
            scene.add(bush);
        });

        // Zona de Gramado para "Anjinho na Grama" (Sudoeste, ao lado do campo)
        const grassPatch = new THREE.Mesh(
            new THREE.CircleGeometry(3.4, 24),
            new THREE.MeshStandardMaterial({ color: 0x4ade80, roughness: 0.95 })
        );
        grassPatch.rotation.x = -Math.PI / 2;
        grassPatch.position.set(14.5, FLOOR_Y + 0.02, 63.0);
        grassPatch.receiveShadow = true;
        scene.add(grassPatch);

        bioInteractables.push({
            getPos: () => grassPatch.position,
            radius: 3.3,
            label: '[E] Fazer "Anjinho" na grama',
            action: () => {
                moodText = 'Paz Interior 🌿';
                spawnParticles(grassPatch.position, 0x86efac, 24, 1.8);
                startCutscene('grass_angel', 2.8, grassPatch.position);
                updateStatusBadge('🌿 Fazendo anjinho na grama sob o céu do campus!');
            }
        });

        // ==========================================
        // 5. ESCULTURA PARKOUR (CALÇADA SUDESTE LIVRE — FORA DA RUA!)
        // ==========================================
        const sculptureGroup = new THREE.Group();
        const SCULP_X = 65.5, SCULP_Z = 54.0;
        sculptureGroup.position.set(SCULP_X, FLOOR_Y, SCULP_Z);
        scene.add(sculptureGroup);

        const sculpMat = new THREE.MeshStandardMaterial({ color: 0xd97706, metalness: 0.35, roughness: 0.45 });
        [-2.2, 0, 2.2].forEach((offsetZ, i) => {
            const frame = new THREE.Group();
            frame.position.set(0, 0, offsetZ);
            frame.rotation.z = (i - 1) * 0.12;

            const leftPillar = new THREE.Mesh(new THREE.BoxGeometry(0.35, 2.4, 0.35), sculpMat);
            leftPillar.position.set(-0.95, 1.2, 0);
            leftPillar.castShadow = true;

            const rightPillar = new THREE.Mesh(new THREE.BoxGeometry(0.35, 2.4, 0.35), sculpMat);
            rightPillar.position.set(0.95, 1.2, 0);
            rightPillar.castShadow = true;

            const topBeam = new THREE.Mesh(new THREE.BoxGeometry(2.25, 0.35, 0.35), sculpMat);
            topBeam.position.set(0, 2.35, 0);
            topBeam.castShadow = true;

            const bottomBeam = new THREE.Mesh(new THREE.BoxGeometry(2.25, 0.35, 0.35), sculpMat);
            bottomBeam.position.set(0, 0.25, 0);

            frame.add(leftPillar, rightPillar, topBeam, bottomBeam);
            sculptureGroup.add(frame);

            solidColliders.push(
                { minX: SCULP_X - 1.15, maxX: SCULP_X - 0.75, minZ: SCULP_Z + offsetZ - 0.25, maxZ: SCULP_Z + offsetZ + 0.25 },
                { minX: SCULP_X + 0.75, maxX: SCULP_X + 1.15, minZ: SCULP_Z + offsetZ - 0.25, maxZ: SCULP_Z + offsetZ + 0.25 }
            );
        });

        bioInteractables.push({
            getPos: () => new THREE.Vector3(SCULP_X, FLOOR_Y + 0.4, SCULP_Z),
            radius: 4.5,
            label: '[E] Parkour: Pular por dentro dos arcos da escultura',
            action: () => {
                startCutscene('parkour_sculpture', 2.4, new THREE.Vector3(SCULP_X, FLOOR_Y, SCULP_Z));
                updateStatusBadge('🤸 Parkour universitário! Atravessando os vãos!');
            }
        });

        // ==========================================
        // 6. FONTE COM VITÓRIAS-RÉGIAS, SAPOS E DANÇA DAS ÁGUAS (JARDIM OESTE)
        // ==========================================
        const fountainGroup = new THREE.Group();
        const FOUNT_X = 11.5, FOUNT_Z = 47.5;
        fountainGroup.position.set(FOUNT_X, FLOOR_Y, FOUNT_Z);
        scene.add(fountainGroup);

        const rim = new THREE.Mesh(
            new THREE.CylinderGeometry(3.0, 3.2, 0.65, 24),
            new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.6 })
        );
        rim.position.y = 0.32;
        rim.castShadow = true;
        rim.receiveShadow = true;
        fountainGroup.add(rim);

        const waterSurface = new THREE.Mesh(
            new THREE.CylinderGeometry(2.75, 2.75, 0.58, 24),
            new THREE.MeshStandardMaterial({ color: 0x0284c7, roughness: 0.15, metalness: 0.2 })
        );
        waterSurface.position.y = 0.34;
        fountainGroup.add(waterSurface);

        const lily1 = new THREE.Mesh(
            new THREE.CylinderGeometry(0.52, 0.52, 0.05, 16),
            new THREE.MeshStandardMaterial({ color: 0x16a34a })
        );
        lily1.position.set(-1.0, 0.65, 0.55);
        const lily2 = lily1.clone();
        lily2.position.set(1.1, 0.65, -0.45);
        fountainGroup.add(lily1, lily2);

        const frog = new THREE.Mesh(
            new THREE.SphereGeometry(0.14, 10, 8),
            new THREE.MeshStandardMaterial({ color: 0x65a30d })
        );
        frog.scale.set(1.2, 0.85, 1.3);
        frog.position.copy(lily1.position).add(new THREE.Vector3(0, 0.1, 0));
        fountainGroup.add(frog);

        let fountainDanceActive = true;
        const waterJets = [];
        for (let j = 0; j < 8; j++) {
            const angle = (j / 8) * Math.PI * 2;
            const jet = new THREE.Mesh(
                new THREE.CylinderGeometry(0.05, 0.08, 1.0, 8),
                new THREE.MeshBasicMaterial({ color: 0xbae6fd, transparent: true, opacity: 0.75 })
            );
            jet.position.set(Math.cos(angle) * 1.8, 0.9, Math.sin(angle) * 1.8);
            fountainGroup.add(jet);
            waterJets.push({ mesh: jet, phase: j * 0.8 });
        }

        bioInteractables.push({
            getPos: () => fountainGroup.position,
            radius: 4.3,
            label: '[E] Molhar o rosto na fonte | [R] Dança das Águas',
            action: () => {
                const pPos = (pState && pState.pos) ? pState.pos : player.position;
                bioAudio.playSplash();
                spawnParticles(pPos, 0x38bdf8, 18, 2.0);
                moodText = 'Refrescado 💦';
                startCutscene('wash_face', 1.6, fountainGroup.position);
                updateStatusBadge('💦 Rosto lavado na fonte! Que refrescante.');
            }
        });

        window.addEventListener('keydown', (e) => {
            const pPos = (pState && pState.pos) ? pState.pos : player.position;
            if (e.code === 'KeyR' && pPos.distanceTo(fountainGroup.position) < 5.0) {
                fountainDanceActive = !fountainDanceActive;
                waterJets.forEach(j => j.mesh.visible = fountainDanceActive);
                updateStatusBadge(fountainDanceActive ? '⛲ Dança das águas LIGADA!' : '⛲ Dança das águas DESLIGADA.');
            }
        });

        // ==========================================
        // 7. BEBEDOUROS DETALHADOS, CAFÉ EXPRESSO & IRRIGAÇÃO DO CAMPO
        // ==========================================
        function playDrinkSound() {
            bioAudio.ensure();
            [0, 0.28, 0.56].forEach((offset) => {
                const now = bioAudio.ctx.currentTime + offset;
                const osc = bioAudio.ctx.createOscillator();
                const gain = bioAudio.ctx.createGain();
                osc.type = 'sine';
                osc.frequency.setValueAtTime(320, now);
                osc.frequency.exponentialRampToValueAtTime(640, now + 0.16);
                gain.gain.setValueAtTime(0.001, now);
                gain.gain.linearRampToValueAtTime(0.14, now + 0.04);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.20);
                osc.connect(gain);
                gain.connect(bioAudio.ctx.destination);
                osc.start(now);
                osc.stop(now + 0.22);
            });
        }

        function createWaterFountain(x, z, labelText) {
            const grp = new THREE.Group();
            grp.position.set(x, FLOOR_Y, z);

            // Corpo inox do bebedouro
            const body = new THREE.Mesh(
                new THREE.BoxGeometry(0.58, 1.05, 0.52),
                new THREE.MeshStandardMaterial({ color: 0xcbd5e1, metalness: 0.75, roughness: 0.25 })
            );
            body.position.y = 0.525;
            body.castShadow = true;

            // Cuba superior e torneira cromada
            const basin = new THREE.Mesh(
                new THREE.BoxGeometry(0.52, 0.08, 0.46),
                new THREE.MeshStandardMaterial({ color: 0x0284c7, roughness: 0.2 })
            );
            basin.position.y = 1.07;

            const spout = new THREE.Mesh(
                new THREE.CylinderGeometry(0.025, 0.025, 0.18, 8),
                new THREE.MeshStandardMaterial({ color: 0xf8fafc, metalness: 0.9 })
            );
            spout.position.set(0.14, 1.16, 0);
            spout.rotation.z = 0.45;

            grp.add(body, basin, spout);
            scene.add(grp);

            bioInteractables.push({
                getPos: () => grp.position,
                radius: 2.2,
                label: labelText,
                action: () => {
                    bottleWater = 100;
                    moodText = 'Hidratado 💧';
                    playDrinkSound();
                    spawnParticles(grp.position.clone().add(new THREE.Vector3(0, 1.15, 0)), 0x38bdf8, 14, 1.6);
                    startCutscene('drink_water', 1.8, grp.position);
                    updateStatusBadge('💧 Você bebeu água gelada e encheu sua garrafinha (100%)!');
                }
            });
        }

        function createDispenser(x, z, colorHex, labelText, onUse) {
            const box = new THREE.Mesh(
                new THREE.BoxGeometry(0.7, 1.35, 0.65),
                new THREE.MeshStandardMaterial({ color: colorHex, metalness: 0.4, roughness: 0.3 })
            );
            box.position.set(x, FLOOR_Y + 0.68, z);
            box.castShadow = true;
            scene.add(box);

            bioInteractables.push({
                getPos: () => box.position,
                radius: 2.2,
                label: labelText,
                action: onUse
            });
        }

        // Bebedouro ao lado oeste do Campo de Futebol (X = 24.5, Z = 63.0)
        createWaterFountain(24.5, 63.0, '[E] Beber água no bebedouro / Encher garrafinha');

        // Estação próxima ao RU (X = 61.0..63.8, Z = 43.5)
        createDispenser(61.0, 43.5, 0xcbd5e1, '[E] Lavar as mãos na pia externa', () => {
            bioAudio.playSplash();
            updateStatusBadge('🧼 Mãos higienizadas!');
        });
        createWaterFountain(62.4, 43.5, '[E] Bebedouro (Beber água e encher garrafa)');
        createDispenser(63.8, 43.5, 0x451a03, '[E] Tomar café na máquina externa', () => {
            moodText = 'Cafeinado ⚡';
            updateStatusBadge('☕ Café expresso tomado! Energia no máximo.');
        });  
        // Painel de Irrigação do Campo de Futebol (Lado Leste do Campo: X = 51.5, Z = 63.0)
        let fieldSprinklersOn = false;
        const sprinklerHeads = [
            new THREE.Vector3(31.0, FLOOR_Y + 0.15, 59.5), new THREE.Vector3(45.0, FLOOR_Y + 0.15, 59.5),
            new THREE.Vector3(31.0, FLOOR_Y + 0.15, 66.5), new THREE.Vector3(45.0, FLOOR_Y + 0.15, 66.5)
        ];
        createDispenser(51.5, 63.0, 0x16a34a, '[E] Ligar/Desligar Irrigação do Gramado', () => {
            fieldSprinklersOn = !fieldSprinklersOn;
            bioAudio.toggleSprinklerSound(fieldSprinklersOn);
            updateStatusBadge(fieldSprinklersOn
                ? '🚿 Aspersores do campo LIGADOS (ts-ts-ts)!'
                : '🚿 Aspersores do campo DESLIGADOS.');
        });

        // ==========================================
        // 8. ABRAÇAR AMIGO(A) NA PRAÇA DO BLOCO 734
        // ==========================================
        const friendNPC = new THREE.Group();
        const fBody = new THREE.Mesh(
            new THREE.CylinderGeometry(0.25, 0.27, 1.1),
            new THREE.MeshStandardMaterial({ color: 0xa855f7 })
        );
        fBody.position.y = 0.8;
        fBody.castShadow = true;
        const fHead = new THREE.Mesh(
            new THREE.SphereGeometry(0.22, 12, 12),
            new THREE.MeshStandardMaterial({ color: 0xf1c27d })
        );
        fHead.position.y = 1.58;
        friendNPC.add(fBody, fHead);
        friendNPC.position.set(13.5, FLOOR_Y, 17.5);
        scene.add(friendNPC);

        bioInteractables.push({
            getPos: () => friendNPC.position,
            radius: 2.3,
            label: '[E] Abraçar amigo(a)',
            action: () => {
                moodText = 'Amizade / Feliz 💜';
                spawnParticles(friendNPC.position.clone().add(new THREE.Vector3(0, 1.2, 0)), 0xc084fc, 15, 1.8);
                startCutscene('hug_friend', 1.6, friendNPC.position);
                updateStatusBadge('🤗 Você deu um abraço apertado no seu amigo!');
            }
        });

        // ==========================================
        // 9. GERENCIADOR DE CUTSCENES E LOOP PRINCIPAL
        // ==========================================
        let cutscene = null;
        let activeBioItem = null;

        function startCutscene(type, duration, targetPos) {
            cutscene = { type, timer: duration, max: duration, target: targetPos.clone() };
        }

        window.addEventListener('keydown', (e) => {
            if (e.code === 'KeyE' && activeBioItem && !cutscene) {
                activeBioItem.action();
            }
        });

        let lastTime = performance.now();
        let frogTimer = 0;
        let frogTarget = lily2.position.clone();

        function updateBioModule(now) {
            requestAnimationFrame(updateBioModule);
            const dt = Math.min((now - lastTime) / 1000, 0.05);
            const elapsed = now * 0.001;
            lastTime = now;

            const pPos = (pState && pState.pos) ? pState.pos : player.position;

            for (let i = particles.length - 1; i >= 0; i--) {
                const p = particles[i];
                p.life -= dt;
                p.mesh.position.addScaledVector(p.vel, dt);
                p.vel.y -= 3.2 * dt;
                if (p.life <= 0) {
                    scene.remove(p.mesh);
                    particles.splice(i, 1);
                }
            }

            if (fieldSprinklersOn && Math.random() < 0.45) {
                const sp = sprinklerHeads[Math.floor(Math.random() * sprinklerHeads.length)];
                spawnParticles(sp, 0x7dd3fc, 2, 3.2);
            }

            cats.forEach(c => {
                c.tail.rotation.z = Math.sin(elapsed * 5 + c.angle) * 0.35;
                if (c.rubTimer > 0) {
                    c.rubTimer -= dt;
                    c.angle += 4.5 * dt;
                    c.mesh.position.x = pPos.x + Math.cos(c.angle) * 0.65;
                    c.mesh.position.z = pPos.z + Math.sin(c.angle) * 0.65;
                    c.mesh.lookAt(pPos.x, FLOOR_Y + 0.2, pPos.z);
                }
            });

            if (fountainDanceActive) {
                waterJets.forEach(j => {
                    const h = 0.6 + Math.abs(Math.sin(elapsed * 3.5 + j.phase)) * 1.9;
                    j.mesh.scale.y = h;
                    j.mesh.position.y = 0.55 + h * 0.5;
                });
            }
            frogTimer += dt;
            if (frogTimer > 2.8) {
                frogTimer = 0;
                const choices = [lily1.position, lily2.position, new THREE.Vector3(0, 0.6, 0)];
                frogTarget = choices[Math.floor(Math.random() * choices.length)].clone();
                if (pPos.distanceTo(fountainGroup.position) < 12) bioAudio.playCroak();
            }
            frog.position.lerp(frogTarget.clone().add(new THREE.Vector3(0, 0.1, 0)), 4 * dt);
            frog.position.y = 0.72 + Math.abs(Math.sin(frogTimer * Math.PI * 1.4)) * 0.45;

            solidColliders.forEach(box => {
                if (pPos.x > box.minX && pPos.x < box.maxX &&
                    pPos.z > box.minZ && pPos.z < box.maxZ) {
                    pPos.x += (pPos.x < SCULP_X ? -0.2 : 0.2);
                }
            });

            // Cutscenes atuando diretamente em pState.pos para não conflitar com o loop do app.py
            if (cutscene) {
                cutscene.timer -= dt;
                const progress = 1 - (cutscene.timer / cutscene.max);

                if (cutscene.type === 'grass_angel') {
                    player.rotation.x = -Math.PI / 2;
                    setPlayerCoords(grassPatch.position.x, FLOOR_Y + 0.35, grassPatch.position.z);
                    player.rotation.z = Math.sin(elapsed * 12) * 0.22;
                } else if (cutscene.type === 'parkour_sculpture') {
                    const curZ = (SCULP_Z - 3.4) + progress * 6.8;
                    const curY = FLOOR_Y + Math.abs(Math.sin(progress * Math.PI * 3)) * 1.05;
                    setPlayerCoords(SCULP_X, curY, curZ);
                    if (pState) pState.yaw = 0;
                } else if (cutscene.type === 'drink_water') {
                    const ang = Math.atan2(cutscene.target.x - pPos.x, cutscene.target.z - pPos.z);
                    if (pState) pState.yaw = ang;
                    player.rotation.x = 0.35; // Inclina o tronco sobre o bico do bebedouro                    
                } else if (cutscene.type === 'pet_cat' || cutscene.type === 'wash_face') {
                    setPlayerCoords(pPos.x, FLOOR_Y - 0.25, pPos.z);
                } else if (cutscene.type === 'hug_friend' || cutscene.type === 'hug_tree') {
                    const ang = Math.atan2(cutscene.target.x - pPos.x, cutscene.target.z - pPos.z);
                    if (pState) pState.yaw = ang;
                }

                if (cutscene.timer <= 0) {
                    player.rotation.x = 0;
                    player.rotation.z = 0;
                    setPlayerCoords(pPos.x, FLOOR_Y, pPos.z);
                    cutscene = null;
                }
            }

            activeBioItem = null;
            let bestDist = Infinity;
            for (const item of bioInteractables) {
                const d = pPos.distanceTo(item.getPos());
                if (d < item.radius && d < bestDist) {
                    bestDist = d;
                    activeBioItem = item;
                }
            }

            if (!bioPrompt._lock) {
                if (activeBioItem && !cutscene) {
                    bioPrompt.textContent = activeBioItem.label;
                    bioPrompt.style.display = 'block';
                } else {
                    bioPrompt.style.display = 'none';
                }
            }
        }
        requestAnimationFrame(updateBioModule);
    }
})();
    """
