# mod_biofilia.py
# Módulo incremental (Pacote 3): Biofilia, Gatos (Cutscene Agachada), Cachorro Guarda (Quest Almoço RU),
# Quest de Desenho (estilo AC Shadows), Escultura Parkour, Fonte e Aspersores.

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
        console.log("[MOD] Biofilia: Cutscene Gato, Cão Guarda do Lab e Quest de Desenho ativos.");

        const FLOOR_Y = 0.2;
        const playerRoot = player.grp || player;

        function setPlayerCoords(x, y, z) {
            if (pState && pState.pos) {
                pState.pos.set(x, y, z);
            }
            if (playerRoot.position) {
                playerRoot.position.set(x, y, z);
            }
        }

        // ==========================================
        // 1. ÁUDIO PROCEDURAL (RONRONAR, LATIDO, COAXAR, ASPERSOR, LÁPIS)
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
            playBark() {
                this.ensure();
                [0, 0.22].forEach((offset) => {
                    const now = this.ctx.currentTime + offset;
                    const osc = this.ctx.createOscillator();
                    const gain = this.ctx.createGain();
                    osc.type = 'sawtooth';
                    osc.frequency.setValueAtTime(190, now);
                    osc.frequency.exponentialRampToValueAtTime(95, now + 0.14);
                    gain.gain.setValueAtTime(0.001, now);
                    gain.gain.linearRampToValueAtTime(0.18, now + 0.02);
                    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.16);
                    osc.connect(gain);
                    gain.connect(this.ctx.destination);
                    osc.start(now);
                    osc.stop(now + 0.18);
                });
            }
            playSketchStroke() {
                this.ensure();
                const buf = this.ctx.createBuffer(1, this.ctx.sampleRate * 0.25, this.ctx.sampleRate);
                const data = buf.getChannelData(0);
                for (let i = 0; i < data.length; i++) {
                    data[i] = (Math.random() * 2 - 1) * Math.sin((i / data.length) * Math.PI);
                }
                const src = this.ctx.createBufferSource();
                src.buffer = buf;
                const filter = this.ctx.createBiquadFilter();
                filter.type = 'bandpass';
                filter.frequency.value = 1800;
                const gain = this.ctx.createGain();
                gain.gain.value = 0.09;
                src.connect(filter); filter.connect(gain); gain.connect(this.ctx.destination);
                src.start();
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
        // 2. HUD DE INTERAÇÃO, BALÃO DE DIÁLOGO E CANVAS DE DESENHO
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
        bioStatusBadge.innerHTML = '🌿 Humor: Normal | 🎨 Croquis: 0/2';
        document.body.appendChild(bioStatusBadge);

        // Balão de diálogo cinematográfico para cutscene com o gato / cão
        const speechBubble = document.createElement('div');
        speechBubble.style.cssText = `
            position: fixed; top: 24%; left: 50%; transform: translateX(-50%);
            background: rgba(15, 23, 42, 0.94); color: #fdf2f8;
            border: 2px solid #f472b6; border-radius: 18px;
            padding: 12px 22px; font-family: sans-serif; font-size: 15px;
            font-weight: 700; display: none; z-index: 10001;
            box-shadow: 0 10px 30px rgba(0,0,0,0.55); text-align: center;
            pointer-events: none;
        `;
        document.body.appendChild(speechBubble);

        // Overlay Canvas 2D estilo Assassin's Creed Shadows para Quest de Desenho
        const sketchOverlay = document.createElement('div');
        sketchOverlay.style.cssText = `
            position: fixed; inset: 0; display: none; align-items: center;
            justify-content: flex-end; padding-right: 6vw;
            background: radial-gradient(circle at 35% 50%, rgba(15,23,42,0.12), rgba(15,23,42,0.68));
            z-index: 10002; pointer-events: none;
        `;
        const sketchCard = document.createElement('div');
        sketchCard.style.cssText = `
            background: #f5ebd6; border: 4px solid #78350f; border-radius: 14px;
            padding: 14px 18px; box-shadow: 0 18px 45px rgba(0,0,0,0.65);
            width: min(360px, 84vw); color: #292524; font-family: Georgia, serif;
        `;
        const sketchTitle = document.createElement('div');
        sketchTitle.style.cssText = 'font-size: 15px; font-weight: bold; margin-bottom: 8px; color: #451a03; border-bottom: 1px solid #d6c39c; padding-bottom: 4px;';
        const sketchCanvas = document.createElement('canvas');
        sketchCanvas.width = 320;
        sketchCanvas.height = 210;
        sketchCanvas.style.cssText = 'width: 100%; height: auto; background: #fbf5e6; border: 1px dashed #a89674; border-radius: 8px;';
        const sketchSub = document.createElement('div');
        sketchSub.style.cssText = 'font-size: 12px; margin-top: 8px; font-style: italic; color: #57534e;';
        sketchCard.append(sketchTitle, sketchCanvas, sketchSub);
        sketchOverlay.appendChild(sketchCard);
        document.body.appendChild(sketchOverlay);

        let moodText = 'Normal';
        let bottleWater = 50;
        let completedSketches = new Set();

        function updateStatusBadge(toastMsg = null) {
            bioStatusBadge.innerHTML = `🌿 Humor: <strong>${moodText}</strong> | 🎨 Croquis: <strong>${completedSketches.size}/2</strong>`;
            if (toastMsg) {
                bioPrompt.textContent = toastMsg;
                bioPrompt.style.display = 'block';
                clearTimeout(bioPrompt._lock);
                bioPrompt._lock = setTimeout(() => { bioPrompt._lock = null; }, 2400);
            }
        }

        function grantBioPoints(pts, reason) {
            if (window.CAMPUS && typeof window.CAMPUS.addBiophilia === 'function') {
                window.CAMPUS.addBiophilia(pts, reason);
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

        // Caderno de croquis na mão do personagem durante a cutscene de desenho
        const sketchBookMesh = new THREE.Mesh(
            new THREE.BoxGeometry(0.38, 0.04, 0.28),
            new THREE.MeshStandardMaterial({ color: 0x92400e, roughness: 0.7 })
        );
        sketchBookMesh.position.set(0, 0.78, 0.36);
        sketchBookMesh.rotation.x = 0.35;
        sketchBookMesh.visible = false;
        playerRoot.add(sketchBookMesh);

        // ==========================================
        // 3. GATOS PELO CAMPUS + CUTSCENE AGACHADO CONVERSANDO
        // ==========================================
        const cats = [];
        const catConfigs = [
            { x: 13.5, z: 29.5, color: 0xf97316, name: 'Paçoca', line: '🐱 Paçoca: "Miau! Você trouxe carinho? Continue cuidando do bosque do CT!"' },
            { x: 61.5, z: 29.0, color: 0x1e293b, name: 'Fumaça', line: '🐈‍⬛ Fumaça: "Prrr... Dica: o cachorro dos fundos do Lab está morrendo de fome pelo almoço do RU!"' },
            { x: 21.0, z: 58.0, color: 0xf8fafc, name: 'Floco',  line: '🤍 Floco: "Miau~ Depois do futebol, relaxar na grama recupera as energias!"' }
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
                head,
                tail,
                name: cfg.name,
                line: cfg.line,
                home: new THREE.Vector3(cfg.x, FLOOR_Y, cfg.z),
                angle: idx * 2.1,
                rubTimer: 0
            };
            cats.push(catObj);

            const interagirGato = () => {
                catObj.rubTimer = 3.2;
                moodText = 'Biofilia / Relaxado 🐱';
                bioAudio.playPurr();
                spawnParticles(cat.position, 0xf472b6, 16, 1.5);
                grantBioPoints(10, `Carinho em ${cfg.name}`);
                startCutscene('pet_cat', 3.2, cat.position, { catObj });
                updateStatusBadge(`🐱 Conversando com ${cfg.name}...`);
            };

            bioInteractables.push({
                type: 'cat',
                getPos: () => cat.position,
                radius: 2.3,
                label: `[E] Abaixar e falar com ${cfg.name} 🐱`,
                action: interagirGato
            });
        });

        // ==========================================
        // 4. CACHORRO GUARDA NA PORTA DOS FUNDOS DO LAB + QUEST DO ALMOÇO
        // ==========================================
        // Posicionado cobrindo a porta dos fundos do Bloco 734 / Lab de Asfalto (X = 56.5, Z = 48.0)
        const DOG_GUARD_X = 56.5;
        const DOG_GUARD_Z = 48.0;

        const guardDog = new THREE.Group();
        const dogFur = new THREE.MeshStandardMaterial({ color: 0x92400e, roughness: 0.75 });
        const dogBelly = new THREE.MeshStandardMaterial({ color: 0xd97706, roughness: 0.8 });
        const collarMat = new THREE.MeshStandardMaterial({ color: 0xdc2626 });

        const dogBody = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.38, 0.78), dogFur);
        dogBody.position.y = 0.44;
        dogBody.castShadow = true;

        const dogChest = new THREE.Mesh(new THREE.BoxGeometry(0.44, 0.36, 0.32), dogBelly);
        dogChest.position.set(0, 0.46, 0.24);

        const dogCollar = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.18, 0.10, 12), collarMat);
        dogCollar.rotation.x = Math.PI / 2;
        dogCollar.position.set(0, 0.58, 0.38);

        const dogHead = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.30, 0.34), dogFur);
        dogHead.position.set(0, 0.68, 0.50);
        dogHead.castShadow = true;

        const dogSnout = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.14, 0.20), dogBelly);
        dogSnout.position.set(0, 0.62, 0.72);

        const dogTail = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.05, 0.42), dogFur);
        dogTail.position.set(0, 0.58, -0.45);
        dogTail.rotation.x = -0.5;

        const dogLegs = [];
        [[-0.14, 0.26], [0.14, 0.26], [-0.14, -0.26], [0.14, -0.26]].forEach(([lx, lz]) => {
            const leg = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.34, 0.11), dogFur);
            leg.position.set(lx, 0.17, lz);
            guardDog.add(leg);
            dogLegs.push(leg);
        });

        guardDog.add(dogBody, dogChest, dogCollar, dogHead, dogSnout, dogTail);
        guardDog.position.set(DOG_GUARD_X, FLOOR_Y, DOG_GUARD_Z);
        scene.add(guardDog);

        // Bandeja de almoço no chão quando entregue ao cachorro
        const dogBowl = new THREE.Group();
        const bowlTray = new THREE.Mesh(
            new THREE.BoxGeometry(0.55, 0.04, 0.38),
            new THREE.MeshStandardMaterial({ color: 0xef4444 })
        );
        const bowlFood = new THREE.Mesh(
            new THREE.CylinderGeometry(0.15, 0.13, 0.06, 14),
            new THREE.MeshStandardMaterial({ color: 0xfacc15 })
        );
        bowlFood.position.y = 0.04;
        dogBowl.add(bowlTray, bowlFood);
        dogBowl.position.set(DOG_GUARD_X + 0.85, FLOOR_Y + 0.02, DOG_GUARD_Z + 0.35);
        dogBowl.visible = false;
        scene.add(dogBowl);

        const dogState = {
            status: 'guarding', // 'guarding' | 'lunging' | 'eating'
            barkCooldown: 0,
            lungeTimer: 0
        };

        function alimentarCachorroGuarda() {
            if (dogState.status === 'eating') {
                updateStatusBadge('🐕 O cão está comendo feliz! A porta dos fundos do Lab está livre.');
                return;
            }
            const temComida = Boolean(window.CAMPUS?.contexto?.comComida);
            if (!temComida) {
                bioAudio.playBark();
                dogState.status = 'lunging';
                dogState.lungeTimer = 0.9;
                speechBubble.innerHTML = '🐕 <em>Grrrr! Au! Au!</em><br><span style="font-size:12px;color:#fde047;">Ele parece estar com muita fome... Pegue um almoço no Refeitório (RU)!</span>';
                speechBubble.style.display = 'block';
                clearTimeout(speechBubble._t);
                speechBubble._t = setTimeout(() => { speechBubble.style.display = 'none'; }, 3000);
                return;
            }

            // Consome a comida do Refeitório e libera a passagem
            if (typeof window.CAMPUS.consumirComidaParaCachorro === 'function') {
                window.CAMPUS.consumirComidaParaCachorro();
            } else if (window.CAMPUS.contexto) {
                window.CAMPUS.contexto.comComida = false;
            }

            dogState.status = 'eating';
            dogBowl.visible = true;
            // Desloca o cão para o lado comendo a bandeja, liberando a porta dos fundos
            guardDog.position.set(DOG_GUARD_X + 1.35, FLOOR_Y, DOG_GUARD_Z + 0.35);
            guardDog.lookAt(dogBowl.position.x, FLOOR_Y, dogBowl.position.z);

            moodText = 'Amigo dos Animais 🐕';
            spawnParticles(guardDog.position, 0xfacc15, 22, 2.0);
            grantBioPoints(35, 'Alimentou o cão guarda do Laboratório!');
            startCutscene('feed_dog', 2.4, guardDog.position);
            updateStatusBadge('🍖 Você deu o almoço ao cão! Ele sentou para comer e liberou o Lab.');
        }

        bioInteractables.push({
            type: 'dog',
            getPos: () => guardDog.position,
            radius: 2.8,
            label: '[E] Dar almoço do RU ao cão guarda 🍖',
            action: alimentarCachorroGuarda
        });

        // ==========================================
        // 5. QUEST DE DESENHO (ESTILO ASSASSIN'S CREED SHADOWS)
        // ==========================================
        const sketchSpots = [
            {
                id: 'sketch_fachada',
                x: 22.5,
                z: 22.0,
                title: 'Croqui I — Fachada Curva do Bloco 734',
                subtitle: 'Observando a geometria modernista do Centro de Tecnologia...',
                drawFn: (ctx, t) => {
                    ctx.clearRect(0, 0, 320, 210);
                    ctx.strokeStyle = '#292524';
                    ctx.lineWidth = 1.8;
                    // Linha do horizonte e calçada
                    ctx.beginPath();
                    ctx.moveTo(15, 175);
                    ctx.lineTo(305 * Math.min(1, t * 2.5), 175);
                    ctx.stroke();

                    // Arco da fachada curva do Bloco 734
                    if (t > 0.15) {
                        const p = Math.min(1, (t - 0.15) / 0.45);
                        ctx.beginPath();
                        ctx.arc(160, 230, 145, Math.PI * 1.25, Math.PI * (1.25 + 0.5 * p));
                        ctx.stroke();
                        ctx.beginPath();
                        ctx.arc(160, 230, 105, Math.PI * 1.25, Math.PI * (1.25 + 0.5 * p));
                        ctx.stroke();
                    }

                    // Pilares e brises verticais
                    if (t > 0.5) {
                        const cols = Math.floor(((t - 0.5) / 0.4) * 9);
                        for (let i = 0; i <= Math.min(8, cols); i++) {
                            const ang = Math.PI * (1.28 + i * 0.055);
                            const x1 = 160 + Math.cos(ang) * 105;
                            const y1 = 230 + Math.sin(ang) * 105;
                            const x2 = 160 + Math.cos(ang) * 145;
                            const y2 = 230 + Math.sin(ang) * 145;
                            ctx.beginPath();
                            ctx.moveTo(x1, y1);
                            ctx.lineTo(x2, y2);
                            ctx.stroke();
                        }
                    }

                    // Copa de árvore lateral
                    if (t > 0.8) {
                        ctx.strokeStyle = '#15803d';
                        ctx.beginPath();
                        ctx.arc(48, 130, 24 * Math.min(1, (t - 0.8) * 5), 0, Math.PI * 2);
                        ctx.stroke();
                    }
                }
            },
            {
                id: 'sketch_fonte',
                x: 16.5,
                z: 47.5,
                title: 'Croqui II — Espelho d\'Água & Vitórias-Régias',
                subtitle: 'Registrando o fluxo da fonte e a natureza do jardim oeste...',
                drawFn: (ctx, t) => {
                    ctx.clearRect(0, 0, 320, 210);
                    ctx.strokeStyle = '#1e3a8a';
                    ctx.lineWidth = 1.8;

                    // Elipse da fonte
                    ctx.beginPath();
                    ctx.ellipse(160, 145, 110, 36, 0, 0, Math.PI * 2 * Math.min(1, t * 2));
                    ctx.stroke();

                    // Jatos d'água em arco
                    if (t > 0.3) {
                        const p = Math.min(1, (t - 0.3) / 0.45);
                        [-55, -20, 20, 55].forEach((ox) => {
                            ctx.beginPath();
                            ctx.moveTo(160 + ox, 142);
                            ctx.quadraticCurveTo(160 + ox * 0.6, 142 - 75 * p, 160 + ox * 0.2, 142 - 25 * p);
                            ctx.stroke();
                        });
                    }

                    // Vitórias-régias e sapo estilizado
                    if (t > 0.65) {
                        ctx.strokeStyle = '#15803d';
                        ctx.beginPath();
                        ctx.ellipse(125, 148, 22, 8, 0, 0, Math.PI * 2);
                        ctx.stroke();
                        ctx.beginPath();
                        ctx.ellipse(198, 142, 20, 7, 0, 0, Math.PI * 2);
                        ctx.stroke();
                    }
                }
            }
        ];

        const sketchRings = [];
        sketchSpots.forEach((spot) => {
            const ring = new THREE.Mesh(
                new THREE.RingGeometry(0.75, 1.05, 32),
                new THREE.MeshBasicMaterial({ color: 0xfacc15, side: THREE.DoubleSide, transparent: true, opacity: 0.85 })
            );
            ring.rotation.x = -Math.PI / 2;
            ring.position.set(spot.x, FLOOR_Y + 0.03, spot.z);
            scene.add(ring);
            sketchRings.push(ring);

            const iniciarDesenho = () => {
                bioAudio.playSketchStroke();
                moodText = 'Contemplativo 🎨';
                sketchTitle.textContent = spot.title;
                sketchSub.textContent = spot.subtitle;
                sketchOverlay.style.display = 'flex';
                sketchBookMesh.visible = true;

                const isFirstTime = !completedSketches.has(spot.id);
                completedSketches.add(spot.id);
                if (isFirstTime) {
                    grantBioPoints(40, `Quest de Desenho: ${spot.title}`);
                }
                startCutscene('sketch_quest', 4.2, new THREE.Vector3(spot.x, FLOOR_Y, spot.z), { spot });
                updateStatusBadge(isFirstTime
                    ? `🎨 Novo croqui concluído (${completedSketches.size}/2)! +40 Biofilia`
                    : `🎨 Revisitando croqui (${completedSketches.size}/2)`);
            };

            bioInteractables.push({
                type: 'sketch',
                getPos: () => ring.position,
                radius: 2.3,
                label: `[E] Desenhar paisagem (${spot.title}) 🎨`,
                action: iniciarDesenho
            });
        });

        // ==========================================
        // 6. ÁRVORES ABRAÇÁVEIS & GRAMADO DO ANJINHO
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
                type: 'bio_rest',
                getPos: () => tree.position,
                radius: 2.5,
                label: '[E] Abraçar árvore / Tocar folhas',
                action: () => {
                    moodText = 'Biofilia / Conectado 🌳';
                    spawnParticles(tree.position.clone().add(new THREE.Vector3(0, 1.5, 0)), 0x4ade80, 22, 2.2);
                    grantBioPoints(12, 'Conectado com as árvores do campus');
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

        // Zona de Gramado para "Anjinho na Grama"
        const grassPatch = new THREE.Mesh(
            new THREE.CircleGeometry(3.4, 24),
            new THREE.MeshStandardMaterial({ color: 0x4ade80, roughness: 0.95 })
        );
        grassPatch.rotation.x = -Math.PI / 2;
        grassPatch.position.set(14.5, FLOOR_Y + 0.02, 63.0);
        grassPatch.receiveShadow = true;
        scene.add(grassPatch);

        bioInteractables.push({
            type: 'bio_rest',
            getPos: () => grassPatch.position,
            radius: 3.3,
            label: '[E] Deitar e fazer "Anjinho" na grama',
            action: () => {
                moodText = 'Paz Interior 🌿';
                spawnParticles(grassPatch.position, 0x86efac, 24, 1.8);
                grantBioPoints(15, 'Relaxando no gramado');
                startCutscene('grass_angel', 2.8, grassPatch.position);
                updateStatusBadge('🌿 Deitado na grama sob o céu do campus!');
            }
        });

        // ==========================================
        // 7. ESCULTURA PARKOUR & FONTE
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
            type: 'bio_rest',
            getPos: () => new THREE.Vector3(SCULP_X, FLOOR_Y + 0.4, SCULP_Z),
            radius: 4.5,
            label: '[E] Parkour: Pular por dentro dos arcos da escultura',
            action: () => {
                startCutscene('parkour_sculpture', 2.4, new THREE.Vector3(SCULP_X, FLOOR_Y, SCULP_Z));
                updateStatusBadge('🤸 Parkour universitário! Atravessando os vãos!');
            }
        });

        // Fonte com Vitórias-Régias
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

        const interagirFonte = () => {
            const pPos = (pState && pState.pos) ? pState.pos : playerRoot.position;
            bioAudio.playSplash();
            spawnParticles(pPos, 0x38bdf8, 18, 2.0);
            moodText = 'Refrescado 💦';
            grantBioPoints(12, 'Curtindo a fonte d\'água');
            startCutscene('wash_face', 1.6, fountainGroup.position);
            updateStatusBadge('💦 Rosto lavado na fonte! Que refrescante.');
        };

        bioInteractables.push({
            type: 'fountain',
            getPos: () => fountainGroup.position,
            radius: 4.3,
            label: '[E] Molhar o rosto na fonte | [R] Dança das Águas',
            action: interagirFonte
        });

        window.addEventListener('keydown', (e) => {
            const pPos = (pState && pState.pos) ? pState.pos : playerRoot.position;
            if (e.code === 'KeyR' && pPos.distanceTo(fountainGroup.position) < 5.0) {
                fountainDanceActive = !fountainDanceActive;
                waterJets.forEach(j => j.mesh.visible = fountainDanceActive);
                updateStatusBadge(fountainDanceActive ? '⛲ Dança das águas LIGADA!' : '⛲ Dança das águas DESLIGADA.');
            }
        });

        // ==========================================
        // 8. BEBEDOUROS, CAFÉ, IRRIGAÇÃO & AMIGO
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

            const body = new THREE.Mesh(
                new THREE.BoxGeometry(0.58, 1.05, 0.52),
                new THREE.MeshStandardMaterial({ color: 0xcbd5e1, metalness: 0.75, roughness: 0.25 })
            );
            body.position.y = 0.525;
            body.castShadow = true;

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
                type: 'bio_rest',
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
                type: 'bio_rest',
                getPos: () => box.position,
                radius: 2.2,
                label: labelText,
                action: onUse
            });
        }

        createWaterFountain(24.5, 63.0, '[E] Beber água no bebedouro / Encher garrafinha');
        createDispenser(61.0, 43.5, 0xcbd5e1, '[E] Lavar as mãos na pia externa', () => {
            bioAudio.playSplash();
            updateStatusBadge('🧼 Mãos higienizadas!');
        });
        createWaterFountain(62.4, 43.5, '[E] Bebedouro (Beber água e encher garrafa)');
        createDispenser(63.8, 43.5, 0x451a03, '[E] Tomar café na máquina externa', () => {
            moodText = 'Cafeinado ⚡';
            updateStatusBadge('☕ Café expresso tomado! Energia no máximo.');
        });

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
            type: 'bio_rest',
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
        let savedCamState = null;

        function startCutscene(type, duration, targetPos, extra = {}) {
            if (pState) {
                savedCamState = {
                    camDist: pState.camDist,
                    camPitch: pState.camPitch,
                    camYaw: pState.camYaw
                };
                pState.inCutscene = true;
            }
            cutscene = { type, timer: duration, max: duration, target: targetPos.clone(), extra };

            if (type === 'pet_cat' && extra.catObj) {
                speechBubble.innerHTML = extra.catObj.line;
                speechBubble.style.display = 'block';
            }
        }

        function endCutscene(pPos) {
            if (!cutscene) return;
            playerRoot.rotation.x = 0;
            playerRoot.rotation.z = 0;
            playerRoot.scale.set(1, 1, 1);
            sketchBookMesh.visible = false;
            sketchOverlay.style.display = 'none';
            speechBubble.style.display = 'none';

            if (pState) {
                pState.inCutscene = false;
                if (savedCamState) {
                    if (typeof savedCamState.camDist === 'number') pState.camDist = savedCamState.camDist;
                    if (typeof savedCamState.camPitch === 'number') pState.camPitch = savedCamState.camPitch;
                }
            }
            setPlayerCoords(pPos.x, FLOOR_Y, pPos.z);
            cutscene = null;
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

            const pPos = (pState && pState.pos) ? pState.pos : playerRoot.position;

            // Pulso nos círculos de desenho
            sketchRings.forEach((r, idx) => {
                const s = 1.0 + Math.sin(elapsed * 3 + idx) * 0.12;
                r.scale.set(s, s, 1);
            });

            // Partículas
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

            // Animação dos gatos
            cats.forEach(c => {
                c.tail.rotation.z = Math.sin(elapsed * 5 + c.angle) * 0.35;
                if (c.rubTimer > 0) {
                    c.rubTimer -= dt;
                    c.angle += 3.2 * dt;
                    c.mesh.position.x = pPos.x + Math.cos(c.angle) * 0.72;
                    c.mesh.position.z = pPos.z + Math.sin(c.angle) * 0.72;
                    c.mesh.lookAt(pPos.x, FLOOR_Y + 0.25, pPos.z);
                }
            });

            // Lógica do Cachorro Guarda na Porta dos Fundos do Laboratório
            if (dogState.barkCooldown > 0) dogState.barkCooldown -= dt;
            if (dogState.lungeTimer > 0) dogState.lungeTimer -= dt;

            if (dogState.status === 'eating') {
                // Sentado feliz abanando o rabo e comendo
                dogTail.rotation.z = Math.sin(elapsed * 14) * 0.55;
                dogHead.rotation.x = 0.38 + Math.sin(elapsed * 8) * 0.12;
                dogBody.rotation.x = -0.22;
                dogBody.position.y = 0.36;
            } else {
                // Em guarda na porta dos fundos do Lab (X = 56.5, Z = 48.0)
                dogTail.rotation.z = Math.sin(elapsed * 6) * 0.2;
                const distToDog = Math.hypot(pPos.x - DOG_GUARD_X, pPos.z - DOG_GUARD_Z);
                guardDog.lookAt(pPos.x, FLOOR_Y, pPos.z);

                if (distToDog < 3.6 && !cutscene) {
                    const temComida = Boolean(window.CAMPUS?.contexto?.comComida);
                    if (!temComida) {
                        // Avança e bloqueia passagem se o jogador não tiver almoço do RU
                        if (dogState.barkCooldown <= 0) {
                            bioAudio.playBark();
                            dogState.barkCooldown = 2.6;
                            updateStatusBadge('🐕 Cão guarda avançando! Pegue almoço no RU para acalmá-lo.');
                        }
                        if (distToDog < 1.85) {
                            const pushDir = new THREE.Vector3(pPos.x - DOG_GUARD_X, 0, pPos.z - DOG_GUARD_Z);
                            if (pushDir.length() < 0.01) pushDir.set(0, 0, -1);
                            pushDir.normalize();
                            setPlayerCoords(
                                DOG_GUARD_X + pushDir.x * 1.95,
                                pPos.y,
                                DOG_GUARD_Z + pushDir.z * 1.95
                            );
                        }
                    }
                }
            }

            // Fonte e Sapo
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

            // ==========================================
            // EXECUÇÃO DAS CUTSCENES
            // ==========================================
            if (cutscene) {
                cutscene.timer -= dt;
                const progress = Math.min(1, 1 - (cutscene.timer / cutscene.max));

                if (cutscene.type === 'pet_cat') {
                    // Personagem vira para o gato, agacha suavemente e aproxima a câmera
                    const ang = Math.atan2(cutscene.target.x - pPos.x, cutscene.target.z - pPos.z);
                    if (pState) {
                        pState.yaw = ang;
                        if (typeof pState.camDist === 'number') {
                            pState.camDist += (2.5 - pState.camDist) * 0.12;
                        }
                        if (typeof pState.camPitch === 'number') {
                            pState.camPitch += (0.28 - pState.camPitch) * 0.12;
                        }
                    }
                    playerRoot.rotation.y = ang;
                    // Interpolação de agachamento (joelhos dobrados + inclinação do tronco)
                    const crouchEase = Math.sin(progress * Math.PI);
                    playerRoot.scale.set(1, 1 - crouchEase * 0.28, 1);
                    playerRoot.rotation.x = crouchEase * 0.35;
                    setPlayerCoords(pPos.x, FLOOR_Y - crouchEase * 0.22, pPos.z);

                } else if (cutscene.type === 'sketch_quest') {
                    // Cutscene estilo Assassin's Creed Shadows: ajoelha com caderno + pan de câmera + desenho 2D
                    const targetLookX = cutscene.extra.spot.id === 'sketch_fachada' ? 37.0 : 11.5;
                    const targetLookZ = cutscene.extra.spot.id === 'sketch_fachada' ? 42.0 : 47.5;
                    const ang = Math.atan2(targetLookX - pPos.x, targetLookZ - pPos.z);
                    if (pState) {
                        pState.yaw = ang;
                        if (typeof pState.camYaw === 'number') {
                            pState.camYaw += 0.28 * dt; // Pan orbital lento
                        }
                        if (typeof pState.camDist === 'number') {
                            pState.camDist += (3.4 - pState.camDist) * 0.08;
                        }
                    }
                    playerRoot.rotation.y = ang;
                    playerRoot.scale.set(1, 0.74, 1);
                    playerRoot.rotation.x = 0.22;
                    setPlayerCoords(cutscene.target.x, FLOOR_Y - 0.18, cutscene.target.z);

                    const ctx2d = sketchCanvas.getContext('2d');
                    if (ctx2d && cutscene.extra.spot) {
                        cutscene.extra.spot.drawFn(ctx2d, progress);
                    }

                } else if (cutscene.type === 'feed_dog') {
                    const ang = Math.atan2(cutscene.target.x - pPos.x, cutscene.target.z - pPos.z);
                    if (pState) pState.yaw = ang;
                    const crouch = Math.sin(progress * Math.PI);
                    playerRoot.rotation.x = crouch * 0.42;
                    setPlayerCoords(pPos.x, FLOOR_Y - crouch * 0.2, pPos.z);

                } else if (cutscene.type === 'grass_angel') {
                    playerRoot.rotation.x = -Math.PI / 2;
                    setPlayerCoords(grassPatch.position.x, FLOOR_Y + 0.35, grassPatch.position.z);
                    playerRoot.rotation.z = Math.sin(elapsed * 12) * 0.22;

                } else if (cutscene.type === 'parkour_sculpture') {
                    const curZ = (SCULP_Z - 3.4) + progress * 6.8;
                    const curY = FLOOR_Y + Math.abs(Math.sin(progress * Math.PI * 3)) * 1.05;
                    setPlayerCoords(SCULP_X, curY, curZ);
                    if (pState) pState.yaw = 0;

                } else if (cutscene.type === 'drink_water') {
                    const ang = Math.atan2(cutscene.target.x - pPos.x, cutscene.target.z - pPos.z);
                    if (pState) pState.yaw = ang;
                    playerRoot.rotation.x = 0.35;

                } else if (cutscene.type === 'wash_face') {
                    setPlayerCoords(pPos.x, FLOOR_Y - 0.25, pPos.z);

                } else if (cutscene.type === 'hug_friend' || cutscene.type === 'hug_tree') {
                    const ang = Math.atan2(cutscene.target.x - pPos.x, cutscene.target.z - pPos.z);
                    if (pState) pState.yaw = ang;
                }

                if (cutscene.timer <= 0) {
                    endCutscene(pPos);
                }
            }

            // Detecta item de biofilia mais próximo
            activeBioItem = null;
            let bestDist = Infinity;
            for (const item of bioInteractables) {
                const d = pPos.distanceTo(item.getPos());
                if (d < item.radius && d < bestDist) {
                    bestDist = d;
                    activeBioItem = item;
                }
            }

            // Sincroniza todas as zonas de biofilia com o botão contextual unificado (PC + Mobile)
            if (window.CAMPUS && window.CAMPUS.contexto) {
                const ctx = window.CAMPUS.contexto;
                ctx.pertoGato = Boolean(activeBioItem && activeBioItem.type === 'cat');
                ctx.pertoFonte = Boolean(activeBioItem && activeBioItem.type === 'fountain');
                ctx.pertoZonaDescanso = Boolean(activeBioItem && activeBioItem.type === 'bio_rest');
                ctx.pertoCachorroGuarda = Boolean(activeBioItem && activeBioItem.type === 'dog');
                ctx.pertoPontoDesenho = Boolean(activeBioItem && activeBioItem.type === 'sketch');

                if (ctx.pertoGato && activeBioItem) ctx.onInteragirGato = activeBioItem.action;
                if (ctx.pertoFonte && activeBioItem) ctx.onInteragirFonte = activeBioItem.action;
                if (ctx.pertoZonaDescanso && activeBioItem) ctx.onDeitarBiofilia = activeBioItem.action;
                if (ctx.pertoCachorroGuarda && activeBioItem) ctx.onAlimentarCachorro = activeBioItem.action;
                if (ctx.pertoPontoDesenho && activeBioItem) ctx.onDesenharQuest = activeBioItem.action;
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
