import { describe, expect, it } from 'vitest';
import { customerAppShopUrl, isShopId, nameCardLink, parseNameCard } from './nameCard';

const ID = '3f2b8c1e-5a4d-4e6f-9a0b-1c2d3e4f5a6b';
const WEB = 'https://lelelolo.example';

describe('Name card links', () => {
  it('builds the web link and the app link', () => {
    expect(nameCardLink(`${WEB}/`, ID)).toBe(`${WEB}/shop/${ID}`);
    expect(customerAppShopUrl(ID)).toBe(`lelelolo://shop/${ID}`);
  });
  it('reads back what it built, with or without the website address', () => {
    expect(parseNameCard(nameCardLink(WEB, ID), WEB)).toBe(ID);
    expect(parseNameCard(customerAppShopUrl(ID))).toBe(ID);
    expect(parseNameCard(`  ${customerAppShopUrl(ID.toUpperCase())}?x=1  `)).toBe(ID);
  });
  it('refuses anything else: another website, another app, a Team invitation, a wrong id, plain text', () => {
    expect(parseNameCard(`https://evil.example/shop/${ID}`, WEB)).toBeNull();
    expect(parseNameCard(nameCardLink(WEB, ID))).toBeNull(); // the web address is not known to the app
    expect(parseNameCard('lelelolo-partner://team/0123456789abcdef', WEB)).toBeNull();
    expect(parseNameCard('lelelolo://shop/not-an-id')).toBeNull();
    expect(parseNameCard('hello')).toBeNull();
  });
  it('knows a shop id', () => {
    expect(isShopId(ID)).toBe(true);
    expect(isShopId('x')).toBe(false);
    expect(isShopId(undefined)).toBe(false);
  });
});
