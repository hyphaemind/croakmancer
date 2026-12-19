import type { Position } from 'studio-slot-core';

const clamp = (n: number) => Math.max(0, Math.min(1, n));

const CADENCE = [
	{ read: 490, clear: 126 },
	{ read: 390, clear: 92 },
	{ read: 545, clear: 112 },
	{ read: 420, clear: 78 },
];
const beatIndex = (depth: number) => Math.max(0, Math.min(CADENCE.length - 1, depth - 1));
export const matchCadence = (depth: number) => CADENCE[beatIndex(depth)];

/** A brief lift that settles before the count. No jump to base scale during a tumble. */
export const lift = (p: number) => p <= 0 || p >= 1 ? 0 : Math.sin(Math.PI * Math.sqrt(p)) ** 2;

/** Keep contrast through the count, then release it as the next symbols enter. */
export function focusStrength(read: number, release: number) {
	return clamp(read * 4) * (1 - clamp(release * 1.85));
}

type Ink = CanvasRenderingContext2D;
type Cell = Position & { delay: number; angle: number; ink: string };

export function matchDelay({ reel, row }: Position, depth = 1) {
	switch (beatIndex(depth)) {
		case 1: return (5 - reel + (row - 1) * .38) * .033;
		case 2: return (7 - row + reel * .25) * .034;
		case 3: return Math.abs(reel - 2.5) * .028;
		default: return (reel + (row - 1) * .38) * .033;
	}
}
export const matchPhase = (read: number, delay: number) => clamp((read - delay) * 1.42);

export function engraving(cells: Position[], depth = 1) {
	return cells.map(({ reel, row }): Cell => ({
		reel, row, delay: matchDelay({ reel, row }, depth), ink: depth >= 3 ? 'amber' : 'jade', angle: (reel * 7 + row * 23) * .47,
	}));
}

function diamond(c: Ink, x: number, y: number, size: number, color: string) {
	c.fillStyle = color;
	c.beginPath();
	c.moveTo(x - size, y);
	c.lineTo(x, y - 1.45 * size);
	c.lineTo(x + size, y);
	c.lineTo(x, y + 1.45 * size);
	c.fill();
}

// Stamp one cached, transparent piece of champlevé around each recorded symbol.
// Draw at twice the largest native cell size, including the burnished inside lip.
function makeRim() {
	const stamp = document.createElement('canvas');
	stamp.width = stamp.height = 256;
	const c = stamp.getContext('2d')!;
	c.scale(2, 2);
	const frame = new Path2D('M64 5 Q107 5 122 27 V109 L109 122 H19 L6 109 V27 Q21 5 64 5Z');
	const metal = c.createLinearGradient(12, 0, 42, 128);
	const bands = ['#ffe8a1','#aa652a','#ffeba4','#ad6217','#ffe6a3','#8a4a25','#ffcf68'];
	bands.forEach((tone, i) => metal.addColorStop(i / (bands.length - 1), tone));
	c.lineJoin = 'round';
	function bevel(ink: string | CanvasGradient, width: number) {
		c.strokeStyle = ink;
		c.lineWidth = width;
		c.stroke(frame);
	}
	bevel('#14221f', 10);
	bevel(metal, 7.5);
	bevel('#07352d', 4.5);
	bevel('#81f9c9', 2);
	c.save();
	c.clip(frame);
	// Keep the middle transparent, including on small portrait symbols.
	const light = c.createRadialGradient(64, 64, 36, 64, 64, 82);
	light.addColorStop(0, '#0b806000');
	light.addColorStop(.64, '#0bad8052');
	light.addColorStop(1, '#bbffdbb0');
	c.fillStyle = light;
	c.fillRect(0, 0, 128, 128);
	c.shadowBlur = 19;
	c.shadowColor = '#55ecad';
	bevel('#6fffc6', 3);
	c.restore();
	const leaf = new Path2D('M3 24V4H37Q17 8 3 24ZM3 100Q10 118 28 125H3Z');
	const vein = new Path2D('M7 15Q10 6 22 7Q13 9 7 15ZM7 113L15 121H7Z');
	for (const side of [1, -1]) {
		c.save();
		if (side === -1) { c.translate(128, 0); c.scale(-1, 1); }
		c.fillStyle = metal;
		c.fill(leaf);
		c.fillStyle = '#17584b';
		c.fill(vein);
		c.restore();
	}
	c.fillStyle = metal;
	c.fill(new Path2D('M38 7Q55 8 64 1Q73 8 90 7Q75 9 64 18Q53 9 38 7Z'));
	diamond(c, 64, 9, 5.35, '#152922');
	diamond(c, 64, 9, 4.1, '#46dcab');
	diamond(c, 63, 7, 1.7, '#fffce2');
	diamond(c, 64, 121, 3.6, '#fcda89');
	return stamp;
}

