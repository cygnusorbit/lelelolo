import { afterEach, describe, expect, it } from 'vitest';
import { cleanField, fieldPreset, fieldProblem, finishField, setCountrySettings } from './index';

afterEach(() => setCountrySettings(null));

describe('field presets', () => {
  it('give each kind its keyboard and autofill', () => {
    expect(fieldPreset('money')).toMatchObject({ keyboard: 'decimal-pad', inputMode: 'decimal', autoCorrect: false });
    expect(fieldPreset('phone')).toMatchObject({ keyboard: 'phone-pad', inputType: 'tel', autoComplete: 'tel' });
    expect(fieldPreset('email')).toMatchObject({ keyboard: 'email-address', autoCapitalize: 'none', autoComplete: 'email' });
    expect(fieldPreset('name')).toMatchObject({ autoCapitalize: 'words', autoComplete: 'name' });
    expect(fieldPreset('password')).toMatchObject({ secure: true, inputType: 'password' });
    expect(fieldPreset('text').maxLength).toBeNull();
  });
});

describe('cleaning while typing', () => {
  it('keeps only what an amount can hold, with the decimals of the currency', () => {
    expect(cleanField('money', 'ab1,2x00.555', 'THB')).toBe('1,200.55');
    expect(cleanField('money', '1200.5', 'JPY')).toBe('1200');
    expect(cleanField('money', '12.', 'USD')).toBe('12.');
    expect(cleanField('money', '1.2.3', 'USD')).toBe('1.23');
    expect(cleanField('money', '1.2345', 'KWD')).toBe('1.234');
  });
  it('cleans the other kinds', () => {
    expect(cleanField('integer', '12a3.4')).toBe('1234');
    expect(cleanField('percent', '12.345%')).toBe('12.34');
    expect(cleanField('phone', '+66 (81) 234-5678 ext')).toBe('+66 (81) 234-5678 ');
    expect(cleanField('email', ' a b@x.com ')).toBe('ab@x.com');
    expect(cleanField('name', '  Mali   Chai')).toBe('Mali Chai');
    expect(cleanField('code', 'ab 12-x!')).toBe('AB12-X');
    expect(cleanField('text', '  keep  me ')).toBe('  keep  me ');
    expect(cleanField('password', ' a b ')).toBe(' a b ');
  });
});

describe('leaving a field', () => {
  it('trims and lower-cases an email, drops a dangling point', () => {
    expect(finishField('email', '  Me@Example.COM ')).toBe('me@example.com');
    expect(finishField('money', '12. ')).toBe('12');
    expect(finishField('name', ' Mali ')).toBe('Mali');
    expect(finishField('password', ' x ')).toBe(' x ');
  });
  it('reports a problem only for a value that is there and wrong', () => {
    expect(fieldProblem('money', '', 'THB')).toBeNull();
    expect(fieldProblem('money', '350.50', 'THB')).toBeNull();
    expect(fieldProblem('money', '350.555', 'THB')).not.toBeNull();
    expect(fieldProblem('money', '5.5', 'JPY')).not.toBeNull();
    expect(fieldProblem('integer', '12')).toBeNull();
    expect(fieldProblem('percent', '100')).toBeNull();
    expect(fieldProblem('percent', '100.5')).not.toBeNull();
    expect(fieldProblem('phone', '+66 81 234 5678')).toBeNull();
    expect(fieldProblem('phone', '12345')).not.toBeNull();
    expect(fieldProblem('email', 'a@b.co')).toBeNull();
    expect(fieldProblem('email', 'a@b')).not.toBeNull();
    expect(fieldProblem('url', 'https://lelelolo.com/x')).toBeNull();
    expect(fieldProblem('url', 'lelelolo.com')).not.toBeNull();
    expect(fieldProblem('name', 'anything')).toBeNull();
  });
  it('uses the currency of the Country when none is given', () => {
    setCountrySettings({ code: 'JP', currency: 'JPY', language: 'en', timeZone: 'Asia/Tokyo', phoneCode: '+81', dateFormat: 'ymd', distanceUnit: 'km' });
    expect(fieldProblem('money', '500')).toBeNull();
    expect(fieldProblem('money', '500.5')).not.toBeNull();
    expect(cleanField('money', '500.5')).toBe('500');
  });
});
