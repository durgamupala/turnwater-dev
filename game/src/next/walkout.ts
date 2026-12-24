/** Out of the kitchen door on the first day: a short film that ends exactly where the live street begins. It starts at once, waits on
 *  its first picture until the street is ready, and is over when the street may be seen. No film yet: the street starts as soon as it can. */
export async function walkOut(_parent: HTMLElement, ready: Promise<unknown>): Promise<void> { await ready; }
