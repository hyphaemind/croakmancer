import { getContext, setContext } from 'svelte';

export interface UiContext {
	t: (key: string, vars?: Record<string, string | number>) => string;
	money: (amount: number) => string;
	social: boolean;
}

const KEY = Symbol('studio-ui');
export const setUiContext = (ctx: UiContext) => setContext(KEY, ctx);
export const getUiContext = () => getContext<UiContext>(KEY);
