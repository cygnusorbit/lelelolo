// SEED DATA ONLY until categories are loaded from Supabase (admin-managed).
export type CategoryInfo = { id: string; name: string };
export const seedCategories: readonly CategoryInfo[] = [
  { id: 'cat-plumbing', name: 'Plumbing' },
  { id: 'cat-cleaning', name: 'Cleaning' },
  { id: 'cat-electric', name: 'Electrician' },
  { id: 'cat-dentist', name: 'Dentist' },
];
