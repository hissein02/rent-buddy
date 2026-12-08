/**
 * Pixel art, one character per pixel; "." is empty.
 *   G green   g dark green   l light green   k outline
 *   d dark grey   m grey   s light grey   w white
 * Each sprite is a list of frames of the same size.
 */
export type Sprite = string[][];

export const frog: Sprite = [
	// sitting
	[
		'................',
		'................',
		'................',
		'...kk....kk.....',
		'..kwwk..kwwk....',
		'..kwkkkkkkwk....',
		'..kGGGGGGGGk....',
		'.kGGGGGGGGGGk...',
		'.kGkkkkkkkkGk...',
		'kkGllllllllGkk..',
		'kGkGllllllGkGk..',
		'kggkkggggkkggk..',
		'.kk..kkkk..kk...'
	],
	// mid hop, legs stretched
	[
		'...kk....kk.....',
		'..kwwk..kwwk....',
		'..kwkkkkkkwk....',
		'..kGGGGGGGGk....',
		'.kGGGGGGGGGGk...',
		'.kGkkkkkkkkGk...',
		'.kGllllllllGk...',
		'..kGllllllGk....',
		'.kgkkggggkkgk...',
		'kgk..kkkk..kgk..',
		'kgk........kgk..',
		'kggk......kggk..',
		'.kk........kk...'
	]
];

export const house: Sprite = [
	[
		'..................',
		'............kk....',
		'............kmk...',
		'........kk..kmk...',
		'.......kGGk.kmk...',
		'......kGGGGkkmk...',
		'.....kGGGGGGGmk...',
		'....kGGGGGGGGGk...',
		'...kGGGGGGGGGGGk..',
		'..kGGGGGGGGGGGGGk.',
		'.kkkkkkkkkkkkkkkkk',
		'..kssssssssssssk..',
		'..ksllkssssllksk..',
		'..ksllkssssllksk..',
		'..kssssskkkssssk..',
		'..ksssskdddkssssk.',
		'..ksssskdwdkssssk.',
		'..ksssskdddkssssk.',
		'..kkkkkkkkkkkkkkk.'
	]
];

export const smoke: Sprite = [
	['......', '......', '..ss..', '.ssss.', '..ss..', '......'],
	['..ss..', '.ssss.', '..ss..', '......', '...ss.', '...ss.'],
	['.ss...', 'ssss..', '.ss...', '...ss.', '..ssss', '...ss.']
];

export const tree: Sprite = [
	[
		'.....kkkk.....',
		'...kkGGGGkk...',
		'..kGGlGGGGGk..',
		'.kGllGGGGGGGk.',
		'.kGlGGGGGgGGk.',
		'kGGGGGGGgggGGk',
		'kGGGGGGGGgGGGk',
		'kGgGGGlGGGGGgk',
		'.kggGGGGGGGgk.',
		'..kkggggggkk..',
		'....kkddkk....',
		'.....kddk.....',
		'.....kddk.....',
		'.....kdmk.....',
		'....kddmdk....',
		'...kkkkkkkk...'
	],
	// the crown leans one pixel in the breeze
	[
		'......kkkk....',
		'....kkGGGGkk..',
		'...kGGlGGGGGk.',
		'..kGllGGGGGGGk',
		'..kGlGGGGGgGGk',
		'.kGGGGGGGgggGk',
		'.kGGGGGGGGgGGk',
		'.kGgGGGlGGGGgk',
		'..kggGGGGGGgk.',
		'...kkggggggk..',
		'....kkddkk....',
		'.....kddk.....',
		'.....kddk.....',
		'.....kdmk.....',
		'....kddmdk....',
		'...kkkkkkkk...'
	]
];

export const butterfly: Sprite = [
	['kk.....kk', 'kGk.k.kGk', 'kGGkkkGGk', 'kGlGkGlGk', '.kGGkGGk.', 'kGGkkkGGk', '.kk...kk.'],
	['.........', '..k.k.k..', '..kkkkk..', '..kGkGk..', '..kGkGk..', '..kkkkk..', '.........']
];

export const bird: Sprite = [
	['kk.....kk', 'kmk...kmk', '.kmk.kmk.', '..kmkmk..', '...kmk...', '.........'],
	['.........', '.........', '...kmk...', '.kkmkmkk.', 'kmmk.kmmk', 'kk.....kk']
];

export const cloud: Sprite = [
	[
		'.......ssss.........',
		'.....sswwwwss.......',
		'...ssswwwwwwwsss....',
		'..swwwwwwwwwwwwws...',
		'.swwwwwwwwwwwwwwwss.',
		'swwwwwwwwwwwwwwwwwws',
		'.ssssssssssssssssss.'
	]
];

export const flower: Sprite = [
	['.www.', 'wwGww', '.www.', '..g..', 'g.g..', '.gg.g', '..ggg', '..g..'],
	['..www', '.wwGw', '..www', '..g..', 'g.g..', '.gg.g', '..ggg', '..g..']
];

export const grass: Sprite = [['.......', '..g..g.', 'g.g.g.g', 'gggggGg']];
