export type CourtScene = 'base' | 'free' | 'storm';

const plate = { base: 'base', free: 'sanctuary', storm: 'omen' } as const;

export const courtArt = (scene: CourtScene, portrait: boolean) =>
	`backgrounds/royal-court/${plate[scene]}-${portrait ? 'tall' : 'wide'}.webp`;

/** Width of the actual cover image, including the portion cropped by object-fit. */
export function courtImage(scene: CourtScene, portrait: boolean, asset: (path: string) => string) {
	const path = courtArt(scene, portrait);
	const src = asset(path);
	const hd = asset(path.replace(/\.webp$/, '-hd.webp'));
	return {
		src,
		srcset: `${src} ${portrait ? 768 : 1376}w, ${hd} ${portrait ? 2160 : 3840}w`,
		sizes: portrait ? 'max(100vw, 56.25vh)' : 'max(100vw, 177.78vh)',
	};
}