// Which icon (an Ionicons name) a category gets when the admin has not chosen one: picked from words in the name.
// The customer app and the website both use this, so the preview on the Categories page is the icon the app draws.
// Unknown categories get the general tools icon. Add a word here when a new category needs its own icon.
const RULES: ReadonlyArray<readonly [RegExp, string]> = [
  [/plumb|pipe|water/i, 'water-outline'],
  [/clean|maid|laundry/i, 'sparkles-outline'],
  [/electric/i, 'flash-outline'],
  [/air[ -]?con|\bac\b|cool/i, 'snow-outline'],
  [/pest|bug/i, 'bug-outline'],
  [/physio|fitness|gym/i, 'fitness-outline'],
  [/handy|repair man/i, 'construct-outline'],
  [/interior|design|architect/i, 'color-palette-outline'],
  [/vet\b|groom/i, 'paw-outline'],
  [/dent|doctor|clinic|nurse|health/i, 'medkit-outline'],
  [/law|legal|account|tax/i, 'briefcase-outline'],
  [/engineer|build|construct|renovat/i, 'construct-outline'],
  [/car|mechanic|motor/i, 'car-outline'],
  [/mov|transport|deliver/i, 'cube-outline'],
  [/beauty|hair|nail|massage|spa/i, 'flower-outline'],
  [/tutor|teach|lesson|class/i, 'school-outline'],
  [/pet|dog|cat\b/i, 'paw-outline'],
  [/garden|plant|tree/i, 'leaf-outline'],
  [/photo|video/i, 'camera-outline'],
  [/cook|food|chef|cater|restaurant/i, 'restaurant-outline'],
  [/lock|key/i, 'key-outline'],
  [/computer|phone|it\b|tech/i, 'laptop-outline'],
];

export const FALLBACK_CATEGORY_ICON = 'hammer-outline';
export const guessCategoryIconName = (name: string): string => RULES.find(([re]) => re.test(name))?.[1] ?? FALLBACK_CATEGORY_ICON;
