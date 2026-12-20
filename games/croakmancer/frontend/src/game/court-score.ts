/**
 * Original, short mono samples in D for the public mix. Synthesize once, then let the same
 * Howler bus as the recorded foley own decoding, volume, mute, playback rate and lifetime.
 */
type Voice = readonly [hz: number, strength: number, decay: number, delay?: number, bend?: number];

function cue(duration: number, volume: number, voices: readonly Voice[]) {
	const rate = 24000;
	const length = Math.round(duration * rate);
	const bytes = new Uint8Array(44 + length * 2);
	const view = new DataView(bytes.buffer);
	const tag = (at: number, word: string) => {
		for (let i = 0; i < word.length; i++) bytes[at + i] = word.charCodeAt(i);
	};
	tag(0, 'RIFF');
	view.setUint32(4, bytes.length - 8, true);
	tag(8, 'WAVEfmt ');
	view.setUint32(16, 16, true);
	view.setUint16(20, 1, true);
	view.setUint16(22, 1, true);
	view.setUint32(24, rate, true);
	view.setUint32(28, rate * 2, true);
	view.setUint16(32, 2, true);
	view.setUint16(34, 16, true);
	tag(36, 'data');
	view.setUint32(40, length * 2, true);
	for (let i = 0; i < length; i++) {
		let sample = 0;
		for (const [hz, strength, decay, delay = 0, bend = 0] of voices) {
			const time = i / rate - delay;
			if (time <= 0) continue;
			const envelope = (1 - Math.exp(-time * 520)) * Math.exp(-time * decay);
			sample += strength * envelope * Math.sin(2 * Math.PI * hz * time + bend * (1 - Math.exp(-time * 47)));
		}
		const tail = Math.min(1, (length - 1 - i) / (rate * .018));
		view.setInt16(44 + 2 * i, Math.round(31000 * Math.tanh(sample) * tail), true);
	}
	let data = '';
	for (let i = 0; i < bytes.length; i += 4096) data += String.fromCharCode(...bytes.subarray(i, i + 4096));
	return { channel: 'sfx' as const, volume, src: ['data:audio/wav;base64,' + btoa(data)] };
}

// The short wood strike stays neutral. The glass response follows an actual match.
export const courtScore = {
	// A double latch and one damped brass contact. No rising win cadence.
	vault_key: cue(.24, .37, [[196,.55,36,0,5], [1661,.23,57,.006], [349,.41,25,.083,-3], [1403,.17,37,.087]]),
	vault_contact: cue(.38, .37, [[146.83,.68,18,0,6], [440,.33,15,.006], [1183,.29,15], [2170,.11,29,.012]]),
	page_turn: cue(.16, .26, [[392,.48,33], [1577,.24,55], [587.33,.32,29,.035]]),
	seal_wood: cue(.175, .38, [[112,.8,24,0,7], [222,.42,40], [530,.42,38,.004], [2130,.2,86], [347,.26,39,.014]]),
	seal_ivory: cue(.14, .31, [[209,.67,32,0,5], [418,.34,44], [1383,.36,47], [2640,.15,78,.008]]),
	cast_rune: cue(.29, .36, [[146.83,.54,14,0,14], [293.66,.34,16], [880,.17,19,.036], [1318.51,.1,19,.061]]),
	match_glass: cue(.34, .29, [[587.33,.55,13], [1180,.18,17], [1769,.11,25], [880,.24,15,.043]]),
	cinder_draw: cue(.28, .25, [[146.83,.68,11,0,-11], [293.66,.35,14,.035,-15], [880,.17,22,.105,-30]]),
	cinder_crack: cue(.18, .28, [[98,.7,20,0,9], [311,.41,36,.004,16], [1401,.19,53], [2079,.14,66,.012]]),
	prism_turn: cue(.22, .21, [[880,.48,19], [1760,.16,27,.004], [2638,.09,43], [1174.66,.25,20,.025]]),
	storm_reed: cue(.317, .34, [
		[293.66,.65,26,0,-12], [587.33,.32,33,.003,-18], [1174.66,.16,38,.008],
		[220,.47,22,.114,9], [440,.26,24,.115,15], [880,.13,31,.121],
	]),
	plate_ring: cue(.213, .31, [
		[293.66,.58,27,0,5], [589,.29,21,.004], [1488,.19,34,.001], [2221,.13,62], [880,.17,26,.011],
	]),
	seal_pin: cue(.095, .25, [[440,.5,42,0,5], [1318.51,.24,50], [2349,.14,70]]),
};

export const plateRate = (plate: number) => 2 ** (Math.min(3, Math.log2(Math.max(1, plate))) / 12);

export function prelude(spell: string, marker?: string, wave?: string) {
	return spell !== 'dud' && !(spell === 'transmute' && marker && marker === wave);
}

const steps = [0, 3, 5, 7, 10, 12];
export function matchRate(depth: number) {
	return 2 ** (steps[Math.min(steps.length - 1, Math.max(0, Math.floor(depth) - 1))] / 12);
}
