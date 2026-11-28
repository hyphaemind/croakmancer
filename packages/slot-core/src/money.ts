/**
 * RGS money: integers with six decimal places (1_000_000 = 1.00). Display rules from
 * https://stake-engine.com/docs/rgs ("Supported currencies", captured 2026-11-21), including Engine's social
 * currencies. The docs table shows XGC with 2 decimals ("10.00 GC"); the ts-client 0.1.32 helper uses 0 - the
 * docs win. Unknown codes (reviewers test USDT and BTC)
 * fall back to "<amount> <CODE>". Sub-unit payouts are shown with enough decimals to be exact.
 */
export const API_MULTIPLIER = 1_000_000;

export interface CurrencyMeta {
	symbol: string;
	decimals: number;
	symbolAfter?: boolean;
}

const C = (symbol: string, decimals = 2, symbolAfter = false): CurrencyMeta => ({ symbol, decimals, symbolAfter });

export const CURRENCIES: Record<string, CurrencyMeta> = {
	USD: C('$'), CAD: C('CA$'), JPY: C('¥', 0), EUR: C('€'), RUB: C('₽'), CNY: C('CN¥'), PHP: C('₱'), INR: C('₹'),
	IDR: C('Rp', 0), KRW: C('₩', 0), BRL: C('R$'), MXN: C('MX$'), DKK: C('kr', 2, true), PLN: C('zł', 2, true),
	VND: C('₫', 0, true), TRY: C('₺'), CLP: C('CLP', 0, true), ARS: C('ARS', 2, true), PEN: C('S/'), NGN: C('₦'),
	SAR: C('SAR', 2, true), ILS: C('₪'), AED: C('AED', 2, true), TWD: C('NT$'), NOK: C('kr', 2, true), KWD: C('KD', 3),
	JOD: C('JD', 3), CRC: C('₡'), TND: C('TND', 3, true), SGD: C('SG$'), MYR: C('RM'), OMR: C('OMR', 3, true),
	QAR: C('QAR', 2, true), BHD: C('BD', 3), PKR: C('₨'), EGP: C('EGP', 2, true), NZD: C('NZ$'), BOB: C('Bs'),
	GHS: C('GH₵'), KES: C('KSh'), MAD: C('MAD', 2, true), BAM: C('KM'), ISK: C('kr', 0), TZS: C('TSh'), UGX: C('USh', 0),
	XOF: C('CFA', 0), AUD: C('A$'), BWP: C('P'), GEL: C('₾'), HNL: C('L'), JMD: C('J$'), KGS: C('KGS', 2, true),
	MZN: C('MZN', 2, true), PGK: C('K'), TMT: C('TMT', 2, true), TTD: C('TT$'),
	// Social (sweepstakes) currencies: never prefixed with "$".
	XGC: C('GC', 2, true),
	XSC: C('SC', 2, true),
	XEC: C('SC', 2, true),
	XRC: C('SC', 2, true),
	WRW: C('SC', 2, true),
};

export function currencyMeta(code: string): CurrencyMeta {
	return CURRENCIES[code?.toUpperCase()] ?? { symbol: code?.toUpperCase() || '', decimals: 2, symbolAfter: true };
}

export const toApi = (value: number) => Math.round(value * API_MULTIPLIER);
export const fromApi = (amount: number) => amount / API_MULTIPLIER;

/** Decimals needed to show `amount` exactly (at most 6, the API precision), but never fewer than the currency default. */
export function decimalsFor(amount: number, currency: string): number {
	const base = currencyMeta(currency).decimals;
	const abs = Math.abs(Math.round(amount));
	for (let d = base; d < 6; d++) if (abs % 10 ** (6 - d) === 0) return d;
	return 6;
}

export function formatMoney(amount: number, currency: string, options: { locale?: string; symbol?: boolean } = {}): string {
	const meta = currencyMeta(currency);
	const decimals = decimalsFor(amount, currency);
	const number = new Intl.NumberFormat(options.locale ?? 'en-US', {
		minimumFractionDigits: decimals,
		maximumFractionDigits: decimals,
	}).format(fromApi(amount));
	if (options.symbol === false || !meta.symbol) return number;
	return meta.symbolAfter ? `${number} ${meta.symbol}` : `${meta.symbol}${number}`;
}

/** Payout of a round in API units from the book multiplier (hundredths of the base bet). */
export const payoutFromMultiplier = (baseBet: number, payoutMultiplierHundredths: number) =>
	Math.round((baseBet * payoutMultiplierHundredths) / 100);

export const formatMultiplier = (hundredths: number) => `${(hundredths / 100).toLocaleString('en-US', { maximumFractionDigits: 2 })}x`;
