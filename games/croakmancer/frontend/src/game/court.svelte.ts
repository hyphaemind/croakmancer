/**
 * Croakmancer HUD state (Svelte 5 runes, one instance per presentation view). Book handlers write the
 * values reported by events and drive short timelines on the presenter clock; the Svelte components only
 * render this state. Nothing here computes an outcome: amounts are API units converted from book values.
 */
import type { Position } from 'studio-slot-core';
import type { PresentationState } from 'studio-slot-game';
import type { HexbookView } from './hexbook';
import type { Beat } from './croakus-motion';

export type Spell = 'fireball' | 'transmute' | 'toadStorm' | 'dud';
export type Segment = 'fireball' | 'swirl' | 'toad' | 'smoke';
export const SEGMENT: Record<Spell, Segment> = { fireball: 'fireball', transmute: 'swirl', toadStorm: 'toad', dud: 'smoke' };

/** Read-only projection of the shared celebration. The presenter still owns the total and skip. */
export interface Tribute {
	id: string;
	title: string;
	amount: string;
	alpha: number;
	landed: boolean;
	still: boolean;
}

export interface Transfer {
	amount: number;
	p: number;
	still: boolean;
}

export interface Flight {
	id: number;
	kind: 'plate' | 'flame' | 'hoard' | 'spark';
	text: string;
	x: number;
	y: number;
	scale: number;
	opacity: number;
}

export interface WheelState {
	/** hidden: base game; slot: small, still and dim above the board; big: presenting a cast over the board. */
	mode: 'hidden' | 'slot' | 'big';
	angle: number;
	pointer: number;
	segment: Segment | null;
	lit: boolean;
}

export class CourtState {
	// Book-reported Hex Hour state.
	stage = $state(0);
	maxStage = $state(0);
	charge = $state(0);
	chargeLimit = $state(9);
	hoard = $state(0);
	hoardActive = $state(false);
	crownPlate = $state<number | null>(null);
	rows = $state(0);
	matchRead = $state(0);
	matchRelease = $state(0);
	matchStill = $state(false);
	matchCells = $state.raw<Position[]>([]);
	seal = $state.raw<{ sweep: number; marks: (Position & { age: number })[] } | null>(null);
	chainDepth = $state(0);
	matches = $state.raw<{ symbol: string; count: number; amount: number }[]>([]);
	matchAmount = $state(0);
	opening = $state(0);
	// Win counters (API units, values from setWin / updateTumbleWin / toadMultiply / setTotalWin).
	spinWin = $state(0);
	bonusTotal = $state(0);
	includesBase = $state(false);
	tribute = $state<Tribute | null>(null);
	transfer = $state.raw<Transfer | null>(null);
	creditAt: number | null = null;
	spinWinPulse = $state(0);
	totalPulse = $state(0);
	hoardPulse = $state(0);
	spinsPop = $state<{ text: string; key: number } | null>(null);
	litPip = $state(-1);
	// Spell presentation.
	wheel = $state<WheelState>({ mode: 'hidden', angle: 0, pointer: 0, segment: null, lit: false });
	lastSpell = $state<Spell | null>(null);
	comboSpells = $state.raw<Spell[]>([]);
	lastGuaranteed = $state(false);
	breath = $state<{ fire: boolean; phase: number } | null>(null);
	wheelStage: number | null = null;
	threadMs = $state(0);
	card = $state<{ spell: Spell; good: boolean; guaranteed?: boolean; combo?: 1 | 2; from?: string; to?: string; key: number } | null>(null);
	// Explanations.
	callout = $state<{ text: string; tone: 'gold' | 'grey' | 'green'; key: number } | null>(null);
	equation = $state.raw<{ base: string; terms: string[]; multiplier: number; hoard: boolean; result: string; shown: number } | null>(null);
	banner = $state.raw<{ stage: number; key: number; rewards: string[]; p: number; still: boolean } | null>(null);
	flights = $state.raw<Flight[]>([]);
	takeover = $state.raw<HexbookView | null>(null);
	takeoverAction: (() => void) | undefined;
	scoredHexHourStart: number | undefined;
	croakus = $state.raw<{ pose: Beat | 'idle'; key: number; target?: number }>({ pose: 'idle', key: 0 });

	act(pose: Beat, target = 0) {
		this.croakus = { pose, target, key: this.key() };
	}
	/** Screen anchors registered by the HUD (not reactive). */
	anchors: Record<string, HTMLElement | undefined> = {};
	private next = 1;
	key() { return this.next++; }

	clearMatch() {
		this.matchCells = [];
		this.matches = [];
		this.matchAmount = 0;
	}

	resetBonus() {
		this.act('rest');
		Object.assign(this, { stage: 0, maxStage: 0, charge: 0, chargeLimit: 9, hoard: 0, hoardActive: false, crownPlate: null, spinWin: 0, bonusTotal: 0, litPip: -1 });
		this.transfer = null;
		this.creditAt = null;
		this.includesBase = false;
		this.spinsPop = null;
		this.clearMatch();
		this.chainDepth = 0;
		this.card = null;
		this.callout = null;
		this.breath = null;
		this.equation = null;
		this.banner = null;
		this.flights = [];
		this.scoredHexHourStart = undefined;
		this.lastSpell = null;
		this.comboSpells = [];
		this.lastGuaranteed = false;
		this.wheelStage = null;
		this.threadMs = 0;
		this.opening = 0;
		this.wheel = { mode: 'hidden', angle: this.wheel.angle, pointer: 0, segment: null, lit: false };
	}

	/** Centre of a registered HUD element in viewport (= stage) coordinates. */
	anchor(name: string) {
		const el = this.anchors[name];
		if (!el) return null;
		const r = el.getBoundingClientRect();
		return r.width || r.height ? { x: r.left + r.width / 2, y: r.top + r.height / 2 } : null;
	}
}

const states = new WeakMap<PresentationState, CourtState>();
export function courtOf(view: PresentationState) {
	let s = states.get(view);
	if (!s) {
		s = new CourtState();
		states.set(view, s);
	}
	return s;
}

export const reducedMotion = () => typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches === true;

/** Svelte action registering a HUD element as a screen flight anchor. */
export function anchorAction(court: CourtState) {
	return function anchor(node: HTMLElement, name: string) {
		court.anchors[name] = node;
		function release() {
			if (court.anchors[name] === node) delete court.anchors[name];
		}
		return {
			update(next: string) {
				if (next === name) return;
				release();
				name = next;
				court.anchors[name] = node;
			},
			destroy: release,
		};
	};
}