export function illuminator(c: Ink) {
	const rim = makeRim();
	const glow = document.createElement('canvas');
	glow.width = glow.height = 96;
	const g = glow.getContext('2d')!;
	const lamp = g.createRadialGradient(48, 48, 0, 48, 48, 48);
	lamp.addColorStop(0, '#ffffef');
	lamp.addColorStop(.12, '#fff4ae');
	lamp.addColorStop(.35, '#ffcc5788');
	lamp.addColorStop(1, '#ffc64c00');
	g.fillStyle = lamp;
	g.fillRect(0, 0, 96, 96);

	return (cells: Cell[], width: number, height: number, size: number, read: number, release: number, still: boolean) => {
		c.setTransform(1, 0, 0, 1, 0, 0);
		c.globalAlpha = 1;
		c.clearRect(0, 0, width, height);
		if (!cells.length) return;
		const strength = focusStrength(read, release);
		// One veil instead of regenerating tinted symbol textures every frame on Canvas.
		c.globalAlpha = strength * .5;
		c.fillStyle = '#050413';
		c.fillRect(0, 0, width, height);
		for (const { reel, row } of cells) {
			c.clearRect(Math.round(reel * size), Math.round((row - 1) * size), Math.ceil(size), Math.ceil(size));
		}
		const opacity = 1 - clamp(release * 2.2);
		for (const { reel, row, delay, angle, ink } of cells) {
			const x = (reel + .5) * size, y = (row - .5) * size;
			const t = matchPhase(read, delay);
			const radius = size * (still ? .5 : .50 - .08 * release);
			if (opacity > 0) {
				c.globalAlpha = opacity * (still ? strength : .3 + .7 * clamp(t * 5));
				c.drawImage(rim, x - radius, y - radius, radius * 2, radius * 2);
			}
			if (still) continue;
			// Two reflections trace the quadratic shoulders of the arch and meet at the jewel.
			if (t > 0 && t < 1 && release === 0) {
				const u = Math.min(1, t * 1.9);
				const offset = (1 - u) * (58 + 28 * u) * size / 128;
				const v = y + (22 * (1 - u) ** 2 - 59 + 4 * u) * size / 128;
				const gleam = Math.sin(t * Math.PI);
				c.globalAlpha = .94 * gleam;
				const span = size * (.19 + .23 * gleam);
				for (let side = -1; side <= 1; side += 2) {
					const px = x + side * offset;
					c.drawImage(glow, px - span / 2, v - span / 2, span, span);
					diamond(c, px, v, size * (.015 + .035 * gleam), '#ffffed');
					if (u === 1) break;
				}
			}
			if (release <= 0 || release >= 1) continue;
			// Enamel separates into two small flecks. Angles depend only on cell position.
			const arc = Math.sin(Math.PI * release);
			const reach = (ink === 'amber' ? .45 - .36 * release : .07 + .39 * release) * size;
			c.globalAlpha = arc;
			for (let i = 0; i < 2; i++) {
				const a = angle + i * Math.PI + release * .88;
				const u = x + Math.cos(a) * reach, v = y + Math.sin(a) * reach - .2 * size * arc;
				c.drawImage(glow, u - .105 * size, v - .105 * size, .21 * size, .21 * size);
				diamond(c, u, v, (.014 + .035 * arc) * size, i ? '#ffec9e' : ink === 'amber' ? '#ffa33e' : '#b3ffe1');
			}
			const d = size * (.42 + .29 * arc);
			c.globalAlpha = Math.min(.65, 4 * release) * (1 - release);
			c.drawImage(glow, x - d / 2, y - d / 2, d, d);
		}
	};
}
