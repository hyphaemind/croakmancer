/**
 * Launch parameter parsing (https://stake-engine.com/docs/rgs, "Launch URL"; replay parameters from
 * https://stake-engine.com/docs/approval-guidelines/game-replay-requirements).
 *
 * The RGS host always comes from `rgs_url` and is never hardcoded. Plain http is accepted only for
 * loopback hosts and only when the caller explicitly allows it (development builds talking to the
 * local mock RGS). Nothing in this module logs parameter values.
 */

export const SUPPORTED_LANGUAGES = [
	'ar', 'da', 'de', 'en', 'es', 'fi', 'fr', 'hi', 'id', 'ja', 'ko', 'pl', 'pt', 'ru', 'tr', 'vi', 'zh',
] as const;
export type Language = (typeof SUPPORTED_LANGUAGES)[number];
export type Device = 'desktop' | 'mobile' | 'tablet';

export type LaunchMode = 'play' | 'replay' | 'invalid';

export interface LaunchParams {
	mode: LaunchMode;
	sessionID: string;
	rgsHost: string;
	rgsBaseUrl: string;
	lang: Language;
	requestedLang: string;
	currency: string | null;
	device: Device | null;
	social: boolean;
	demo: boolean;
	replay: null | { game: string; version: string; mode: string; event: string; amount: number | null };
	problems: string[];
}

const HOST_RE = /^(?=.{1,253}$)([a-zA-Z0-9-]{1,63}\.)*[a-zA-Z0-9-]{1,63}(:\d{1,5})?$/;
const LOOPBACK_RE = /^(localhost|127\.0\.0\.1|\[::1\])(:\d{1,5})?$/;

export function normalizeLanguage(raw: string | null, supported: readonly string[] = ['en']): Language {
	const code = (raw ?? '').trim().toLowerCase();
	const mapped = code === 'br' ? 'pt' : code.split(/[-_]/)[0];
	return (supported.includes(mapped) ? mapped : 'en') as Language;
}

export function parseLaunchParams(
	search: string | URLSearchParams,
	options: { supportedLanguages?: readonly string[]; allowInsecureLoopback?: boolean } = {},
): LaunchParams {
	const p = typeof search === 'string' ? new URLSearchParams(search) : search;
	const problems: string[] = [];
	const rgsHost = (p.get('rgs_url') ?? '').trim();
	const replay = p.get('replay') === 'true';
	const social = p.get('social') === 'true';
	const requestedLang = p.get('lang') ?? '';
	// Social mode is English-only (jurisdiction requirements).
	const lang = social ? 'en' : normalizeLanguage(requestedLang, options.supportedLanguages ?? ['en']);
	const deviceRaw = p.get('device');
	const device = deviceRaw === 'desktop' || deviceRaw === 'mobile' || deviceRaw === 'tablet' ? deviceRaw : null;

	let rgsBaseUrl = '';
	if (!rgsHost) problems.push('missing rgs_url');
	else if (/^[a-z]+:\/\//i.test(rgsHost) || !HOST_RE.test(rgsHost) && !LOOPBACK_RE.test(rgsHost)) problems.push('invalid rgs_url');
	else {
		const insecure = options.allowInsecureLoopback === true && LOOPBACK_RE.test(rgsHost);
		rgsBaseUrl = `${insecure ? 'http' : 'https'}://${rgsHost}`;
	}

	let replayParams: LaunchParams['replay'] = null;
	if (replay) {
		const game = p.get('game') ?? '';
		const version = p.get('version') ?? '';
		const mode = p.get('mode') ?? '';
		const event = p.get('event') ?? '';
		for (const [k, v] of Object.entries({ game, version, mode, event })) if (!v) problems.push(`missing ${k}`);
		const amountRaw = Number(p.get('amount'));
		replayParams = { game, version, mode, event, amount: Number.isFinite(amountRaw) && amountRaw > 0 ? amountRaw : null };
	} else if (!p.get('sessionID')) problems.push('missing sessionID');

	return {
		mode: problems.length ? 'invalid' : replay ? 'replay' : 'play',
		sessionID: p.get('sessionID') ?? '',
		rgsHost,
		rgsBaseUrl,
		lang,
		requestedLang,
		currency: p.get('currency'),
		device,
		social,
		demo: p.get('demo') === 'true',
		replay: replayParams,
		problems,
	};
}

/** Strip sensitive values before anything reaches logs, error reports or analytics. */
export function redactLaunch(params: LaunchParams): Record<string, unknown> {
	return {
		mode: params.mode,
		lang: params.lang,
		currency: params.currency,
		device: params.device,
		social: params.social,
		demo: params.demo,
		hasSession: Boolean(params.sessionID),
		hasRgsHost: Boolean(params.rgsHost),
		problems: params.problems,
	};
}
