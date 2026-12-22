import * as THREE from "three";
// ../../banner/proto/bannerfall/src/crowd.ts
const STRIDE = 16;
const FADE = .14;
const HIP = .95;
const KINDS = ["soldier", "civilian"];
const COATS = [
	5982778,
	4146768,
	7035464,
	4870976,
	7360575,
	3093564,
	8023386,
	5521996,
	9075299,
	3753023
];
const CLOTH = [
	9139029,
	5919046,
	0x9a8a6c,
	4999765,
	7823434,
	6975324,
	0xa39478
];
const HEAD = `
  attribute vec4 aBone, aSlot, i0, i1, i2, i3; uniform highp sampler2D uPose; uniform vec2 uSize; varying vec3 vCol, vGlow, vAt; varying float vCut;
  vec3 crowdP, crowdN;
  vec3 un(float f) { return vec3(floor(f / 65536.0), mod(floor(f / 256.0), 256.0), mod(f, 256.0)) / 255.0; }
  float h1(float n) { return fract(sin(n * 12.9898) * 43758.5453); }
  vec3 qrot(vec4 q, vec3 p) { return p + 2.0 * cross(q.xyz, cross(q.xyz, p) + q.w * p); }
  void row(float bone, float y, float w, inout vec4 a, inout vec4 b, inout vec4 c) {
    float x = bone * 3.0 + 0.5, v = (y + 0.5) * uSize.y;
    a += w * textureLod(uPose, vec2(x * uSize.x, v), 0.0); b += w * textureLod(uPose, vec2((x + 1.0) * uSize.x, v), 0.0); c += w * textureLod(uPose, vec2((x + 2.0) * uSize.x, v), 0.0); }
  void crowdPose() {
    float kit = floor(aBone.w + 0.5); if (kit > 0.5 && mod(floor(i2.w / exp2(kit)), 2.0) < 0.5) { crowdP = i0.xyz; crowdN = vec3(0.0, 1.0, 0.0); return; }   // not this person's hat or bundle: folded to a point
    vec4 a = vec4(0.0), b = a, c = a; float w = aBone.z / 255.0, k = i2.z;
    row(aBone.x, i2.x, w * k, a, b, c); if (w < 0.996) row(aBone.y, i2.x, (1.0 - w) * k, a, b, c);
    if (k < 0.999) { row(aBone.x, i2.y, w * (1.0 - k), a, b, c); if (w < 0.996) row(aBone.y, i2.y, (1.0 - w) * (1.0 - k), a, b, c); }
    vec4 q = vec4(position, 1.0); crowdP = qrot(i1, vec3(dot(a, q), dot(b, q), dot(c, q)) * i0.w) + i0.xyz; crowdN = qrot(i1, vec3(dot(a.xyz, normal), dot(b.xyz, normal), dot(c.xyz, normal)));
  }`;
const DRESS = `
  { int s = int(aSlot.x + 0.5); vec3 coat = un(i3.x), gear = un(i3.y), fx = un(i3.w); coat *= coat; gear *= gear; float r = i3.z;
    vec3 c = s == 0 ? coat : s == 1 ? gear : s == 2 ? vec3(0.028, 0.022, 0.018) : s == 3 ? mix(vec3(0.46, 0.27, 0.18), vec3(0.10, 0.05, 0.03), h1(r + 3.1) * h1(r + 3.1)) : s == 4 ? mix(coat, gear, 0.55) * 0.8 : s == 5 ? vec3(0.035, 0.026, 0.02) : s == 7 ? mix(vec3(0.02, 0.014, 0.01), vec3(0.16, 0.13, 0.11), pow(h1(r + 7.7), 3.0)) : vec3(0.0);
    vCol = mix(c * (0.88 + 0.24 * h1(r + 1.3)) * aSlot.y / 255.0, vec3(0.45, 0.62, 0.78), fx.b * 0.7); vGlow = (s == 6 ? vec3(9.0, 4.6, 1.5) : vec3(fx.g * 1.5)) ; vCut = fx.r; vAt = position; }`;
