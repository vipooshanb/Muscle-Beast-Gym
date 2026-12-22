// Fixed text on the Muscle Beast page. Plans and prices come from the gym's dashboard.
// Sources: the gym's Facebook page and Instagram profile, read December 2026.

interface Branch { id: string; name: string; address: string[]; map: string; hours?: [string, string][]; features?: string[] }

export const gym = {
  phone: '077 630 9651',
  phoneHref: 'tel:+94776309651',
  phone2: '074 332 3566',
  phone2Href: 'tel:+94743323566',
  email: 'musclebeastmatale@gmail.com',
  facebook: 'https://www.facebook.com/profile.php?id=100090385123644',
  instagram: 'https://www.instagram.com/the_muscle_beast_gym/',
}

// Minutes after midnight, Sri Lanka time. Index 0 is Sunday.
const weekday = { open: 5 * 60 + 30, close: 23 * 60 + 30 }
const sunday = { open: 7 * 60, close: 21 * 60 }
export const hours = [sunday, weekday, weekday, weekday, weekday, weekday, weekday]

const photos = import.meta.glob<string>('@/assets/photos/*.webp', { eager: true, import: 'default' })
export const photo = (name: string) => photos[`/src/assets/photos/${name}.webp`]

// The photos are free stock pictures from Unsplash. They are not of this gym or its members.
export const training = [
  { name: 'Bodybuilding', photo: 'bodybuilding', text: 'Build size and symmetry with coaches who prepare athletes for the stage.' },
  { name: 'Weight loss', photo: 'weight-loss', text: 'Lose fat with a training plan and a diet that work together.' },
  { name: 'CrossFit', photo: 'crossfit', text: 'Short, hard sessions that mix lifting, carries and conditioning.' },
  { name: 'Cardio', photo: 'cardio', text: 'Raise your fitness at your own pace. Treadmills come with Gold.' },
  { name: 'Nutrition', photo: 'nutrition', text: 'Learn what to eat, and how much, for the body you are training for.' },
  { name: 'Sports fitness', photo: 'sports', text: 'Get stronger and faster for the sport you already play.' },
]

export const contests: { title: string; results: [string, string][] }[] = [
  {
    title: 'Mr. Novices Matale 2026',
    results: [
      ['Overall title', 'Winner'],
      ['75 kg', 'Winner'],
      ['65 kg', 'Winner'],
      ['60 kg', '1st runner-up'],
      ['65 kg', '2nd runner-up'],
      ['Physique', '4th and 5th'],
    ],
  },
  {
    title: 'Mr. Matale 2024',
    results: [
      ['Best Gym award', 'Winner'],
      ['Junior title', 'Winner'],
      ['60 kg', 'Winner'],
      ['Junior', '1st runner-up'],
      ['75 kg', '1st runner-up'],
      ['80 kg', '1st runner-up'],
    ],
  },
]

export const coachRecord = [
  ['2022', 'Mr. Sri Lanka Novice', '75 kg winner, title runner-up'],
  ['2021', 'Central Province', '75 kg winner, Most Muscular Man'],
  ['2019', 'Mr. Kandy', '75 kg winner, Most Muscular Man'],
  ['2019', 'Mr. Kandy Novice', '70 kg and overall title winner'],
]

export const branches: Branch[] = [
  {
    id: 'main',
    name: 'Main Street',
    address: ['129/1/1 Main Street', 'Matale 21000'],
    map: 'https://www.google.com/maps/search/?api=1&query=Muscle+Beast+Gym+129%2F1%2F1+Main+Street+Matale',
    hours: [['Monday to Saturday', '5.30 am to 11.30 pm'], ['Sunday', '7.00 am to 9.00 pm'], ['Nombi season', 'Open 24 hours']],
  },
  {
    id: 'vip',
    name: 'VIP, Kings Street',
    address: ['40 Kings Street, Matale', 'Rocell building, 3rd and 4th floors'],
    map: 'https://www.google.com/maps/search/?api=1&query=Rocell+Kings+Street+Matale',
    features: ['Fully air conditioned', 'Boxing ring', 'CrossFit sessions', 'Zumba classes', 'New equipment'],
  },
]
