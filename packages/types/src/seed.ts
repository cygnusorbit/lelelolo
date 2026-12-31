// SEED DATA ONLY until categories are loaded from Supabase (admin-managed).
/** `instant` = the category accepts Request now (set by admin). */
export type CategoryInfo = { id: string; name: string; /** The English name, when `name` is translated. */ nameEn?: string; instant?: boolean; icon?: string | null; /** Picture uploaded by the Master; drawn instead of the icon. */ iconPath?: string | null };
export const seedCategories: readonly CategoryInfo[] = [
  { id: '00000000-0000-4000-8000-000000000101', name: 'Plumbing', instant: true },
  { id: '00000000-0000-4000-8000-000000000102', name: 'Cleaning' },
  { id: '00000000-0000-4000-8000-000000000103', name: 'Electrician', instant: true },
  { id: '00000000-0000-4000-8000-000000000104', name: 'Dentist' },
];
