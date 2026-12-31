import { redirect } from 'next/navigation';

/** Home widgets moved into Appearance, Home sections (2026-12-31). Old links still arrive. */
export default function HomeWidgetsMoved() {
  redirect('/franchise/appearance#sections');
}