var Crowd = class Crowd {
	group = new THREE.Group();
	/** the last update(): bodies in view, per detail level, triangles and draw calls (shadow passes not counted) */
	stats = {
		alive: 0,
		drawn: 0,
		lods: [
			0,
			0,
			0
		],
		tris: 0,
		calls: 0,
		shadows: 0
	};
	/** metres a second each clip covers at time rate 1: advance time by speed / stride and the feet hold the ground */
	stride = {};
	/** body heights in screen pixels above which detail level 0 and 1 are used */
	px = [84, 36];
	/** brightness of the muzzle flash, in the scene's light units */
	glow = { value: 1 };
	max;
	shadowFar;
	budget;
	bias = 1;
	t = 0;
	top = 0;
	free = [];
	alive = 0;
	P;
	Q;
	look;
	row;
	from;
	fade;
	kit;
	size;
	fxv;
	kind;
	clip;
	col;
	infos = [];
	ids = {};
	draws = [];
	casts = [];
	frustum = new THREE.Frustum();
	pv = new THREE.Matrix4();
	ball = new THREE.Sphere();
	screen = new THREE.Vector2();
	c = new THREE.Color();
	static async load(url, opt) {
		const r = await fetch(url);
		if (!r.ok) throw new Error(`crowd: ${url} ${r.status}`);
		return new Crowd(await r.arrayBuffer(), opt);
	}
	constructor(data, opt) {
		const m = this.max = opt.max;
		this.shadowFar = opt.shadows === false ? 0 : opt.shadowFar ?? 120;
		this.budget = opt.budget ?? 9e5;
		this.group.name = "crowd";
		const n = new DataView(data).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(data, 4, n))), o = 4 + n, w = h.bones * 3;
		const pose = new THREE.DataTexture(new Uint16Array(data.slice(o + h.pose, o + h.pose + w * h.rows * 8)), w, h.rows, THREE.RGBAFormat, THREE.HalfFloatType);
		pose.minFilter = pose.magFilter = THREE.LinearFilter;
		pose.generateMipmaps = false;
		pose.needsUpdate = true;
		for (const [k, c] of Object.entries(h.clips)) {
			this.ids[k] = this.infos.length;
			this.infos.push(c);
			this.stride[k] = c.stride;
		}
		const f = (k) => new Float32Array(m * k);
		this.P = f(3);
		this.Q = f(4);
		this.look = f(1);
		this.row = f(1);
		this.from = f(1);
		this.fade = f(1);
		this.kit = f(1);
		this.size = f(1);
		this.fxv = f(1);
		this.col = f(2);
		this.kind = new Uint8Array(m).fill(255);
		this.clip = new Uint8Array(m);
		const u = {
			uPose: { value: pose },
			uSize: { value: new THREE.Vector2(1 / w, 1 / h.rows) },
			uGlow: this.glow
		}, mat = this.material(u), depth = this.depth(u), none = new THREE.MeshBasicMaterial({
			colorWrite: false,
			depthWrite: false
		});
		for (const k of KINDS) {
			const lods = h.folk[k].map((L) => {
				const g = new THREE.BufferGeometry(), at = (T, off, len) => new T(data.slice(o + off, o + off + len * T.BYTES_PER_ELEMENT));
				g.setIndex(new THREE.BufferAttribute(at(Uint16Array, L.F, L.index), 1));
				g.setAttribute("position", new THREE.BufferAttribute(at(Float32Array, L.P, L.verts * 3), 3));
				g.setAttribute("normal", new THREE.BufferAttribute(at(Int8Array, L.N, L.verts * 4), 4, true));
				g.setAttribute("aBone", new THREE.BufferAttribute(at(Uint8Array, L.B, L.verts * 4), 4));
				g.setAttribute("aSlot", new THREE.BufferAttribute(at(Uint8Array, L.S, L.verts * 4), 4));
				return g;
			});
			for (const g of lods) this.draws.push(this.draw(g, mat));
			if (this.shadowFar) this.casts.push(this.draw(lods[2], none, depth));
		}
	}
	draw(src, mat, depth) {
		const geo = new THREE.InstancedBufferGeometry();
		geo.setIndex(src.index);
		for (const [n, a] of Object.entries(src.attributes)) geo.setAttribute(n, a);
		const buf = new THREE.InstancedInterleavedBuffer(new Float32Array(this.max * STRIDE), STRIDE, 1);
		buf.setUsage(THREE.DynamicDrawUsage);
		for (let i = 0; i < 4; i++) geo.setAttribute("i" + i, new THREE.InterleavedBufferAttribute(buf, 4, i * 4));
		geo.instanceCount = 0;
		const mesh = new THREE.Mesh(geo, mat), d = {
			mesh,
			geo,
			buf,
			n: 0,
			tris: src.index.count / 3
		};
		mesh.frustumCulled = false;
		mesh.receiveShadow = !depth;
		mesh.castShadow = !!depth;
		if (depth) {
			mesh.customDepthMaterial = depth;
			mesh.onBeforeShadow = () => {
				geo.instanceCount = d.n;
			};
			mesh.onAfterShadow = () => {
				geo.instanceCount = 0;
			};
		}
		this.group.add(mesh);
		return d;
	}
	material(u) {
		const m = new THREE.MeshStandardMaterial({
			roughness: .9,
			metalness: 0,
			side: THREE.DoubleSide
		});
		m.onBeforeCompile = (sh) => {
			Object.assign(sh.uniforms, u);
			sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>" + HEAD).replace("#include <beginnormal_vertex>", "crowdPose(); vec3 objectNormal = crowdN;").replace("#include <begin_vertex>", "vec3 transformed = crowdP;" + DRESS);
			sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 vCol, vGlow, vAt; varying float vCut; uniform float uGlow; float cutN(vec3 p){ p = fract(floor(p * 28.0) * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }").replace("#include <map_fragment>", "if (vCut > 0.004 && cutN(vAt) < vCut * 1.02) discard; diffuseColor.rgb *= vCol;").replace("#include <emissivemap_fragment>", "totalEmissiveRadiance += vGlow * uGlow;");
		};
		m.customProgramCacheKey = () => "army";
		return m;
	}
	depth(u) {
		const m = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide });
		m.onBeforeCompile = (sh) => {
			Object.assign(sh.uniforms, u);
			sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>" + HEAD.replace("varying vec3 vCol, vGlow, vAt; varying float vCut;", "")).replace("#include <begin_vertex>", "crowdPose(); vec3 transformed = crowdP;");
		};
		m.customProgramCacheKey = () => "army-depth";
		return m;
	}
	add(kind, dress = {}) {
		const i = this.free.pop() ?? this.top++;
		if (i >= this.max) {
			this.top = this.max;
			throw new Error(`crowd: more than ${this.max}`);
		}
		const r = (n) => {
			const s = Math.sin(i * 12.9898 + n * 78.233) * 43758.5453;
			return s - Math.floor(s);
		}, pack = (c) => {
			this.c.set(c);
			const b = (x) => Math.round(Math.sqrt(Math.min(1, Math.max(0, x))) * 255);
			return b(this.c.r) * 65536 + b(this.c.g) * 256 + b(this.c.b);
		};
		const civ = kind === "civilian";
		this.kind[i] = KINDS.indexOf(kind);
		this.look[i] = i % 997 + r(1);
		this.col[i * 2] = pack(dress.coat ?? (civ ? COATS[Math.floor(r(2) * COATS.length)] : 0xd9cba6));
		this.col[i * 2 + 1] = pack(dress.gear ?? (civ ? CLOTH[Math.floor(r(3) * CLOTH.length)] : 8219208));
		const head = r(4), load = r(5);
		this.kit[i] = civ ? (head < .36 ? 2 : head < .7 ? 4 : 8) + (load < .34 ? 16 : load < .62 ? 32 : load < .8 ? 64 : 0) : 0;
		this.size[i] = dress.scale ?? (civ ? r(6) < .14 ? .62 + r(7) * .2 : .92 + r(7) * .12 : .97 + r(7) * .07);
		this.fxv[i] = 0;
		this.clip[i] = 255;
		this.fade[i] = 1;
		this.P.fill(0, i * 3, i * 3 + 3);
		this.Q.set([
			0,
			0,
			0,
			1
		], i * 4);
		this.alive++;
		this.set(i, 0, 0, 0, 0, civ ? "Stand" : "Ready", 0);
		return i;
	}
	remove(id) {
		if (this.kind[id] === 255 || id >= this.top) return;
		this.kind[id] = 255;
		this.free.push(id);
		this.alive--;
	}
	/** feet at x, y, z; facing +z at yaw 0. Loops wrap, the rest hold their ends, a change of clip melts over */
	set(id, x, y, z, yaw, clip, time) {
		const p = id * 3, q = id * 4;
		this.P[p] = x;
		this.P[p + 1] = y;
		this.P[p + 2] = z;
		this.Q[q] = 0;
		this.Q[q + 1] = Math.sin(yaw / 2);
		this.Q[q + 2] = 0;
		this.Q[q + 3] = Math.cos(yaw / 2);
		this.play(id, clip, time);
	}
	/** a thrown body: x, y, z is its middle and the quaternion turns it about that point; time only drives the flail */
	setFree(id, x, y, z, qx, qy, qz, qw, clip = "Tumble", time = this.t + id * .618 % 1 * 6) {
		const h = HIP * this.size[id], p = id * 3, q = id * 4;
		this.P[p] = x - 2 * (qx * qy - qw * qz) * h;
		this.P[p + 1] = y - (1 - 2 * (qx * qx + qz * qz)) * h;
		this.P[p + 2] = z - 2 * (qy * qz + qw * qx) * h;
		this.Q[q] = qx;
		this.Q[q + 1] = qy;
		this.Q[q + 2] = qz;
		this.Q[q + 3] = qw;
		this.play(id, clip, time);
	}
	play(id, clip, time) {
		const k = this.ids[clip === "Fall" && this.kind[id] === 1 ? "Drop" : clip];
		if (k === void 0) throw new Error(`crowd: no clip ${clip}`);
		const c = this.infos[k], n = c.n - 1;
		let s = time / c.dur * n;
		if (c.loop) {
			s %= n;
			if (s < 0) s += n;
		} else s = s < 0 ? 0 : s > n ? n : s;
		if (this.clip[id] !== k) {
			if (this.clip[id] !== 255) {
				this.from[id] = this.row[id];
				this.fade[id] = 0;
			}
			this.clip[id] = k;
		}
		this.row[id] = c.at + s;
	}
	/** 0 to 1: cut dissolves a body, flash whitens it, ice frosts it. Sticky */
	fx(id, o) {
		const f = this.fxv[id];
		let a = Math.floor(f / 65536), b = Math.floor(f / 256) % 256, c = f % 256;
		const q = (x) => Math.round(Math.min(1, Math.max(0, x)) * 255);
		if (o.cut !== void 0) a = q(o.cut);
		if (o.flash !== void 0) b = q(o.flash);
		if (o.ice !== void 0) c = q(o.ice);
		this.fxv[id] = a * 65536 + b * 256 + c;
	}
	update(camera, dt, screenHeight = 0) {
		this.t += dt;
		camera.updateMatrixWorld();
		this.frustum.setFromProjectionMatrix(this.pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
		if (!screenHeight) screenHeight = innerHeight * Math.min(devicePixelRatio, 2);
		const e = camera.matrixWorld.elements, cx = e[12], cy = e[13], cz = e[14], K = 1.8 * screenHeight * camera.projectionMatrix.elements[5] / 2, d0 = K / (this.px[0] * this.bias), d1 = K / (this.px[1] * this.bias), sf = this.shadowFar, S = this.stats, step = dt / FADE;
		for (const d of this.draws) d.n = 0;
		for (const d of this.casts) d.n = 0;
		S.lods[0] = S.lods[1] = S.lods[2] = S.drawn = S.shadows = S.tris = S.calls = 0;
		S.alive = this.alive;
		const { P, Q } = this;
		for (let i = 0; i < this.top; i++) {
			const k = this.kind[i];
			if (k === 255 || this.fxv[i] >= 0xfe0000) continue;
			if (this.fade[i] < 1) this.fade[i] = Math.min(1, this.fade[i] + step);
			const x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2], z0 = this.size[i], dist = Math.hypot(x - cx, y + .9 - cy, z - cz) / z0;
			this.ball.center.set(x, y + .9 * z0, z);
			this.ball.radius = 1.5 * z0;
			if (this.frustum.intersectsSphere(this.ball)) {
				const L = dist < d0 ? 0 : dist < d1 ? 1 : 2, d = this.draws[k * 3 + L];
				this.put(d, i);
				S.lods[L]++;
				S.drawn++;
				S.tris += d.tris;
			}
			if (dist < sf) {
				this.put(this.casts[k], i);
				S.shadows++;
			}
		}
		for (const d of this.draws) {
			d.mesh.visible = d.n > 0;
			d.geo.instanceCount = d.n;
			if (d.n) S.calls++;
			this.send(d);
		}
		for (const d of this.casts) {
			d.mesh.visible = d.n > 0;
			this.send(d);
		}
		if (S.tris > this.budget) this.bias = Math.max(.2, this.bias * .94);
		else if (S.tris < this.budget * .8 && this.bias < 1) this.bias = Math.min(1, this.bias * 1.02);
	}
	put(d, i) {
		const a = d.buf.array, P = this.P, Q = this.Q, p = i * 3, q = i * 4;
		let o = d.n++ * STRIDE;
		const f = this.fade[i];
		a[o++] = P[p];
		a[o++] = P[p + 1];
		a[o++] = P[p + 2];
		a[o++] = this.size[i];
		a[o++] = Q[q];
		a[o++] = Q[q + 1];
		a[o++] = Q[q + 2];
		a[o++] = Q[q + 3];
		a[o++] = this.row[i];
		a[o++] = this.from[i];
		a[o++] = f * f * (3 - 2 * f);
		a[o++] = this.kit[i];
		a[o++] = this.col[i * 2];
		a[o++] = this.col[i * 2 + 1];
		a[o++] = this.look[i];
		a[o] = this.fxv[i];
	}
	send(d) {
		if (!d.n) return;
		d.buf.clearUpdateRanges();
		d.buf.addUpdateRange(0, d.n * STRIDE);
		d.buf.needsUpdate = true;
	}
	dispose() {
		for (const d of [...this.draws, ...this.casts]) {
			d.geo.dispose();
			d.mesh.material.dispose();
			d.mesh.customDepthMaterial?.dispose();
		}
		this.group.removeFromParent();
	}
};
export { Crowd };
