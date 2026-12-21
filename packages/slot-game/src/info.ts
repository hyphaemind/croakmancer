import type { InfoContent } from 'studio-slot-ui';
import type { SlotGameConfig } from './config';

/** Build the info panel (paytable, rules, modes, controls, disclaimer) from game.yaml data and i18n. */
export function buildInfo(
	config: SlotGameConfig,
	t: (k: string, v?: Record<string, string | number>) => string,
	money: (amount: number) => string,
	bet: number,
	modeCost: (mode: string) => number,
	base = './',
): InfoContent {
	const game = config.game;
	const perWay = game.winType === 'ways';
	const rtp = `${(game.rtp * 100).toFixed(2)}%`;
	const lead = (key: string) => Number.parseInt(key, 10) || 0;
	return {
		title: t('infoTitle'),
		closeLabel: t('close'),
		tabs: { paytable: t('tabPaytable'), rules: t('tabRules'), modes: t('tabModes'), guide: t('tabGuide'), disclaimer: t('tabDisclaimer') },
		paytable: game.symbols.map((s) => ({
			id: s.id,
			name: t(`symbol_${s.id}`) === `symbol_${s.id}` ? s.name : t(`symbol_${s.id}`),
			image: config.assets.symbols[s.id] ? `${base}${config.assets.symbols[s.id].replace(/^\.?\//, '')}` : undefined,
			pays: Object.entries(s.pays)
				.sort((a, b) => (lead(b[0]) - lead(a[0])) || (b[1] - a[1]))
				.map(([rawCount, mult], index, list) => {
					const amount = money(Math.round(bet * mult));
					const count = index === 0 && list.length > 1 && /^\d+-\d+$/.test(rawCount)
						? `${lead(rawCount)}+`
						: rawCount.replace('-', '–');
					return { count: t('paysCount', { count }), amount: perWay ? t('perWay', { amount }) : amount };
				}),
			note: t(`symbolNote_${s.id}`) === `symbolNote_${s.id}` ? undefined : t(`symbolNote_${s.id}`),
		})),
		rules: [
			...config.rules({ t }),
			{ heading: t('tabModes'), text: `${t('rtpLine', { rtp })} ${t('maxWinLine', { multiplier: game.wincap.toLocaleString('en-US') })}` },
		],
		modes: Object.entries(game.betModes).map(([name, m]) => {
			const cost = modeCost(name);
			const customDesc = t(`modeDescription_${name}`, { multiplier: cost });
			const description = customDesc !== `modeDescription_${name}`
				? customDesc
				: m.isBuyBonus
					? t('modeFeatureDescription', { multiplier: cost })
					: cost > 1
						? t('modeAnteDescription', { multiplier: cost })
						: t('modeBaseDescription');
			return {
				name: t(`mode_${name}`) === `mode_${name}` ? m.label : t(`mode_${name}`),
				cost: `${cost}x (${money(Math.round(bet * cost))})`,
				rtp,
				maxWin: `${m.maxWin.toLocaleString('en-US')}x`,
				description,
			};
		}),
		modesHeadings: { name: t('modeName'), cost: t('modeCost'), rtp: t('modeRtp'), maxWin: t('modeMaxWin') },
		guide: [
			{ label: t('spin'), text: t('guideSpin') },
			{ label: t('bet'), text: t('guideBet') },
			{ label: t('autoplay'), text: t('guideAutoplay') },
			{ label: t('turbo'), text: t('guideTurbo') },
			{ label: t('sound'), text: t('guideSound') },
			{ label: t('info'), text: t('guideInfo') },
			{ label: t('featureTitle'), text: t('guideFeature') },
		],
		disclaimer: t('disclaimer'),
		footer: `${game.title} v${game.versions.game} (math ${game.versions.math})`,
	};
}
