import { describe, expect, it } from 'vitest';
import { guessCategoryIconName } from '@lelelolo/types';
import { IONICON_CODES } from './ionicons.generated';

// Every icon the name-based guess can return must exist in the Expo icon set, or the apps and the website would draw a blank.
describe('guessed category icons', () => {
  it('are all real Ionicons names', () => {
    const names = ['Plumbing', 'Cleaning', 'Electrician', 'Air-con', 'Handyman', 'Pest control', 'Moving', 'Dentist', 'Doctor', 'Nurse at home', 'Physiotherapy', 'Lawyer', 'Accountant', 'Tax adviser',
      'Engineer', 'Architect', 'Interior designer', 'Hair', 'Nails', 'Massage', 'Car repair', 'Car wash', 'Motorbike repair', 'Tutor', 'Language teacher', 'IT support', 'Photographer', 'Videographer', 'Grooming', 'Vet', 'Pet sitting', 'Zzz'];
    for (const n of names) expect(Object.prototype.hasOwnProperty.call(IONICON_CODES, guessCategoryIconName(n)), `${n} -> ${guessCategoryIconName(n)}`).toBe(true);
  });
});
