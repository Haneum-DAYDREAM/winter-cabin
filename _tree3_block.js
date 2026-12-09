  /* ---------------------------------------------------- 2 · 3번 트리 (각 100칸) */
  const EXTRA_GROW = 0.96;
  const TREE2_SLOTS = 100;
  const TREE3_SLOTS = 100;
  const TOTAL_SLOTS = SLOT_COUNT + TREE2_SLOTS + TREE3_SLOTS;

  /* 2번·3번 트리는 같은 모양을 위치만 바꿔 세운다 (칸 수·기울기만 다르게) */
  function buildExtraTree(cx, cz, slotCount, spin) {
    const G = EXTRA_GROW;
    const cy = groundHeight(cx, cz);
    const group = new THREE.Group();
    group.position.set(cx, cy, cz);
    scene.add(group);
    const TIERS = [
      { base: 0.30, h: 4.2, r: 5.05 },
      { base: 2.60, h: 3.9, r: 4.60 },
      { base: 4.70, h: 3.6, r: 4.05 },
      { base: 6.60, h: 3.3, r: 3.50 },
      { base: 8.30, h: 3.0, r: 2.95 },
      { base: 9.90, h: 2.7, r: 2.40 },
      { base: 11.30, h: 2.4, r: 1.85 },
      { base: 12.50, h: 2.1, r: 1.30 },
      { base: 13.50, h: 1.9, r: 0.75 },
    ].map((t) => ({ base: t.base * G, h: t.h * G, r: t.r * G }));
    const SKIRT = { base: 0.05 * G, h: 1.5 * G, r: 5.6 * G };
    const radiusAtHeight = (y) => {
      let r = 0;
      const scan = (t) => {
        if (y >= t.base && y <= t.base + t.h) r = Math.max(r, t.r * (1 - (y - t.base) / t.h));
      };
      TIERS.forEach(scan);
      scan(SKIRT);
      return Math.max(0.5, r);
    };
    {
      const trunk = new THREE.Mesh(
        new THREE.CylinderGeometry(0.42, 0.68, 3.0, 10),
        new THREE.MeshStandardMaterial({ color: 0x5a3a22, roughness: 0.95 })
      );
      trunk.position.y = 1.4; trunk.castShadow = true; trunk.receiveShadow = true;
      group.add(trunk);
      const gm = new THREE.MeshStandardMaterial({ color: 0x2c6448, roughness: 0.88, flatShading: true });
      const gmh = new THREE.MeshStandardMaterial({ color: 0x377a56, roughness: 0.86, flatShading: true });
      TIERS.forEach((t, i) => {
        const cone = new THREE.Mesh(
          new THREE.ConeGeometry(t.r, t.h, i < 2 ? 18 : 14),
          i % 2 === 0 ? gm : gmh
        );
        cone.position.y = t.base + t.h / 2;
        cone.rotation.y = i * 0.4 + 0.8;
        cone.castShadow = true; cone.receiveShadow = true;
        group.add(cone);
      });
      const baseSkirt = new THREE.Mesh(new THREE.ConeGeometry(5.6 * G, 1.5 * G, 20), gm);
      baseSkirt.position.y = 0.8 * G; baseSkirt.castShadow = true; baseSkirt.receiveShadow = true;
      group.add(baseSkirt);
      const star = new THREE.Mesh(
        new THREE.OctahedronGeometry(0.72, 0),
        new THREE.MeshStandardMaterial({ color: 0xffe290, emissive: 0xffc64b, emissiveIntensity: 1.55, roughness: 0.2, metalness: 0.6 })
      );
      star.position.y = 15.55 * G; star.rotation.z = Math.PI / 4;
      group.add(star);
      const halo = new THREE.Sprite(new THREE.SpriteMaterial({
        map: glowTex, color: 0xffd782, transparent: true, opacity: 0.85, blending: THREE.AdditiveBlending, depthWrite: false,
      }));
      halo.position.y = 15.55 * G; halo.scale.set(5.2, 5.2, 1);
      group.add(halo);
      // 나선형 전구줄
      const turns = 5.5, bulbCount = 96;
      const bulbGeo = new THREE.SphereGeometry(0.08, 6, 5);
      const palette = [0xfff0c2, 0xffb38a, 0xa8e0ff, 0xffc2d4];
      const bulbMat = new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xffe8b0, emissiveIntensity: 2.35, roughness: 0.22 });
      const bulbInst = new THREE.InstancedMesh(bulbGeo, bulbMat, bulbCount);
      const bd = new THREE.Object3D();
      for (let i = 0; i < bulbCount; i++) {
        const t = i / bulbCount;
        const y = (1.6 + t * 13.0) * G;
        const a = t * turns * Math.PI * 2 + 1.1;
        const r = Math.pow(Math.max(0.04, 1 - y / (16.4 * G)), 0.92) * 5.0 * G * 0.98 + 0.05;
        bd.position.set(Math.cos(a) * r, y, Math.sin(a) * r);
        bd.updateMatrix();
        bulbInst.setMatrixAt(i, bd.matrix);
        bulbInst.setColorAt(i, new THREE.Color(palette[i % palette.length]));
      }
      bulbInst.instanceMatrix.needsUpdate = true;
      if (bulbInst.instanceColor) bulbInst.instanceColor.needsUpdate = true;
      group.add(bulbInst);
      const light = new THREE.PointLight(0xffcb78, 62, 36, 2);
      light.position.set(0, 8.2, 0);
      group.add(light);
      var treeLight = light;
    }
    const slotList = [];
    for (let i = 0; i < slotCount; i++) {
      const t = (i + 0.5) / slotCount;
      const y = (1.75 + Math.pow(t, 1.02) * 11.9) * G;
      const a = i * 2.399963 + spin;
      const r = radiusAtHeight(y) + SLOT_OUT;
      slotList.push(new THREE.Vector3(Math.cos(a) * r, y, Math.sin(a) * r));
    }
    const layer = new THREE.Group();
    group.add(layer);
    return { group, pos: new THREE.Vector3(cx, cy, cz), slots: slotList, layer, radius: 5.6 * G, light: treeLight };
  }

  const tree2Node = buildExtraTree(28, -12, TREE2_SLOTS, 1.4);
  const tree3Node = buildExtraTree(-18, 24, TREE3_SLOTS, 3.1);
  const slots2 = tree2Node.slots, ornamentLayer2 = tree2Node.layer;
  const slots3 = tree3Node.slots, ornamentLayer3 = tree3Node.layer;
  world.tree2Light = tree2Node.light;
  world.tree3Light = tree3Node.light;

  world.tree = {
    group: treeGroup,
    pos: new THREE.Vector3(0, treeY, -4),
    slots,
    layer: ornamentLayer,
    ornaments: [],
    meshes: [],
    radius: 5.6 * TREE_GROW,
  };
  world.tree2 = tree2Node;
  world.tree3 = tree3Node;
  /* 각 트리 칸 범위 — 0-109 1번, 110-209 2번, 210-309 3번, 그 뒤는 왕눈사람 */
  world.slotRange = {
    tree1: [0, SLOT_COUNT],
    tree2: [SLOT_COUNT, TREE2_SLOTS],
    tree3: [SLOT_COUNT + TREE2_SLOTS, TREE3_SLOTS],
  };
