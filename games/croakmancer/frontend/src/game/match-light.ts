import type { Position } from 'studio-slot-core';

const clamp = (n: number) => Math.max(0, Math.min(1, n));

/** A brief lift that settles before the count. No jump to base scale during a tumble. */
export const lift = (p: number) => p <= 0 || p >= 1 ? 0 : Math.sin(Math.PI * Math.sqrt(p)) ** 2;

/** Keep contrast through the count, then release it as the next symbols enter. */
export function focusStrength(read: number, release: number) {
	return clamp(read * 4) * (1 - clamp(release * 1.85));
}

type Ink = CanvasRenderingContext2D;
type Cell = Position & { delay: number; angle: number };

export function engraving(cells: Position[]) {
	return cells.map(({ reel, row }): Cell => ({
		reel, row, delay: (reel + (row - 1) * .38) * .033, angle: (reel * 7 + row * 23) * .47,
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
	const frame = new Path2D('M17 6H111L122 17V111L111 122H17L6 111V17Z');
	const metal = c.createLinearGradient(24, 0, 107, 128);
	for (const [n, tone] of ['#ffe8a1','#b97831','#fff2c2','#ad6217','#ffdb6c'].entries()) metal.addColorStop(n / 4, tone);
	c.lineJoin = 'round';
	c.strokeStyle = '#062823';
	c.lineWidth = 10;
	c.stroke(frame);
	c.strokeStyle = metal;
	c.lineWidth = 7;
	c.stroke(frame);
	c.strokeStyle = '#124c40';
	c.lineWidth = 4;
	c.stroke(frame);
	c.strokeStyle = '#9fe1c0';
	c.lineWidth = 2.4;
	c.stroke(frame);
	c.save();
	c.clip(frame);
	c.shadowBlur = 19;
	c.shadowColor = '#4abd95';
	c.lineWidth = 6;
	c.stroke(frame);
	c.restore();
	c.translate(64, 64);
	for (let i = 0; i < 4; i++) {
		c.rotate(Math.PI / 2);
		c.fillStyle = metal;
		c.fill(new Path2D('M-61 -61H-33Q-52 -52 -61 -33Z'));
		diamond(c, -53, -53, 5, '#143e36');
		diamond(c, -53, -53, 3.6, '#6ce1b1');
		diamond(c, -54, -55, 1.7, '#fffce2');
	}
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
		for (const { reel, row, delay, angle } of cells) {
			const x = (reel + .5) * size, y = (row - .5) * size;
			const t = clamp((read - delay) * 1.42);
			const radius = size * (still ? .5 : .50 - .08 * release);
			if (opacity > 0) {
				c.globalAlpha = opacity * (still ? strength : .3 + .7 * clamp(t * 5));
				c.drawImage(rim, x - radius, y - radius, radius * 2, radius * 2);
			}
			if (still) continue;
			// A pin of light travels along the top bevel, never through the face.
			if (t > 0 && t < 1 && release === 0 && (reel + row) % 2 === 0) {
				const u = x + (t - .5) * .77 * size, v = y - .44 * size;
				c.globalAlpha = .78 * Math.sin(t * Math.PI);
				c.drawImage(glow, u - .28 * size, v - .20 * size, .56 * size, .4 * size);
				diamond(c, u, v, size * .05, '#ffffe7');
			}
			if (release <= 0 || release >= 1) continue;
			// Enamel separates into two small flecks. Angles depend only on cell position.
			const arc = Math.sin(Math.PI * release);
			const reach = (.14 + .32 * release) * size;
			c.globalAlpha = arc;
			for (let i = 0; i < 2; i++) {
				const a = angle + i * Math.PI + release * .55;
				const u = x + Math.cos(a) * reach, v = y + Math.sin(a) * reach - .2 * size * arc;
				diamond(c, u, v, (.018 + .026 * arc) * size, i % 2 ? '#edd282' : '#97dbb7');
			}
			const d = size * (.42 + .29 * arc);
			c.globalAlpha = Math.min(.65, 4 * release) * (1 - release);
			c.drawImage(glow, x - d / 2, y - d / 2, d, d);
		}
	};
}
