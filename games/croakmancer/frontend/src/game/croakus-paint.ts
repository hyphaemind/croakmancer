import type { SpellLight, still } from './croakus-motion';

type Ctx = CanvasRenderingContext2D;
type Pose = typeof still;
const radians = Math.PI / 180;
const NO_LIGHT: Readonly<SpellLight> = { warm: 0, violet: 0, jade: 0 };

function eye(c: Ctx, art: HTMLImageElement, x: number, lid: number, p: Pose) {
	c.save();
	c.translate(x, 391);
	c.beginPath();
	c.ellipse(0, 0, 15.6, 17.5, 0, 0, Math.PI * 2);
	c.clip();
	const iris = c.createLinearGradient(0, -17, 0, 17);
	iris.addColorStop(0, '#6f4318');
	iris.addColorStop(.5, '#fed36d');
	iris.addColorStop(1, '#694123');
	c.fillStyle = iris;
	c.fillRect(-17, -18, 34, 36);
	c.drawImage(art, x - 20, 29, 28, 32, -15.5 + p.lookX * 5.3, -17.5 + p.lookY * 5, 31, 35);
	if (lid > .005) {
		const y = -23 + lid * 27;
		const skin = c.createRadialGradient(-6, -10, 1, 0, -6, 24);
		skin.addColorStop(0, x < 512 ? '#bed859' : '#80b342');
		skin.addColorStop(.5, '#597c25');
		skin.addColorStop(1, '#142712');
		c.fillStyle = skin;
		c.strokeStyle = '#17200d';
		c.lineWidth = 2.2;
		c.beginPath();
		c.moveTo(-19, -21);
		c.lineTo(-19, y - 4);
		c.quadraticCurveTo(0, y + 7, 19, y - 4);
		c.lineTo(19, -21);
		c.fill();
		c.stroke();
		const bottom = 21 - 20 * lid;
		c.beginPath();
		c.moveTo(-19, 21);
		c.lineTo(-19, bottom - 2);
		c.quadraticCurveTo(0, bottom + 8, 19, bottom - 2);
		c.lineTo(19, 21);
		c.fill();
		c.stroke();
	}
	c.restore();
}

function jewel(c: Ctx, x: number, y: number, radius: number, power: number, color: string) {
	if (power < .01) return;
	c.save();
	c.globalCompositeOperation = 'screen';
	c.globalAlpha = power;
	const light = c.createRadialGradient(x, y, 0, x, y, radius);
	light.addColorStop(0, '#fffeed');
	light.addColorStop(.16, color);
	light.addColorStop(.44, color + '60');
	light.addColorStop(1, color + '00');
	c.fillStyle = light;
	c.fillRect(x - radius, y - radius, radius * 2, radius * 2);
	c.restore();
}

function wash(c: Ctx, x: number, y: number, radius: number, power: number, color: string) {
	if (power < .01) return;
	c.save();
	c.globalCompositeOperation = 'screen';
	c.globalAlpha = power;
	const light = c.createRadialGradient(x, y, 0, x, y, radius);
	light.addColorStop(0, color);
	light.addColorStop(.45, color + '55');
	light.addColorStop(1, color + '00');
	c.fillStyle = light;
	c.fillRect(x - radius, y - radius, radius * 2, radius * 2);
	c.restore();
}

export function paint(c: Ctx, art: HTMLImageElement, p: Pose, light: Readonly<SpellLight> = NO_LIGHT) {
	c.clearRect(0, 0, 384, 432);
	c.save();
	c.translate(-320, -248);
	c.drawImage(art, 0, 0, 384, 432, 320, 248, 384, 432);
	const lift = 2.6 * p.breath + p.grip * 2;
	c.save();
	c.translate(512 + .13 * p.x, 491 - lift);
	c.rotate(p.tilt * .18 * radians);
	c.scale(1 + p.breath * .006, 1 + p.breath * .008);
	c.drawImage(art, 324, 440, 352, 158, -176, -79, 352, 158);
	c.restore();
	c.save();
	c.translate(512 + p.x, 451 + p.y);
	c.rotate(p.tilt * radians);
	c.translate(-512, -451);
	c.fillStyle = '#283815';
	c.beginPath();
	c.ellipse(512, 380, 57, 13, 0, 0, Math.PI * 2);
	c.fill();
	c.save();
	c.translate(512, 368);
	c.rotate(p.crown * radians);
	c.drawImage(art, 396, 232, 184, 122, -92, -112, 184, 122);
	const crownPower = Math.max(p.magic * (1 - light.warm * .55), light.jade);
	jewel(c, 0, -37, 43, crownPower, '#61ffc7');
	jewel(c, 0, -83, 22, crownPower, '#b4ffb9');
	c.restore();
	const open = p.jaw * 12;
	c.fillStyle = '#384c18';
	c.beginPath();
	c.roundRect(416, 435, 192, 18 + open, 9);
	c.fill();
	c.beginPath();
	c.moveTo(421, 441);
	c.bezierCurveTo(455, 439, 466, 417, 512, 420);
	c.bezierCurveTo(558, 417, 569, 439, 603, 441);
	c.quadraticCurveTo(568, 459 + open, 512, 458 + open);
	c.quadraticCurveTo(456, 459 + open, 421, 441);
	const mouth = c.createLinearGradient(0, 430, 0, 443);
	mouth.addColorStop(0, '#190f09');
	mouth.addColorStop(1, '#652126');
	c.fillStyle = mouth;
	c.fill();
	c.save();
	c.translate(512, 430 + open);
	c.scale(1 + p.breath * .024, 1 + p.breath * .058);
	c.drawImage(art, 396, 116, 204, 106, -102, -14, 204, 106);
	c.restore();
	c.drawImage(art, 396, 0, 220, 108, 402, 346, 220, 108);
	eye(c, art, 451.5, p.left, p);
	eye(c, art, 572.5, p.right, p);
	wash(c, 586, 408, 76, light.warm * .34, '#ff9438');
	wash(c, 550, 446 + open * .4, 54, light.warm * .22, '#ffc16e');
	wash(c, 526, 456 + open * .5, 74, light.violet * .28, '#c278ff');
	wash(c, 566, 412, 54, light.violet * .16, '#d99eff');
	wash(c, 518, 368, 72, light.jade * .26, '#61ffc7');
	wash(c, 574, 402, 56, light.jade * .18, '#8effd2');
	c.restore();
	const handX = 354 + .22 * p.x;
	const handY = 510 - 8 * p.grip - p.breath * 1.6;
	c.save();
	c.translate(handX + 236, handY + 96);
	c.rotate((p.grip * .9 + p.tilt * .25) * radians);
	c.drawImage(art, 0, 440, 316, 134, -236, -96, 316, 134);
	const staffGain = .5 + .5 * p.grip;
	jewel(c, -68, -12, 64, light.warm * staffGain, '#ff9c42');
	jewel(c, -68, -12, 61, light.jade * staffGain, '#55ffb8');
	jewel(c, -68, -12, 61, Math.max(light.violet, Math.max(0, p.magic - light.warm - light.jade)) * staffGain, '#bd76ff');
	c.restore();
	c.restore();
}
