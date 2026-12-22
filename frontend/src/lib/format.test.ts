import { describe, expect, it } from 'vitest'
import { clock, day, length, people, phoneOk, plural, rupees, showPhone, whatsapp } from './format'

describe('format', () => {
  it('shows money and length', () => {
    expect(rupees(13000)).toBe('Rs 13,000')
    expect([length(1), length(3)]).toEqual(['1 month', '3 months'])
  })
  it('names plan sizes and counts', () => {
    expect([1, 2, 4].map(people)).toEqual(['One person', 'Couple', 'Group of 4'])
    expect([plural(1, 'day'), plural(0, 'person', 'people')]).toEqual(['1 day', '0 people'])
  })
  it('checks phone numbers', () => {
    expect(['077 123 4567', '+94 77 123 4567', '123', ''].map(phoneOk)).toEqual([true, true, false, false])
    expect(showPhone('0771234567')).toBe('077 123 4567')
  })
  it('always shows Sri Lankan time', () => {
    expect(day('2026-12-19T20:00:00Z')).toBe('20 Dec 2026')
    expect(clock('2026-12-19T20:00:00Z')).toBe('1:30 AM')
    expect(day('2026-12-20')).toBe('20 Dec 2026')
  })
  it('makes a WhatsApp link', () => {
    expect(whatsapp('0771234567', 'Hi & bye')).toBe('https://wa.me/94771234567?text=Hi%20%26%20bye')
  })
})
