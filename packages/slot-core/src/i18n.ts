/**
 * Message catalogs with a separate social-mode layer.
 *
 * - `messages[lang]` holds the regular wording; English is required and is the fallback.
 * - `social` (the docs recommend a `sweeps_<lang>` file) overrides any key whose regular wording contains
 *   restricted terms. Social mode is English-only.
 * - `createI18n` refuses (throws) to build a social catalog in which any resolved message still contains a
 *   restricted phrase, so a missing override is caught at startup/test time, not by a reviewer.
 * Placeholders use {name} syntax.
 */
import { findRestricted } from './social';

export type Messages = Record<string, string>;

export interface I18nConfig {
	messages: Record<string, Messages>; // must contain 'en'
	social: Messages; // sweeps_en overrides
}

export class SocialWordingError extends Error {
	constructor(readonly violations: { key: string; text: string; phrases: string[] }[]) {
		super(`Social catalog contains restricted wording: ${violations.map((v) => `${v.key} (${v.phrases.join(', ')})`).join('; ')}`);
		this.name = 'SocialWordingError';
	}
}

export function resolveCatalog(config: I18nConfig, lang: string, social: boolean): Messages {
	const en = config.messages.en;
	if (!en) throw new Error('English messages are required');
	if (social) return { ...en, ...config.social };
	return { ...en, ...(config.messages[lang] ?? {}) };
}

export function auditSocialCatalog(config: I18nConfig) {
	const catalog = resolveCatalog(config, 'en', true);
	return Object.entries(catalog)
		.map(([key, text]) => ({ key, text, phrases: findRestricted(text) }))
		.filter((v) => v.phrases.length > 0);
}

export function createI18n(config: I18nConfig, lang: string, social: boolean) {
	if (social) {
		const violations = auditSocialCatalog(config);
		if (violations.length) throw new SocialWordingError(violations);
	}
	const catalog = resolveCatalog(config, lang, social);
	const t = (key: string, vars: Record<string, string | number> = {}): string => {
		const template = catalog[key] ?? key;
		return template.replace(/\{(\w+)\}/g, (_, name: string) => (name in vars ? String(vars[name]) : `{${name}}`));
	};
	return { t, lang: social ? 'en' : lang, social, catalog };
}

export type I18n = ReturnType<typeof createI18n>;
