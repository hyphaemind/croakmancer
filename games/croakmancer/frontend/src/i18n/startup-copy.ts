import { parseLaunchParams, type Language } from 'studio-slot-core';
import { GAME } from '../generated/game';

const messages = {
	en: {
		title: 'Croakmancer',
		game: 'Loading the game…',
		demo: 'Loading the opening demo rounds…',
		court: 'Preparing the court and reels…',
		failure: 'The game couldn’t load. Check your connection and try again.',
		retry: 'Retry',
	},
	es: {
		title: 'Croakmancer',
		game: 'Cargando el juego…',
		demo: 'Cargando las primeras rondas de la demo…',
		court: 'Preparando la corte y los rodillos…',
		failure: 'No se pudo cargar el juego. Comprueba tu conexión e inténtalo de nuevo.',
		retry: 'Reintentar',
	},
};

export function startupCopy(search: URLSearchParams) {
	const { lang } = parseLaunchParams(search, { supportedLanguages: GAME.languages });
	return { lang, copy: (messages as Partial<Record<Language, typeof messages.en>>)[lang] ?? messages.en };
}
