import { guessCategoryIconName } from '@lelelolo/types';
import { isIconName, type IconName } from '@lelelolo/ui';

// The name-based guess lives in packages/types (the website shows the same preview). Here it only has to be a real icon of the app's icon set.
/** The icon the admin chose (when it is a real icon), otherwise a guess from the name. */
export const categoryIcon = (name: string, chosen?: string | null): IconName => {
  if (chosen && isIconName(chosen)) return chosen;
  const guess = guessCategoryIconName(name);
  return isIconName(guess) ? guess : 'hammer-outline';
};
