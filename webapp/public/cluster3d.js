/* Interactive 3D Cluster Constellation (Three.js with smooth Canvas 2D fallback) */
(function () {
  const CLUSTER_COLORS = [
    '#4f46e5', // 1 Indigo
    '#0ea5e9', // 2 Sky
    '#14b8a6', // 3 Teal
    '#10b981', // 4 Emerald
    '#f59e0b', // 5 Amber
    '#f97316', // 6 Orange
    '#ec4899', // 7 Pink
    '#8b5cf6', // 8 Violet
    '#06b6d4', // 9 Cyan
    '#64748b', // 10 Slate
  ];

  function getClusterColor(clusterId) {
    return CLUSTER_COLORS[(Math.max(1, clusterId) - 1) % CLUSTER_COLORS.length];
  }

  function seededRandom(seed) {
    let x = Math.sin(seed * 127.1 + 311.7) * 43758.5453;
    return x - Math.floor(x);
  }

  function computeLayout(meta) {
    const clusters = meta.clusters || [];
    const symbols = meta.symbols || [];
    const k = Math.max(1, clusters.length);

    // Fibonacci sphere positions for cluster centers
    const centers = new Map();
    const goldenAngle = Math.PI * (3 - Math.sqrt(5));
    clusters.forEach((cl, i) => {
      const y = k === 1 ? 0 : 1 - (i / (k - 1)) * 2;
      const radiusAtY = Math.sqrt(Math.max(0, 1 - y * y));
      const theta = goldenAngle * i;
      const shellR = 3.15;
      centers.set(cl.clusterId, {
        x: Math.cos(theta) * radiusAtY * shellR,
        y: y * shellR * 0.85,
        z: Math.sin(theta) * radiusAtY * shellR,
      });
    });

    const nodes = symbols.map((sym, idx) => {
      const center = centers.get(sym.clusterId) || { x: 0, y: 0, z: 0 };
      if (sym.isMedoid) {
        return {
          ...sym,
          x: center.x,
          y: center.y,
          z: center.z,
          color: getClusterColor(sym.clusterId),
          radius: 0.24,
        };
      }
      const r1 = seededRandom(idx + 1);
      const r2 = seededRandom(idx + 101);
      const r3 = seededRandom(idx + 201);
      const phi = r1 * Math.PI * 2;
      const costheta = r2 * 2 - 1;
      const sintheta = Math.sqrt(Math.max(0, 1 - costheta * costheta));
      const spread = 0.55 + r3 * 0.65;
      return {
        ...sym,
        x: center.x + sintheta * Math.cos(phi) * spread,
        y: center.y + costheta * spread,
        z: center.z + sintheta * Math.sin(phi) * spread,
        color: getClusterColor(sym.clusterId),
        radius: 0.115,
      };
    });

    return { nodes, centers };
  }

  class ClusterStage3D {
    constructor(hostEl, tooltipEl) {
      this.hostEl = hostEl;
      this.tooltipEl = tooltipEl;
      this.nodes = [];
      this.mode = 'all'; // 'all' | 'focus'
      this.highlight = {
        primary: new Set(),
        safe: new Set(),
        dangerEdges: [],
        safeEdges: [],
        simEdges: [],
      };
      this.rotX = 0.22;
      this.rotY = 0.35;
      this.zoom = 9.2;
      this.isDragging = false;
      this.lastPointer = { x: 0, y: 0 };
      this.rafId = null;
      this.useWebGL = false;
      this.disposables = [];

      this._initRenderer();
      this._bindInteractions();
      this._startLoop();
    }

    _initRenderer() {
      if (window.THREE) {
        try {
          const w = Math.max(200, this.hostEl.clientWidth);
          const h = Math.max(200, this.hostEl.clientHeight);
          this.scene = new THREE.Scene();
          this.camera = new THREE.PerspectiveCamera(42, w / h, 0.1, 100);
          this.camera.position.z = this.zoom;

          this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
          this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
          this.renderer.setSize(w, h);
          this.hostEl.appendChild(this.renderer.domElement);

          // Bright soft lights for modern look
          const ambient = new THREE.AmbientLight(0xffffff, 0.88);
          this.scene.add(ambient);
          const key = new THREE.DirectionalLight(0xffffff, 0.72);
          key.position.set(6, 8, 9);
          this.scene.add(key);
          const rim = new THREE.DirectionalLight(0xbae6fd, 0.45);
          rim.position.set(-7, -4, -6);
          this.scene.add(rim);

          this.rootGroup = new THREE.Group();
          this.scene.add(this.rootGroup);
          this.linesGroup = new THREE.Group();
          this.rootGroup.add(this.linesGroup);
          this.nodesGroup = new THREE.Group();
          this.rootGroup.add(this.nodesGroup);
          this.haloGroup = new THREE.Group();
          this.rootGroup.add(this.haloGroup);

          this.raycaster = new THREE.Raycaster();
          this.pointerNDC = new THREE.Vector2(-10, -10);
          this.useWebGL = true;
          this.meshes = [];
          this.nodeMap = new Map();
        } catch (err) {
          this.useWebGL = false;
        }
      }

      if (!this.useWebGL) {
        this.canvas2d = document.createElement('canvas');
        this.ctx2d = this.canvas2d.getContext('2d');
        this.hostEl.appendChild(this.canvas2d);
        this.projected2d = [];
        this._resize();
      }

      this.resizeObserver = new ResizeObserver(() => this._resize());
      this.resizeObserver.observe(this.hostEl);
    }

    _resize() {
      const w = Math.max(200, this.hostEl.clientWidth);
      const h = Math.max(200, this.hostEl.clientHeight);
      if (this.useWebGL && this.renderer && this.camera) {
        this.camera.aspect = w / h;
        this.camera.updateProjectionMatrix();
        this.renderer.setSize(w, h);
      } else if (this.canvas2d) {
        const dpr = Math.min(window.devicePixelRatio || 1, 2);
        this.canvas2d.width = w * dpr;
        this.canvas2d.height = h * dpr;
        this.canvas2d.style.width = `${w}px`;
        this.canvas2d.style.height = `${h}px`;
      }
    }

    setData(meta) {
      const { nodes } = computeLayout(meta);
      this.nodes = nodes;
      this.clearHighlight();
      if (this.useWebGL) {
        this._rebuildThreeNodes();
      }
    }

    setMode(mode) {
      this.mode = mode === 'focus' ? 'focus' : 'all';
      if (this.useWebGL) {
        this._applyHighlightThree();
      }
    }

    clearHighlight() {
      this.highlight = {
        primary: new Set(),
        safe: new Set(),
        dangerEdges: [],
        safeEdges: [],
        simEdges: [],
      };
      if (this.useWebGL) {
        this._applyHighlightThree();
      }
    }

    setHighlight(spec) {
      this.highlight = {
        primary: new Set((spec.primary || []).map((s) => s.toUpperCase())),
        safe: new Set((spec.safe || []).map((s) => s.toUpperCase())),
        dangerEdges: spec.dangerEdges || [],
        safeEdges: spec.safeEdges || [],
        simEdges: spec.simEdges || [],
      };
      if (this.useWebGL) {
        this._applyHighlightThree();
      }
    }

    _clearGroup(group) {
      while (group.children.length > 0) {
        const obj = group.children.pop();
        if (obj.geometry) obj.geometry.dispose();
        if (obj.material) {
          if (Array.isArray(obj.material)) obj.material.forEach((m) => m.dispose());
          else obj.material.dispose();
        }
      }
    }

    _rebuildThreeNodes() {
      this._clearGroup(this.nodesGroup);
      this._clearGroup(this.haloGroup);
      this._clearGroup(this.linesGroup);
      this.meshes = [];
      this.nodeMap.clear();

      // Subtle wireframe orbit sphere for spatial depth
      const ringGeo = new THREE.SphereGeometry(3.55, 24, 16);
      const ringMat = new THREE.MeshBasicMaterial({
        color: 0x94a3b8,
        wireframe: true,
        transparent: true,
        opacity: 0.06,
      });
      this.haloGroup.add(new THREE.Mesh(ringGeo, ringMat));

      const sphereSmall = new THREE.SphereGeometry(1, 18, 18);
      this.nodes.forEach((n) => {
        const mat = new THREE.MeshStandardMaterial({
          color: new THREE.Color(n.color),
          roughness: n.isMedoid ? 0.2 : 0.35,
          metalness: 0.1,
          transparent: true,
          opacity: n.isMedoid ? 0.96 : 0.82,
        });
        const mesh = new THREE.Mesh(sphereSmall, mat);
        mesh.position.set(n.x, n.y, n.z);
        mesh.scale.setScalar(n.radius);
        mesh.userData = n;
        this.nodesGroup.add(mesh);
        this.meshes.push(mesh);
        this.nodeMap.set(n.symbol.toUpperCase(), mesh);

        if (n.isMedoid) {
          const halo = new THREE.Mesh(
            new THREE.SphereGeometry(n.radius * 1.48, 16, 16),
            new THREE.MeshBasicMaterial({
              color: new THREE.Color(n.color),
              transparent: true,
              opacity: 0.14,
            }),
          );
          halo.position.set(n.x, n.y, n.z);
          this.haloGroup.add(halo);
        }
      });

      this._applyHighlightThree();
    }

    _drawEdgeThree(symA, symB, colorHex, opacity) {
      const mA = this.nodeMap.get(String(symA).toUpperCase());
      const mB = this.nodeMap.get(String(symB).toUpperCase());
      if (!mA || !mB) return;
      const geo = new THREE.BufferGeometry().setFromPoints([
        mA.position.clone(),
        mB.position.clone(),
      ]);
      const mat = new THREE.LineBasicMaterial({
        color: colorHex,
        transparent: true,
        opacity,
      });
      this.linesGroup.add(new THREE.Line(geo, mat));
    }

    _applyHighlightThree() {
      this._clearGroup(this.linesGroup);

      // Soft intra-cluster links from members to their medoid
      const medoidByCluster = new Map();
      this.nodes.forEach((n) => {
        if (n.isMedoid) medoidByCluster.set(n.clusterId, n.symbol);
      });

      const hasHighlight =
        this.highlight.primary.size > 0 || this.highlight.safe.size > 0;

      this.nodes.forEach((n) => {
        if (!n.isMedoid) {
          const med = medoidByCluster.get(n.clusterId);
          if (med) {
            this._drawEdgeThree(
              n.symbol,
              med,
              new THREE.Color(n.color).getHex(),
              hasHighlight && this.mode === 'focus' ? 0.05 : 0.18,
            );
          }
        }
      });

      // Highlight nodes
      this.meshes.forEach((mesh) => {
        const sym = mesh.userData.symbol.toUpperCase();
        const isPrimary = this.highlight.primary.has(sym);
        const isSafe = this.highlight.safe.has(sym);
        const baseR = mesh.userData.radius;
        if (isPrimary) {
          mesh.scale.setScalar(Math.max(baseR * 1.45, 0.28));
          mesh.material.opacity = 1;
          mesh.material.emissive.setHex(0x312e81);
          mesh.material.emissiveIntensity = 0.25;
        } else if (isSafe) {
          mesh.scale.setScalar(Math.max(baseR * 1.4, 0.27));
          mesh.material.opacity = 1;
          mesh.material.emissive.setHex(0x059669);
          mesh.material.emissiveIntensity = 0.35;
        } else if (hasHighlight && this.mode === 'focus') {
          mesh.scale.setScalar(baseR * 0.72);
          mesh.material.opacity = 0.18;
          mesh.material.emissive.setHex(0x000000);
        } else {
          mesh.scale.setScalar(baseR);
          mesh.material.opacity = hasHighlight ? 0.45 : mesh.userData.isMedoid ? 0.96 : 0.82;
          mesh.material.emissive.setHex(0x000000);
        }
      });

      // Semantic edges from chat analysis
      this.highlight.dangerEdges.forEach(([a, b]) => this._drawEdgeThree(a, b, 0xef4444, 0.95));
      this.highlight.safeEdges.forEach(([a, b]) => this._drawEdgeThree(a, b, 0x10b981, 0.85));
      this.highlight.simEdges.forEach(([a, b]) => this._drawEdgeThree(a, b, 0x4f46e5, 0.85));
    }

    _bindInteractions() {
      const el = this.hostEl;

      const onDown = (e) => {
        this.isDragging = true;
        const p = e.touches ? e.touches[0] : e;
        this.lastPointer = { x: p.clientX, y: p.clientY };
      };

      const onMove = (e) => {
        const p = e.touches ? e.touches[0] : e;
        const rect = el.getBoundingClientRect();
        if (this.isDragging) {
          const dx = p.clientX - this.lastPointer.x;
          const dy = p.clientY - this.lastPointer.y;
          this.rotY += dx * 0.007;
          this.rotX = Math.max(-1.2, Math.min(1.2, this.rotX + dy * 0.007));
          this.lastPointer = { x: p.clientX, y: p.clientY };
          this.tooltipEl.classList.add('hidden');
          return;
        }
        // Hover tooltip
        if (this.useWebGL && this.camera && this.meshes) {
          this.pointerNDC.x = ((p.clientX - rect.left) / rect.width) * 2 - 1;
          this.pointerNDC.y = -((p.clientY - rect.top) / rect.height) * 2 + 1;
          this.raycaster.setFromCamera(this.pointerNDC, this.camera);
          const hits = this.raycaster.intersectObjects(this.meshes);
          if (hits.length > 0) {
            const d = hits[0].object.userData;
            this._showTooltip(d, p.clientX - rect.left, p.clientY - rect.top);
          } else {
            this.tooltipEl.classList.add('hidden');
          }
        } else if (this.projected2d) {
          const mx = p.clientX - rect.left;
          const my = p.clientY - rect.top;
          let found = null;
          for (let i = this.projected2d.length - 1; i >= 0; i--) {
            const item = this.projected2d[i];
            const dist = Math.hypot(item.sx - mx, item.sy - my);
            if (dist <= item.sr + 5) {
              found = item;
              break;
            }
          }
          if (found) this._showTooltip(found.node, found.sx, found.sy);
          else this.tooltipEl.classList.add('hidden');
        }
      };

      const onUp = () => {
        this.isDragging = false;
      };

      const onWheel = (e) => {
        e.preventDefault();
        this.zoom = Math.max(5.5, Math.min(13.5, this.zoom + e.deltaY * 0.005));
      };

      const onLeave = () => {
        this.isDragging = false;
        this.tooltipEl.classList.add('hidden');
      };

      el.addEventListener('mousedown', onDown);
      window.addEventListener('mousemove', onMove);
      window.addEventListener('mouseup', onUp);
      el.addEventListener('touchstart', onDown, { passive: true });
      window.addEventListener('touchmove', onMove, { passive: true });
      window.addEventListener('touchend', onUp);
      el.addEventListener('wheel', onWheel, { passive: false });
      el.addEventListener('mouseleave', onLeave);
    }

    _showTooltip(d, x, y) {
      this.tooltipEl.innerHTML = `<strong>${d.symbol}</strong>${d.isMedoid ? ' · Medoid' : ''}<br><span style="opacity:.8">Cụm ${d.clusterId} · ${d.sector}</span>`;
      this.tooltipEl.style.left = `${x}px`;
      this.tooltipEl.style.top = `${y}px`;
      this.tooltipEl.classList.remove('hidden');
    }

    _renderCanvas2D() {
      const ctx = this.ctx2d;
      const w = this.hostEl.clientWidth;
      const h = this.hostEl.clientHeight;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);

      const cosY = Math.cos(this.rotY);
      const sinY = Math.sin(this.rotY);
      const cosX = Math.cos(this.rotX);
      const sinX = Math.sin(this.rotX);
      const fov = Math.min(w, h) * 0.92;
      const hasHighlight =
        this.highlight.primary.size > 0 || this.highlight.safe.size > 0;

      const proj = (n) => {
        const x1 = n.x * cosY - n.z * sinY;
        const z1 = n.x * sinY + n.z * cosY;
        const y2 = n.y * cosX - z1 * sinX;
        const z2 = n.y * sinX + z1 * cosX;
        const scale = fov / (this.zoom + z2);
        return { sx: w / 2 + x1 * scale, sy: h / 2 - y2 * scale, z: z2, sr: n.radius * scale * 0.9 };
      };

      const mapped = this.nodes.map((node) => ({ node, ...proj(node) }));
      const bySym = new Map(mapped.map((m) => [m.node.symbol.toUpperCase(), m]));

      // Draw edges
      const drawEdge = (a, b, stroke, width) => {
        const pA = bySym.get(String(a).toUpperCase());
        const pB = bySym.get(String(b).toUpperCase());
        if (!pA || !pB) return;
        ctx.beginPath();
        ctx.moveTo(pA.sx, pA.sy);
        ctx.lineTo(pB.sx, pB.sy);
        ctx.strokeStyle = stroke;
        ctx.lineWidth = width;
        ctx.stroke();
      };

      this.highlight.dangerEdges.forEach(([a, b]) => drawEdge(a, b, 'rgba(239,68,68,0.9)', 2));
      this.highlight.safeEdges.forEach(([a, b]) => drawEdge(a, b, 'rgba(16,185,129,0.85)', 1.8));
      this.highlight.simEdges.forEach(([a, b]) => drawEdge(a, b, 'rgba(79,70,229,0.85)', 1.8));

      mapped.sort((a, b) => b.z - a.z);
      this.projected2d = mapped;

      mapped.forEach(({ node, sx, sy, sr }) => {
        const sym = node.symbol.toUpperCase();
        const isPrimary = this.highlight.primary.has(sym);
        const isSafe = this.highlight.safe.has(sym);
        const alpha = isPrimary || isSafe ? 1 : hasHighlight && this.mode === 'focus' ? 0.16 : 0.85;
        ctx.globalAlpha = alpha;
        ctx.beginPath();
        ctx.arc(sx, sy, isPrimary || isSafe ? sr * 1.35 : sr, 0, Math.PI * 2);
        ctx.fillStyle = node.color;
        ctx.fill();
      });
      ctx.globalAlpha = 1;
    }

    _startLoop() {
      const tick = () => {
        this.rafId = requestAnimationFrame(tick);
        if (!this.isDragging) {
          this.rotY += 0.0022;
        }
        if (this.useWebGL && this.renderer && this.scene && this.camera) {
          this.rootGroup.rotation.y = this.rotY;
          this.rootGroup.rotation.x = this.rotX;
          this.camera.position.z += (this.zoom - this.camera.position.z) * 0.12;
          this.renderer.render(this.scene, this.camera);
        } else if (this.ctx2d) {
          this._renderCanvas2D();
        }
      };
      tick();
    }
  }

  ClusterStage3D.getClusterColor = getClusterColor;
  window.ClusterStage3D = ClusterStage3D;
})();
