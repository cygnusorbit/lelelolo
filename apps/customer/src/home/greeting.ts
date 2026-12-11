/** Morning until noon, afternoon until 6 pm, then evening (the phone's own clock). */
export const greetingKey = (hour: number): 'home.greeting.morning' | 'home.greeting.afternoon' | 'home.greeting.evening' =>
  hour < 12 ? 'home.greeting.morning' : hour < 18 ? 'home.greeting.afternoon' : 'home.greeting.evening';
