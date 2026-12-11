import type { IconName } from '@lelelolo/ui';

// Category names come from the database (no icon column yet), so the tile icon is picked from words in the name.
// Unknown categories get the general tools icon. Add a word here when a new category needs its own icon.
const RULES: ReadonlyArray<readonly [RegExp, IconName]> = [
  [/plumb|pipe|water/i, 'water-outline'],
  [/clean|maid|laundry/i, 'sparkles-outline'],
  [/electric/i, 'flash-outline'],
  [/air ?con|\bac\b|cool/i, 'snow-outline'],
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
  [/cook|food|chef|cater/i, 'restaurant-outline'],
  [/lock|key/i, 'key-outline'],
  [/computer|phone|it\b|tech/i, 'laptop-outline'],
];

export const categoryIcon = (name: string): IconName => RULES.find(([re]) => re.test(name))?.[1] ?? 'hammer-outline';
