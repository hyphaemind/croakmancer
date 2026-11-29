/**
 * Social (sweepstakes) mode wording. The restricted phrase list is shared with the Python validator:
 * packages/studio-schemas/studio_schemas/social_restricted_terms.json (source:
 * https://stake-engine.com/docs/approval-guidelines/jurisdiction-requirements).
 */
import terms from '../../studio-schemas/studio_schemas/social_restricted_terms.json';

export const RESTRICTED_PHRASES: ReadonlyArray<readonly [string, string]> = terms.phrases as [string, string][];

const escape = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const PATTERNS = RESTRICTED_PHRASES.map(([phrase]) => ({
	phrase,
	re: new RegExp(`(?<![A-Za-z])${phrase.replace(/’/g, "'").split(/\s+/).map(escape).join('\\s+')}(?![A-Za-z])`, 'i'),
}));

/** Restricted phrases found in `text` (whole-word, case-insensitive). */
export function findRestricted(text: string): string[] {
	const normalized = text.replace(/’/g, "'");
	return PATTERNS.filter(({ re }) => re.test(normalized)).map(({ phrase }) => phrase);
}
